"""F06, réviser au bon moment : l'API et la base.

Fiche : docs/features/F06-reviser.md
"""

import datetime

import psycopg
import pytest

AUJOURD_HUI = datetime.date.today()


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, mot, statut="a_apprendre", langue="en"):
    corps = {
        "langue": langue,
        "mot": mot,
        "statut": statut,
        "traduction": f"fr-{mot}",
        "phrase": f"A {mot} here.",
    }
    r = client.put("/mots", json=corps, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def placer(db, mot_id, etape=0, dans_jours=0):
    db.execute(
        "UPDATE mots_utilisateur SET etape = %s, prochaine_revision = current_date + %s"
        " WHERE mot_id = %s",
        (etape, dans_jours, mot_id),
    )


def etat(db, mot_id):
    return db.execute(
        "SELECT etape, prochaine_revision FROM mots_utilisateur WHERE mot_id = %s", (mot_id,)
    ).fetchone()


def historique(db):
    return db.execute("SELECT mot_id, reussie FROM revisions ORDER BY id").fetchall()


def reviser(client, entetes, mot_id, reussie):
    return client.post("/revisions", json={"mot_id": mot_id, "reussie": reussie}, headers=entetes)


def test_ca1_seuls_les_mots_dus_sont_proposes(client, ana, db):
    du = enregistrer(client, ana, "walnut")
    demain = enregistrer(client, ana, "lantern")
    retard = enregistrer(client, ana, "kettle")
    enregistrer(client, ana, "house", "connu")
    placer(db, demain, dans_jours=1)
    placer(db, retard, etape=2, dans_jours=-3)

    r = client.get("/revisions", headers=ana)

    assert r.status_code == 200
    assert r.json() == [
        {
            "mot_id": retard,
            "langue": "en",
            "lemme": "kettle",
            "traduction": "fr-kettle",
            "phrase": "A kettle here.",
            "etape": 2,
        },
        {
            "mot_id": du,
            "langue": "en",
            "lemme": "walnut",
            "traduction": "fr-walnut",
            "phrase": "A walnut here.",
            "etape": 0,
        },
    ]


def test_les_deux_langues_sont_proposees(client, ana):
    enregistrer(client, ana, "walnut")
    enregistrer(client, ana, "perro", langue="es")

    r = client.get("/revisions", headers=ana)

    assert {m["langue"] for m in r.json()} == {"en", "es"}


@pytest.mark.parametrize(
    "etape, attendue, jours", [(0, 1, 1), (1, 2, 3), (2, 3, 7), (3, 4, 14), (4, 5, 30), (5, 5, 30)]
)
def test_ca2_je_savais_avance_d_une_etape(client, ana, db, etape, attendue, jours):
    mot_id = enregistrer(client, ana, "walnut")
    placer(db, mot_id, etape=etape)

    r = reviser(client, ana, mot_id, True)

    # Décision du propriétaire (F13) : un mot réussi est acquis, il n'a plus de prochaine révision.
    assert r.status_code == 200, r.text
    assert r.json() == {"etape": attendue, "prochaine_revision": None}
    assert etat(db, mot_id) == (attendue, None)
    assert historique(db) == [(mot_id, True)]


def test_ca3_je_ne_savais_pas_revient_demain(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    placer(db, mot_id, etape=4)

    r = reviser(client, ana, mot_id, False)

    demain = AUJOURD_HUI + datetime.timedelta(days=1)
    assert r.json() == {"etape": 0, "prochaine_revision": demain.isoformat()}
    assert etat(db, mot_id) == (0, demain)
    assert historique(db) == [(mot_id, False)]


def test_un_mot_revise_n_est_plus_propose_aujourd_hui(client, ana):
    mot_id = enregistrer(client, ana, "walnut")

    reviser(client, ana, mot_id, False)

    assert client.get("/revisions", headers=ana).json() == []


def test_ca4_une_erreur_apres_l_historique_annule_tout(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    placer(db, mot_id, etape=2)
    avant = etat(db, mot_id)
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF EXISTS (SELECT 1 FROM revisions) THEN
                RAISE EXCEPTION 'panne provoquee apres l historique';
            END IF;
            RETURN NEW;
        END $$
    """)
    db.execute(
        "CREATE TRIGGER panne BEFORE UPDATE ON mots_utilisateur"
        " FOR EACH ROW EXECUTE FUNCTION panne()"
    )
    try:
        r = reviser(client, ana, mot_id, True)
    finally:
        db.execute("DROP FUNCTION panne CASCADE")

    assert r.status_code == 500
    assert "panne provoquee" not in r.text
    assert historique(db) == []
    assert etat(db, mot_id) == avant


def test_ca5_le_mot_d_un_autre_donne_404(client, ana, inscrire, db):
    mot_id = enregistrer(client, ana, "walnut")
    bob = inscrire("bob@exemple.fr")

    r = reviser(client, bob, mot_id, True)

    assert r.status_code == 404
    assert isinstance(r.json()["detail"], str)
    assert historique(db) == []
    assert client.get("/revisions", headers=bob).json() == []


def test_un_mot_connu_ne_se_revise_pas(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut", "connu")

    assert reviser(client, ana, mot_id, True).status_code == 404
    assert historique(db) == []


def test_postgresql_refuse_l_historique_d_un_mot_non_enregistre(client, ana, inscrire, db):
    mot_id = enregistrer(client, ana, "walnut")
    inscrire("bob@exemple.fr")

    with pytest.raises(psycopg.errors.ForeignKeyViolation) as erreur:
        db.execute(
            "INSERT INTO revisions (utilisateur_id, mot_id, reussie)"
            " SELECT id, %s, true FROM utilisateurs WHERE email = 'bob@exemple.fr'",
            (mot_id,),
        )
    assert erreur.value.diag.constraint_name == "revisions_mot_utilisateur_fk"


def test_retirer_le_mot_efface_son_historique(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    reviser(client, ana, mot_id, True)

    assert client.delete(f"/mots/{mot_id}", headers=ana).status_code == 204
    assert historique(db) == []


@pytest.mark.parametrize("corps", [{"mot_id": 1}, {"mot_id": "x", "reussie": True}, {}])
def test_demande_invalide(client, ana, corps):
    assert client.post("/revisions", json=corps, headers=ana).status_code == 422


def test_sans_session(client):
    assert client.get("/revisions").status_code == 401
    assert reviser(client, {}, 1, True).status_code == 401
