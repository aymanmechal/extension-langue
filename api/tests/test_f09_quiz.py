"""F09, quiz : l'API et la base.

Fiche : docs/features/F09-quiz.md
"""

import datetime

import psycopg
import pytest

AUJOURD_HUI = datetime.date.today()
ANGLAIS = [
    "walnut", "kettle", "squirrel", "pebble", "meadow", "thimble",
    "anvil", "harbor", "quilt", "saddle", "ladder", "lantern",
]  # fmt: skip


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


def enregistrer_tous(client, entetes, mots, langue="en"):
    return [enregistrer(client, entetes, m, langue=langue) for m in mots]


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


def parties(db):
    return db.execute("SELECT langue, score, nb_questions FROM parties ORDER BY id").fetchall()


def quiz(client, entetes, langue="en"):
    return client.get(f"/quiz/{langue}", headers=entetes)


def finir(client, entetes, reponses, langue="en"):
    corps = {"reponses": [{"mot_id": m, "reussie": r} for m, r in reponses]}
    return client.post(f"/quiz/{langue}/parties", json=corps, headers=entetes)


def test_ca1_dix_questions_a_quatre_choix_et_trois_types(client, ana):
    ids = enregistrer_tous(client, ana, ANGLAIS)
    traductions = {f"fr-{m}" for m in ANGLAIS}

    r = quiz(client, ana)

    assert r.status_code == 200, r.text
    questions = r.json()["questions"]
    assert len(questions) == 10
    assert len({q["mot_id"] for q in questions}) == 10
    assert {q["mot_id"] for q in questions} <= set(ids)
    assert {q["type"] for q in questions} == {"traduction", "mot", "ecoute"}
    for q in questions:
        assert q["traduction"] == f"fr-{q['lemme']}"
        assert q["phrase"] == f"A {q['lemme']} here."
        assert len(q["choix"]) == 4
        assert len(set(q["choix"])) == 4
        if q["type"] == "mot":
            assert q["reponse"] == q["lemme"]
            assert set(q["choix"]) <= set(ANGLAIS)
        else:
            assert q["reponse"] == q["traduction"]
            assert set(q["choix"]) <= traductions
        assert q["reponse"] in q["choix"]


def test_bareme_et_pas_de_meilleur_score_au_depart(client, ana):
    enregistrer_tous(client, ana, ANGLAIS[:4])

    r = quiz(client, ana).json()

    assert r["bareme"] == {"bonne": 10, "serie": 5, "bonus_max": 20}
    assert r["meilleur_score"] is None
    assert len(r["questions"]) == 4


def test_ca2_les_mots_dus_passent_d_abord(client, ana, db):
    ids = enregistrer_tous(client, ana, ANGLAIS)
    for mot_id in ids[2:]:
        placer(db, mot_id, dans_jours=5)
    placer(db, ids[0], dans_jours=-2)

    for _ in range(5):
        questions = quiz(client, ana).json()["questions"]
        assert {ids[0], ids[1]} <= {q["mot_id"] for q in questions}


@pytest.mark.parametrize("nombre", [0, 3])
def test_ca3_moins_de_quatre_mots_donne_409(client, ana, nombre):
    enregistrer_tous(client, ana, ANGLAIS[:nombre])
    enregistrer_tous(client, ana, ["perro", "gato", "casa", "mesa"], langue="es")

    r = quiz(client, ana)

    assert r.status_code == 409
    assert r.json()["detail"] == "Enregistre au moins 4 mots pour jouer."


def test_ca3_quatre_mots_aux_traductions_identiques_ne_suffisent_pas(client, ana):
    for mot in ANGLAIS[:4]:
        corps = {"langue": "en", "mot": mot, "statut": "a_apprendre", "traduction": "pareil"}
        assert client.put("/mots", json=corps, headers=ana).status_code == 200

    assert quiz(client, ana).status_code == 409


def test_ca4_ni_mots_connus_ni_mots_d_un_autre(client, ana, inscrire):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    enregistrer(client, ana, "house", "connu")
    bob = inscrire("bob@exemple.fr")
    enregistrer_tous(client, bob, ANGLAIS[4:])

    for _ in range(5):
        questions = quiz(client, ana).json()["questions"]
        assert {q["mot_id"] for q in questions} == set(ids)
        for q in questions:
            assert set(q["choix"]) <= set(ANGLAIS[:4]) | {f"fr-{m}" for m in ANGLAIS[:4]}


def test_ca5_la_partie_est_notee_et_compte_comme_une_revision(client, ana, db):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    for mot_id in ids:
        placer(db, mot_id, etape=1)

    r = finir(client, ana, [(ids[0], True), (ids[1], True), (ids[2], False), (ids[3], True)])

    assert r.status_code == 201, r.text
    assert r.json() == {"score": 35, "meilleur_score": 35, "record": True}
    assert parties(db) == [("en", 35, 4)]
    assert historique(db) == [(ids[0], True), (ids[1], True), (ids[2], False), (ids[3], True)]
    # Décision du propriétaire (F13) : un mot bien répondu est acquis, sans prochaine révision.
    demain = AUJOURD_HUI + datetime.timedelta(days=1)
    assert etat(db, ids[0]) == (2, None)
    assert etat(db, ids[1]) == (2, None)
    assert etat(db, ids[2]) == (0, demain)
    assert etat(db, ids[3]) == (2, None)


