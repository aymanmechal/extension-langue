"""F06, réviser au bon moment : l'API et la base.

Fiche : docs/features/F06-reviser.md
"""

import psycopg
import pytest


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, mot, langue="en"):
    corps = {
        "langue": langue,
        "mot": mot,
        "statut": "a_apprendre",
        "traduction": f"fr-{mot}",
        "phrase": f"The {mot} is here.",
    }
    r = client.put("/mots", json=corps, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def regler(db, mot_id, etape=0, dans_jours=0):
    """Place un mot à une étape, avec sa prochaine révision dans `dans_jours` jours."""
    db.execute(
        "UPDATE mots_utilisateur SET etape = %s, prochaine_revision = current_date + %s"
        " WHERE mot_id = %s",
        (etape, dans_jours, mot_id),
    )


def etat(db, mot_id):
    return db.execute(
        "SELECT etape, prochaine_revision - current_date FROM mots_utilisateur WHERE mot_id = %s",
        (mot_id,),
    ).fetchone()


def historique(db):
    return db.execute("SELECT count(*) FROM revisions").fetchone()[0]


def reviser(client, entetes, mot_id, reussie):
    return client.post("/revisions", json={"mot_id": mot_id, "reussie": reussie}, headers=entetes)


def a_reviser(client, entetes):
    r = client.get("/revisions", headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()


# --- Mots du jour ---


def test_ca1_seul_le_mot_du_jour_est_propose(client, ana, db):
    aujourdhui = enregistrer(client, ana, "walnut")
    demain = enregistrer(client, ana, "lantern")
    regler(db, demain, dans_jours=1)

    mots = a_reviser(client, ana)

    assert [m["mot_id"] for m in mots] == [aujourdhui]
    assert mots[0] == {
        "mot_id": aujourdhui,
        "langue": "en",
        "mot": "walnut",
        "phrase": "The walnut is here.",
        "traduction": "fr-walnut",
        "etape": 0,
    }


def test_un_mot_en_retard_est_propose_avant_celui_du_jour(client, ana, db):
    du_jour = enregistrer(client, ana, "anvil")
    en_retard = enregistrer(client, ana, "walnut")
    regler(db, en_retard, dans_jours=-3)

    assert [m["mot_id"] for m in a_reviser(client, ana)] == [en_retard, du_jour]


def test_un_mot_connu_ou_d_un_autre_n_est_pas_propose(client, ana, inscrire, db):
    bob = inscrire("bob@exemple.fr")
    enregistrer(client, bob, "walnut")
    r = client.put("/mots", json={"langue": "en", "mot": "lantern", "statut": "connu"}, headers=ana)
    assert r.status_code == 200

    assert a_reviser(client, ana) == []


def test_les_deux_langues_sont_proposees(client, ana):
    enregistrer(client, ana, "walnut")
    enregistrer(client, ana, "nuez", langue="es")

    assert sorted(m["langue"] for m in a_reviser(client, ana)) == ["en", "es"]


# --- Réponse ---


@pytest.mark.parametrize(
    "etape, reussie, nouvelle_etape, jours",
    [
        (0, True, 1, 1),
        (1, True, 2, 3),  # CA2
        (2, True, 3, 7),
        (3, True, 4, 14),
        (4, True, 5, 30),
        (5, True, 5, 30),
        (4, False, 0, 1),  # CA3
        (0, False, 0, 1),
    ],
)
def test_ca2_ca3_la_reponse_fixe_l_etape_et_la_date(
    client, ana, db, etape, reussie, nouvelle_etape, jours
):
    mot_id = enregistrer(client, ana, "walnut")
    regler(db, mot_id, etape=etape)

    r = reviser(client, ana, mot_id, reussie)

    assert r.status_code == 200, r.text
    assert r.json()["etape"] == nouvelle_etape
    assert etat(db, mot_id) == (nouvelle_etape, jours)
    attendu = db.execute("SELECT (current_date + %s)::text", (jours,)).fetchone()[0]
    assert r.json()["prochaine_revision"] == attendu
    assert db.execute("SELECT reussie FROM revisions").fetchall() == [(reussie,)]
    assert a_reviser(client, ana) == []


def test_ca4_une_erreur_apres_l_historique_annule_tout(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    regler(db, mot_id, etape=2)
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF EXISTS (SELECT FROM revisions) THEN
                RAISE EXCEPTION 'panne provoquee apres la revision';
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
    assert historique(db) == 0
    assert etat(db, mot_id) == (2, 0)
    # La même réponse réussit une fois la panne terminée.
    assert reviser(client, ana, mot_id, True).status_code == 200


def test_ca5_le_mot_d_un_autre_donne_404(client, ana, inscrire, db):
    bob = inscrire("bob@exemple.fr")
    mot_de_bob = enregistrer(client, bob, "walnut")

    r = reviser(client, ana, mot_de_bob, True)

    assert r.status_code == 404
    assert historique(db) == 0
    assert etat(db, mot_de_bob) == (0, 0)


def test_ca6_une_seconde_reponse_le_meme_jour_est_refusee(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    assert reviser(client, ana, mot_id, True).status_code == 200

    r = reviser(client, ana, mot_id, True)

    assert r.status_code == 404
    assert historique(db) == 1
    assert etat(db, mot_id) == (1, 1)


def test_un_mot_connu_ne_se_revise_pas(client, ana, db):
    r = client.put("/mots", json={"langue": "en", "mot": "walnut", "statut": "connu"}, headers=ana)

    assert reviser(client, ana, r.json()["id"], True).status_code == 404
    assert historique(db) == 0


@pytest.mark.parametrize(
    "corps",
    [{"mot_id": "abc", "reussie": True}, {"mot_id": 1}, {"reussie": True}, {}],
)
def test_demande_invalide(client, ana, corps):
    assert client.post("/revisions", json=corps, headers=ana).status_code == 422


def test_sans_session(client):
    assert client.get("/revisions").status_code == 401
    assert client.post("/revisions", json={"mot_id": 1, "reussie": True}).status_code == 401


def test_claude_n_est_pas_appele(client, claude, ana):
    mot_id = enregistrer(client, ana, "walnut")
    a_reviser(client, ana)
    reviser(client, ana, mot_id, True)

    assert claude.requetes == []


# --- Base de données ---


def test_ca7_une_revision_d_un_mot_non_enregistre_est_refusee(client, ana, inscrire, db):
    bob = inscrire("bob@exemple.fr")
    mot_de_bob = enregistrer(client, bob, "walnut")
    ana_id = db.execute("SELECT id FROM utilisateurs WHERE email = 'ana@exemple.fr'").fetchone()[0]

    with pytest.raises(psycopg.errors.ForeignKeyViolation) as erreur:
        db.execute(
            "INSERT INTO revisions (utilisateur_id, mot_id, reussie) VALUES (%s, %s, true)",
            (ana_id, mot_de_bob),
        )

    assert erreur.value.diag.constraint_name == "revisions_mot_utilisateur_fk"


def test_oublier_un_mot_efface_son_historique(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    reviser(client, ana, mot_id, True)

    assert client.delete(f"/mots/{mot_id}", headers=ana).status_code == 204
    assert historique(db) == 0
