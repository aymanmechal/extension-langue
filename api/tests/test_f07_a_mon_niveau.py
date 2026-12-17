"""F07, lire un article à mon niveau : l'API. Claude est simulé.

Contrat fixé ici : Claude reçoit {"niveau", "texte", "mots_inconnus"} et répond
{"paragraphes": [...]}.
Fiche : docs/features/F07-a-mon-niveau.md
"""

import json

import pytest

# Au niveau A1 : 6 mots connus sur 8 (walnut et lantern sont rares).
ARTICLE = "We have a walnut.\nThe lantern is old."
REECRIT = ["We have a house.", "The lantern is old."]


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    assert client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes).status_code == 200
    return entetes


def reecrire(client, entetes, texte=ARTICLE, **champs):
    corps = {"langue": "en", "titre": "Lecture", "texte": texte, **champs}
    return client.post("/reecritures", json=corps, headers=entetes)


def a_apprendre(client, entetes, mot):
    corps = {"langue": "en", "mot": mot, "statut": "a_apprendre", "traduction": "fr"}
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def donnees_recues(claude):
    return json.loads(claude.requetes[-1]["messages"][-1]["content"])


def test_ca1_claude_recoit_le_niveau_et_les_mots_inconnus_sans_les_mots_a_apprendre(
    client, claude, ana
):
    a_apprendre(client, ana, "lantern")
    claude.repond({"paragraphes": REECRIT})

    r = reecrire(client, ana)

    assert r.status_code == 200, r.text
    assert len(claude.requetes) == 1
    assert donnees_recues(claude) == {"niveau": "A1", "texte": ARTICLE, "mots_inconnus": ["walnut"]}
    assert "Lecture" not in claude.texte_recu()


def test_ca2_les_pourcentages_sont_calcules_par_l_api(client, claude, ana):
    a_apprendre(client, ana, "lantern")
    claude.repond({"paragraphes": REECRIT})

    r = reecrire(client, ana)

    # Avant : 6 sur 8. Après : 7 sur 8, car « lantern » est à apprendre, donc pas connu.
    assert r.json() == {"paragraphes": REECRIT, "connus_avant": 75, "connus_apres": 88}


def test_un_mot_marque_connu_compte_comme_connu(client, claude, ana):
    corps = {"langue": "en", "mot": "walnut", "statut": "connu"}
    assert client.put("/mots", json=corps, headers=ana).status_code == 200
    claude.repond({"paragraphes": REECRIT})

    r = reecrire(client, ana)

    assert r.json()["connus_avant"] == 88
    assert donnees_recues(claude)["mots_inconnus"] == ["lantern"]


def test_rien_n_est_ecrit_en_base(client, claude, ana, db):
    claude.repond({"paragraphes": REECRIT})

    reecrire(client, ana)

    assert db.execute("SELECT count(*) FROM mots_utilisateur").fetchone() == (0,)
    assert db.execute("SELECT count(*) FROM pages").fetchone() == (0,)


@pytest.mark.parametrize(
    "contenu, arret",
    [
        ({"paragraphes": REECRIT}, "max_tokens"),
        ({"paragraphes": REECRIT}, "refusal"),
        ({"autre": 1}, "end_turn"),
        ({"paragraphes": []}, "end_turn"),
        ("pas du json", "end_turn"),
    ],
)
def test_ca4_reponse_coupee_ou_refusee_donne_502(client, claude, ana, contenu, arret):
    claude.repond(contenu, arret=arret)

    r = reecrire(client, ana)

    assert r.status_code == 502
    assert set(r.json()) == {"detail"}
    assert "house" not in r.text


def test_claude_injoignable_donne_503(client, claude, ana):
    claude.tombe_en_panne(500)

    assert reecrire(client, ana).status_code == 503


def test_article_trop_long_refuse_sans_appel(client, claude, ana):
    r = reecrire(client, ana, "word " * 1000 + "x")

    assert r.status_code == 422
    assert "5 000" in r.json()["detail"]
    assert claude.requetes == []


def test_article_de_5000_caracteres_accepte(client, claude, ana):
    claude.repond({"paragraphes": REECRIT})

    assert reecrire(client, ana, ("word " * 1000)[:5000]).status_code == 200


def test_texte_sans_mot_refuse(client, claude, ana):
    assert reecrire(client, ana, "123 456 !").status_code == 422
    assert claude.requetes == []


def test_sans_niveau_choisi(client, claude, inscrire):
    assert reecrire(client, inscrire("bob@exemple.fr")).status_code == 409
    assert claude.requetes == []


def test_sans_session(client, claude):
    assert reecrire(client, {}).status_code == 401
    assert claude.requetes == []
