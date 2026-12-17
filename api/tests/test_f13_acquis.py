"""F13, mots acquis : l'API et la base.

Fiche : docs/features/F13-mots-acquis.md
"""

import datetime

import psycopg
import pytest

ANGLAIS = ["walnut", "kettle", "squirrel", "pebble", "meadow", "thimble"]


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, mot, statut="a_apprendre", langue="en"):
    corps = {"langue": langue, "mot": mot, "statut": statut, "traduction": f"fr-{mot}"}
    r = client.put("/mots", json=corps, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def etat(db, mot_id):
    """Statut, acquis ou non, prochaine révision."""
    return db.execute(
        "SELECT statut, acquis_le IS NOT NULL, prochaine_revision FROM mots_utilisateur"
        " WHERE mot_id = %s",
        (mot_id,),
    ).fetchone()


def reviser(client, entetes, mot_id, reussie):
    return client.post("/revisions", json={"mot_id": mot_id, "reussie": reussie}, headers=entetes)


def finir(client, entetes, reponses, langue="en"):
    corps = {"reponses": [{"mot_id": m, "reussie": r} for m, r in reponses]}
    return client.post(f"/quiz/{langue}/parties", json=corps, headers=entetes)


def acquis(client, entetes, langue="en"):
    return client.get("/tableau", headers=entetes).json()["langues"][langue]["acquis"]


DEMAIN = datetime.date.today() + datetime.timedelta(days=1)


def test_ca1_je_savais_rend_le_mot_acquis(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")

    r = reviser(client, ana, mot_id, True)

    assert r.status_code == 200, r.text
    assert r.json()["prochaine_revision"] is None
    assert etat(db, mot_id) == ("connu", True, None)
    assert db.execute("SELECT reussie FROM revisions").fetchall() == [(True,)]
    assert client.get("/revisions", headers=ana).json() == []
    assert acquis(client, ana) == 1


def test_ca1_un_mot_acquis_ne_se_revise_plus(client, ana):
    mot_id = enregistrer(client, ana, "walnut")
    reviser(client, ana, mot_id, True)

    assert reviser(client, ana, mot_id, True).status_code == 404


def test_ca2_je_ne_savais_pas_ne_rend_pas_acquis(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")

    r = reviser(client, ana, mot_id, False)

    assert r.json() == {"etape": 0, "prochaine_revision": DEMAIN.isoformat()}
    assert etat(db, mot_id) == ("a_apprendre", False, DEMAIN)
    assert acquis(client, ana) == 0


def test_ca3_le_quiz_rend_acquis_les_bonnes_reponses(client, ana, db):
    ids = [enregistrer(client, ana, m) for m in ANGLAIS]

    r = finir(client, ana, [(ids[0], True), (ids[1], False), (ids[2], True), (ids[3], False)])

    assert r.status_code == 201, r.text
    assert etat(db, ids[0]) == ("connu", True, None)
    assert etat(db, ids[2]) == ("connu", True, None)
    assert etat(db, ids[1]) == ("a_apprendre", False, DEMAIN)
    assert etat(db, ids[3]) == ("a_apprendre", False, DEMAIN)
    assert acquis(client, ana) == 2
    for _ in range(3):
        questions = client.get("/quiz/en", headers=ana).json()["questions"]
        assert {q["mot_id"] for q in questions} == {ids[1], ids[3], ids[4], ids[5]}


def test_ca4_une_panne_pendant_la_partie_n_acquiert_rien(client, ana, db):
    ids = [enregistrer(client, ana, m) for m in ANGLAIS[:4]]
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF (SELECT count(*) FROM revisions) >= 3 THEN
                RAISE EXCEPTION 'panne provoquee au troisieme mot';
            END IF;
            RETURN NEW;
        END $$
    """)
    db.execute(
        "CREATE TRIGGER panne BEFORE UPDATE ON mots_utilisateur"
        " FOR EACH ROW EXECUTE FUNCTION panne()"
    )
    try:
        r = finir(client, ana, [(m, True) for m in ids])
    finally:
        db.execute("DROP FUNCTION panne CASCADE")

    assert r.status_code == 500
    assert [etat(db, m)[:2] for m in ids] == [("a_apprendre", False)] * 4
    assert acquis(client, ana) == 0


def test_ca5_remettre_a_apprendre_efface_l_acquisition(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")
    reviser(client, ana, mot_id, True)

    enregistrer(client, ana, "walnut")

    assert etat(db, mot_id)[:2] == ("a_apprendre", False)
    assert acquis(client, ana) == 0
    assert [m["mot_id"] for m in client.get("/revisions", headers=ana).json()] == [mot_id]


def test_ca6_un_mot_marque_connu_n_est_pas_acquis(client, ana, db):
    connu = enregistrer(client, ana, "house", "connu")
    devenu_connu = enregistrer(client, ana, "walnut")
    enregistrer(client, ana, "walnut", "connu")

    assert etat(db, connu)[:2] == ("connu", False)
    assert etat(db, devenu_connu)[:2] == ("connu", False)
    assert acquis(client, ana) == 0


def test_ca7_acquis_par_langue_et_rien_d_un_autre(client, ana, inscrire):
    bob = inscrire("bob@exemple.fr")
    for entetes in (ana, bob):
        reviser(client, entetes, enregistrer(client, entetes, "walnut"), True)
    reviser(client, ana, enregistrer(client, ana, "perro", langue="es"), True)
    reviser(client, ana, enregistrer(client, ana, "kettle"), True)

    langues = client.get("/tableau", headers=ana).json()["langues"]

    assert (langues["en"]["acquis"], langues["es"]["acquis"]) == (2, 1)
    assert acquis(client, bob) == 1


def test_ca8_postgresql_refuse_un_mot_a_apprendre_acquis(client, ana, db):
    mot_id = enregistrer(client, ana, "walnut")

    with pytest.raises(psycopg.errors.CheckViolation) as erreur:
        db.execute("UPDATE mots_utilisateur SET acquis_le = now() WHERE mot_id = %s", (mot_id,))
    assert erreur.value.diag.constraint_name == "mots_utilisateur_acquis_si_connu"


def test_ca9_un_mot_acquis_n_est_plus_surligne(client, ana):
    mot_id = enregistrer(client, ana, "walnut")

    reviser(client, ana, mot_id, True)

    mots = client.get("/mots", params={"langue": "en"}, headers=ana).json()
    assert [(m["lemme"], m["statut"]) for m in mots] == [("walnut", "connu")]