def test_ca6_record_puis_pas_record(client, ana):
    # Décision du propriétaire (F13) : les mots réussis sont acquis et ne se rejouent plus,
    # donc chaque partie prend des mots encore à apprendre.
    ids = enregistrer_tous(client, ana, ANGLAIS)
    finir(client, ana, [(ids[0], True), (ids[1], True), (ids[2], False), (ids[3], True)])

    record = finir(client, ana, [(m, True) for m in ids[4:8]])
    rate = finir(client, ana, [(m, False) for m in (ids[2], *ids[8:])])

    assert record.json() == {"score": 70, "meilleur_score": 70, "record": True}
    assert rate.json() == {"score": 0, "meilleur_score": 70, "record": False}
    assert quiz(client, ana).json()["meilleur_score"] == 70


def test_ca6_le_meilleur_score_est_propre_a_la_langue(client, ana):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    finir(client, ana, [(m, True) for m in ids])
    # Décision du propriétaire (F13) : perro est acquis, il faut un 5e mot pour rejouer.
    espagnol = enregistrer_tous(
        client, ana, ["perro", "gato", "casa", "mesa", "silla"], langue="es"
    )

    r = finir(client, ana, [(espagnol[0], True)], langue="es")

    assert r.json() == {"score": 10, "meilleur_score": 10, "record": True}
    assert quiz(client, ana, "es").json()["meilleur_score"] == 10


def test_ca6_le_bonus_de_serie_est_plafonne(client, ana):
    ids = enregistrer_tous(client, ana, ANGLAIS[:10])

    r = finir(client, ana, [(m, True) for m in ids])

    assert r.json()["score"] == 10 + 15 + 20 + 25 + 30 * 6


def test_une_premiere_partie_a_zero_n_est_pas_un_record(client, ana):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])

    r = finir(client, ana, [(m, False) for m in ids])

    assert r.json() == {"score": 0, "meilleur_score": 0, "record": False}


def test_ca7_une_erreur_apres_l_ecriture_de_la_partie_annule_tout(client, ana, db):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    for mot_id in ids:
        placer(db, mot_id, etape=2)
    avant = [etat(db, m) for m in ids]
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
    assert "panne provoquee" not in r.text
    assert parties(db) == []
    assert historique(db) == []
    assert [etat(db, m) for m in ids] == avant


def test_ca8_le_mot_d_un_autre_donne_404_et_rien_n_est_ecrit(client, ana, inscrire, db):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    bob = inscrire("bob@exemple.fr")
    a_bob = enregistrer(client, bob, "ladder")

    r = finir(client, ana, [(ids[0], True), (a_bob, True)])

    assert r.status_code == 404
    assert isinstance(r.json()["detail"], str)
    assert parties(db) == []
    assert historique(db) == []


def test_ca8_un_mot_d_une_autre_langue_donne_404(client, ana, db):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    perro = enregistrer(client, ana, "perro", langue="es")

    r = finir(client, ana, [(ids[0], True), (perro, True)])

    assert r.status_code == 404
    assert parties(db) == []
    assert historique(db) == []


def test_un_mot_connu_donne_404(client, ana, db):
    house = enregistrer(client, ana, "house", "connu")

    assert finir(client, ana, [(house, True)]).status_code == 404
    assert parties(db) == []


@pytest.mark.parametrize(
    "corps",
    [
        {"reponses": []},
        {"reponses": [{"mot_id": i, "reussie": True} for i in range(1, 12)]},
        {"reponses": [{"mot_id": 1, "reussie": True}, {"mot_id": 1, "reussie": False}]},
        {"reponses": [{"mot_id": 1}]},
        {},
    ],
)
def test_reponses_invalides(client, ana, corps):
    assert client.post("/quiz/en/parties", json=corps, headers=ana).status_code == 422


def test_langue_inconnue(client, ana):
    assert quiz(client, ana, "fr").status_code == 422
    assert finir(client, ana, [(1, True)], langue="fr").status_code == 422


def test_sans_session(client):
    assert client.get("/quiz/en").status_code == 401
    assert finir(client, {}, [(1, True)]).status_code == 401


def inserer_partie(db, score, nb_questions):
    db.execute(
        "INSERT INTO parties (utilisateur_id, langue, score, nb_questions)"
        " SELECT id, 'en', %s, %s FROM utilisateurs WHERE email = 'ana@exemple.fr'",
        (score, nb_questions),
    )


@pytest.mark.parametrize(
    "score, nb_questions, contrainte",
    [
        (-1, 4, "parties_score_ck"),
        (121, 4, "parties_score_ck"),
        (0, 0, "parties_nb_questions_ck"),
        (0, 11, "parties_nb_questions_ck"),
    ],
)
def test_ca9_postgresql_refuse_une_partie_impossible(ana, db, score, nb_questions, contrainte):
    with pytest.raises(psycopg.errors.CheckViolation) as erreur:
        inserer_partie(db, score, nb_questions)
    assert erreur.value.diag.constraint_name == contrainte


def test_ca9_le_maximum_est_accepte(ana, db):
    inserer_partie(db, 120, 4)
    assert parties(db) == [("en", 120, 4)]


def test_ca9_postgresql_refuse_une_partie_sans_utilisateur(db):
    with pytest.raises(psycopg.errors.ForeignKeyViolation) as erreur:
        db.execute(
            "INSERT INTO parties (utilisateur_id, langue, score, nb_questions)"
            " VALUES (-1, 'en', 10, 1)"
        )
    assert erreur.value.diag.constraint_name == "parties_utilisateur_fk"


def test_supprimer_le_compte_supprime_ses_parties(client, ana, db):
    ids = enregistrer_tous(client, ana, ANGLAIS[:4])
    finir(client, ana, [(m, True) for m in ids])

    db.execute("DELETE FROM utilisateurs")

    assert parties(db) == []
