"""F11, tableau de bord : la route des statistiques.

Fiche : docs/features/F11-tableau-de-bord.md
"""

import pytest


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, langue, mot, statut="a_apprendre"):
    corps = {"langue": langue, "mot": mot, "statut": statut, "traduction": f"trad {mot}"}
    r = client.put("/mots", json=corps, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def utilisateur(db, email):
    return db.execute("SELECT id FROM utilisateurs WHERE email = %s", (email,)).fetchone()[0]


def remplir(client, db, entetes, email):
    """Le jeu de CA2 : anglais B1, 3 mots à apprendre dont 1 dû, 2 connus, 2 parties, 4 révisions."""
    assert client.put("/niveaux/en", json={"niveau": "B1"}, headers=entetes).status_code == 200
    ids = [enregistrer(client, entetes, "en", m) for m in ("walnut", "kettle", "pebble")]
    enregistrer(client, entetes, "en", "house", "connu")
    enregistrer(client, entetes, "en", "dog", "connu")
    uid = utilisateur(db, email)
    # Seul walnut reste dû aujourd'hui.
    db.execute(
        "UPDATE mots_utilisateur SET prochaine_revision = current_date + 3"
        " WHERE utilisateur_id = %s AND mot_id = ANY(%s)",
        (uid, ids[1:]),
    )
    for score in (70, 40):
        db.execute(
            "INSERT INTO parties (utilisateur_id, langue, nb_questions, score) VALUES (%s, 'en', 4, %s)",
            (uid, score),
        )
    for reussie in (True, True, True, False):
        db.execute(
            "INSERT INTO revisions (utilisateur_id, mot_id, reussie) VALUES (%s, %s, %s)",
            (uid, ids[0], reussie),
        )
    return uid, ids


def test_ca1_sans_session_401(client):
    assert client.get("/tableau").status_code == 401


def test_ca2_les_chiffres_par_langue(client, db, ana):
    remplir(client, db, ana, "ana@exemple.fr")

    r = client.get("/tableau", headers=ana)

    assert r.status_code == 200
    assert r.json()["langues"]["en"] == {
        "niveau": "B1",
        "acquis": 0,  # Décision du propriétaire (F13) : nouveau champ.
        "a_apprendre": 3,
        "connus": 2,
        "a_reviser": 1,
        "meilleur_score": 70,
        "revisions_semaine": 4,
        "reussite_semaine": 75,
    }


def test_ca3_compte_neuf_toutes_les_langues_a_zero(client, ana):
    r = client.get("/tableau", headers=ana)

    vide = {
        "niveau": None,
        "acquis": 0,  # Décision du propriétaire (F13) : nouveau champ.
        "a_apprendre": 0,
        "connus": 0,
        "a_reviser": 0,
        "meilleur_score": None,
        "revisions_semaine": 0,
        "reussite_semaine": None,
    }
    assert r.json() == {"langues": {"en": vide, "es": vide}}


def test_ca4_rien_d_un_autre_ni_d_il_y_a_plus_de_7_jours(client, db, ana, inscrire):
    bob = inscrire("bob@exemple.fr")
    remplir(client, db, bob, "bob@exemple.fr")
    uid, ids = remplir(client, db, ana, "ana@exemple.fr")
    enregistrer(client, ana, "es", "perro")
    db.execute(
        "INSERT INTO revisions (utilisateur_id, mot_id, reussie, faite_le)"
        " VALUES (%s, %s, false, now() - interval '8 days')",
        (uid, ids[0]),
    )

    langues = client.get("/tableau", headers=ana).json()["langues"]

    assert (langues["en"]["a_apprendre"], langues["en"]["connus"]) == (3, 2)
    assert (langues["en"]["revisions_semaine"], langues["en"]["reussite_semaine"]) == (4, 75)
    assert langues["en"]["meilleur_score"] == 70
    assert langues["es"]["a_apprendre"] == 1
    assert langues["es"]["a_reviser"] == 1
