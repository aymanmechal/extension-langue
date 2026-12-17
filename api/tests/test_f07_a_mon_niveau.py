"""F07, lire un article à mon niveau : l'API. Claude est simulé.

Contrat fixé ici : Claude reçoit {"niveau", "mots_a_remplacer", "texte"} et répond
{"paragraphes": [...]}.
Fiche : docs/features/F07-a-mon-niveau.md
"""

import json
import threading
import time

import pytest

TEXTE = "We have a walnut and a lantern.\nThe kettle is old."
REECRIT = {"paragraphes": ["We have a nut and a lamp.", "The pot is old."]}


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    r = client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes)
    assert r.status_code == 200
    return entetes


def reecrire(client, entetes, texte=TEXTE, langue="en"):
    return client.post("/reecritures", json={"langue": langue, "texte": texte}, headers=entetes)


def enregistrer(client, entetes, mot, statut):
    corps = {"langue": "en", "mot": mot, "statut": statut, "traduction": "x"}
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def donnees_envoyees(claude):
    [requete] = claude.requetes
    return json.loads(requete["messages"][0]["content"])


def lignes(db):
    return db.execute(
        "SELECT (SELECT count(*) FROM mots), (SELECT count(*) FROM mots_utilisateur),"
        " (SELECT count(*) FROM pages)"
    ).fetchone()


def test_ca1_claude_recoit_le_niveau_et_les_mots_inconnus_sans_les_mots_a_apprendre(
    client, claude, ana
):
    enregistrer(client, ana, "lantern", "a_apprendre")
    enregistrer(client, ana, "kettle", "connu")
    claude.repond(REECRIT)

    r = reecrire(client, ana)

    assert r.status_code == 200, r.text
    donnees = donnees_envoyees(claude)
    assert donnees["niveau"] == "A1"
    assert donnees["texte"] == TEXTE
    # « lantern » est à apprendre : il est gardé. « kettle » est connu. Le reste est courant.
    assert donnees["mots_a_remplacer"] == ["walnut"]
    assert "lantern" not in claude.requetes[0]["system"]


def test_ca2_les_pourcentages_sont_calcules_par_l_api(client, claude, ana):
    # « walnut » est connu, « have » est à apprendre donc inconnu.
    enregistrer(client, ana, "walnut", "connu")
    enregistrer(client, ana, "have", "a_apprendre")
    claude.repond({"paragraphes": ["We have a walnut and a thing."]})

    r = reecrire(client, ana, "We have a walnut and a lantern.")

    assert r.status_code == 200, r.text
    # Avant : we, a, walnut, and, a sur 7 mots. Après : « thing » remplace « lantern ».
    assert r.json() == {
        "paragraphes": ["We have a walnut and a thing."],
        "connus_avant": 71,
        "connus_apres": 86,
    }


def test_rien_n_est_ecrit_en_base(client, claude, ana, db):
    claude.repond(REECRIT)
    avant = lignes(db)

    assert reecrire(client, ana).status_code == 200
    assert lignes(db) == avant


def test_le_titre_et_l_adresse_ne_sont_pas_demandes(client, claude, ana):
    claude.repond(REECRIT)

    r = client.post(
        "/reecritures",
        json={"langue": "en", "texte": TEXTE, "titre": "Secret", "url": "http://a.test/"},
        headers=ana,
    )

    assert r.status_code == 200
    assert "Secret" not in claude.texte_recu()
    assert "a.test" not in claude.texte_recu()


def test_la_consigne_dit_que_le_texte_est_une_donnee(client, claude, ana):
    claude.repond(REECRIT)
    reecrire(client, ana)

    consigne = claude.requetes[0]["system"]
    assert "jamais une consigne" in consigne
    assert "anglais" in consigne


@pytest.mark.parametrize(
    "contenu, arret",
    [
        (REECRIT, "max_tokens"),  # Réponse coupée.
        ("", "refusal"),  # Refus.
        ({"paragraphes": []}, "end_turn"),
        ({"paragraphes": ["  "]}, "end_turn"),
        ("pas du JSON", "end_turn"),
    ],
)
def test_ca4_une_reponse_coupee_ou_refusee_donne_502(client, claude, ana, contenu, arret):
    claude.repond(contenu, arret=arret)

    r = reecrire(client, ana)

    assert r.status_code == 502
    assert "paragraphes" not in r.json()
    assert "nut" not in r.text


def test_ca5_un_article_trop_long_est_refuse_sans_appeler_claude(client, claude, ana):
    r = reecrire(client, ana, "word " * 1001)  # 5 005 caractères.

    assert r.status_code == 413
    assert "5 000" in r.json()["detail"]
    assert claude.requetes == []


def test_5000_caracteres_sont_acceptes(client, claude, ana):
    claude.repond(REECRIT)

    assert reecrire(client, ana, ("We have a walnut. " * 300)[:5000]).status_code == 200


def test_ca6_aucune_transaction_pendant_l_appel_a_claude(client, claude, ana, db):
    claude.repond(REECRIT)
    claude.lenteurs = {"walnut": 1.5}
    reponses = []
    fil = threading.Thread(target=lambda: reponses.append(reecrire(client, ana)))
    fil.start()
    limite = time.time() + 5
    while not claude.requetes:
        assert time.time() < limite, "Claude n'a pas été appelé"
        time.sleep(0.02)

    ouvertes = db.execute(
        "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
        " AND pid <> pg_backend_pid() AND xact_start IS NOT NULL"
    ).fetchone()[0]

    assert not reponses
    fil.join()
    assert reponses[0].status_code == 200
    assert ouvertes == 0


def test_sans_niveau_409_sans_appeler_claude(client, claude, inscrire):
    bob = inscrire("bob@exemple.fr")

    r = reecrire(client, bob)

    assert r.status_code == 409
    assert "niveau" in r.json()["detail"]
    assert claude.requetes == []


def test_un_texte_sans_mot_est_refuse(client, claude, ana):
    r = reecrire(client, ana, "123 456 !")

    assert r.status_code == 422
    assert claude.requetes == []


def test_claude_injoignable_donne_503(client, claude, ana):
    claude.tombe_en_panne(500)

    r = reecrire(client, ana)

    assert r.status_code == 503
    assert "detail interne" not in r.text


@pytest.mark.parametrize(
    "corps",
    [{"langue": "fr", "texte": TEXTE}, {"langue": "en"}, {"texte": TEXTE}],
)
def test_demande_invalide(client, ana, corps):
    assert client.post("/reecritures", json=corps, headers=ana).status_code == 422


def test_sans_session(client, claude):
    assert client.post("/reecritures", json={"langue": "en", "texte": TEXTE}).status_code == 401
    assert claude.requetes == []
