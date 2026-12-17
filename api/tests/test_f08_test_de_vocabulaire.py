"""F08, test de vocabulaire intégré : l'API, puis les options dans un vrai Chromium.

Fiche : docs/features/F08-test-de-vocabulaire.md
"""

import pytest
from playwright.sync_api import expect
from wordfreq import zipf_frequency

from app import estimation, linguistique

TRANCHES = {"A1": (0, 500), "A2": (500, 1000), "B1": (1000, 2000), "B2": (2000, 4000)}
TRANCHES["C1"] = (4000, 8000)


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def mots_du_test(client, entetes, langue="en"):
    r = client.get(f"/tests-vocabulaire/{langue}", headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["mots"]


def proposer(client, entetes, connus, langue="en"):
    return client.post(f"/tests-vocabulaire/{langue}", json={"connus": connus}, headers=entetes)


def mots_des_tranches(langue, *niveaux):
    return [mot for niveau in niveaux for mot in estimation.MOTS[langue][niveau]]


# --- API ---


@pytest.mark.parametrize("langue", ["en", "es"])
def test_ca5_chaque_mot_reel_est_dans_sa_tranche(langue):
    for niveau, (debut, fin) in TRANCHES.items():
        mots = estimation.MOTS[langue][niveau]
        assert len(mots) == 6
        for mot in mots:
            rang = linguistique.rang(linguistique.lemme(mot, langue), langue)
            assert debut <= rang < fin, f"{mot} : rang {rang}, attendu {niveau}"


@pytest.mark.parametrize("langue", ["en", "es"])
def test_ca5_les_mots_inventes_n_existent_pas(langue):
    assert len(estimation.INVENTES[langue]) == 5
    for mot in estimation.INVENTES[langue]:
        assert zipf_frequency(mot, langue) == 0, mot


@pytest.mark.parametrize("langue", ["en", "es"])
def test_la_liste_melange_les_tranches_dans_l_ordre_alphabetique(client, ana, langue):
    mots = mots_du_test(client, ana, langue)

    assert len(mots) == 35 == len(set(mots))
    assert mots == sorted(mots)
    assert set(mots) == set(mots_des_tranches(langue, *TRANCHES)) | set(estimation.INVENTES[langue])


@pytest.mark.parametrize("langue", ["en", "es"])
def test_ca1_les_tranches_a1_a_b1_donnent_b1(client, ana, langue):
    r = proposer(client, ana, mots_des_tranches(langue, "A1", "A2", "B1"), langue)

    assert r.status_code == 200, r.text
    assert r.json() == {"niveau": "B1", "mots_inventes": 0}


@pytest.mark.parametrize(
    "niveaux, attendu",
    [
        ((), "A1"),
        (("A1",), "A1"),
        (("A1", "A2"), "A2"),
        (("A1", "A2", "B1", "B2"), "B2"),
        (("A1", "A2", "B1", "B2", "C1"), "C1"),
        (("A1", "A2", "C1"), "A2"),  # Un trou en B1 : C1 ne compte pas.
    ],
)
def test_le_niveau_suit_les_tranches_connues(client, ana, niveaux, attendu):
    assert proposer(client, ana, mots_des_tranches("en", *niveaux)).json()["niveau"] == attendu


def test_la_moitie_d_une_tranche_suffit(client, ana):
    moitie = estimation.MOTS["en"]["A2"][:3]

    r = proposer(client, ana, mots_des_tranches("en", "A1") + moitie)

    assert r.json()["niveau"] == "A2"


def test_ca4_tout_cocher_avec_les_mots_inventes_donne_a1(client, ana):
    r = proposer(client, ana, mots_du_test(client, ana))

    assert r.json() == {"niveau": "A1", "mots_inventes": 5}


def test_un_mot_invente_coche_baisse_l_estimation(client, ana):
    inventes = estimation.INVENTES["en"][:2]
    # A1 à B1 entiers et la moitié de B2 : B2 sans mot inventé, B1 avec deux.
    connus = mots_des_tranches("en", "A1", "A2", "B1") + estimation.MOTS["en"]["B2"][:3]
    assert proposer(client, ana, connus).json()["niveau"] == "B2"

    r = proposer(client, ana, connus + inventes)

    assert r.json() == {"niveau": "B1", "mots_inventes": 2}


def test_ca6_le_test_n_ecrit_rien(client, ana, db):
    proposer(client, ana, mots_des_tranches("en", "A1", "A2"))

    assert db.execute("SELECT count(*) FROM niveaux").fetchone()[0] == 0


def test_un_mot_absent_du_test_est_refuse(client, ana):
    r = proposer(client, ana, ["friend", "walnut"])

    assert r.status_code == 422
    assert "walnut" not in r.text


@pytest.mark.parametrize("corps", [{}, {"connus": "friend"}, {"connus": [1]}])
def test_demande_invalide(client, ana, corps):
    assert client.post("/tests-vocabulaire/en", json=corps, headers=ana).status_code == 422


def test_langue_non_geree_et_sans_session(client, ana):
    assert client.get("/tests-vocabulaire/fr", headers=ana).status_code == 422
    assert client.get("/tests-vocabulaire/en").status_code == 401
    assert client.post("/tests-vocabulaire/en", json={"connus": []}).status_code == 401


def test_claude_n_est_pas_appele(client, claude, ana):
    proposer(client, ana, mots_du_test(client, ana))

    assert claude.requetes == []


# --- Options, dans le navigateur ---


@pytest.fixture
def options(navigateur, ana):
    navigateur.connecter(ana)
    page = navigateur.contexte.new_page()
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    page.goto(f"{base}options/options.html")
    expect(page.get_by_role("group", name="Anglais")).to_be_visible()
    return page


def passer_le_test(options, connus):
    anglais = options.get_by_role("group", name="Anglais")
    anglais.get_by_role("button", name="Faire le test").click()
    for mot in connus:
        anglais.get_by_role("checkbox", name=mot, exact=True).check()
    anglais.get_by_role("button", name="Voir mon niveau").click()
    return anglais


def niveau_enregistre(client, entetes):
    return client.get("/niveaux", headers=entetes).json()["en"]


def test_ca3_accepter_enregistre_le_niveau(options, client, ana):
    anglais = passer_le_test(options, mots_des_tranches("en", "A1", "A2", "B1"))

    expect(anglais).to_contain_text("B1")
    expect(anglais).to_contain_text("estimation")
    anglais.get_by_role("button", name="Choisir ce niveau").click()

    expect(anglais.get_by_role("radio", name="B1")).to_be_checked()
    expect(anglais.get_by_role("checkbox")).to_have_count(0)
    assert niveau_enregistre(client, ana) == "B1"


def test_ca2_refuser_garde_le_niveau(options, client, ana):
    assert client.put("/niveaux/en", json={"niveau": "A2"}, headers=ana).status_code == 200
    options.reload()

    anglais = passer_le_test(options, mots_des_tranches("en", "A1", "A2", "B1"))
    expect(anglais).to_contain_text("B1")
    anglais.get_by_role("button", name="Garder mon niveau").click()

    expect(anglais.get_by_role("radio", name="A2")).to_be_checked()
    assert niveau_enregistre(client, ana) == "A2"


def test_ca6_annuler_n_enregistre_rien(options, client, ana):
    anglais = options.get_by_role("group", name="Anglais")
    anglais.get_by_role("button", name="Faire le test").click()
    anglais.get_by_role("checkbox", name="friend", exact=True).check()

    anglais.get_by_role("button", name="Annuler").click()

    expect(anglais.get_by_role("checkbox")).to_have_count(0)
    assert niveau_enregistre(client, ana) is None


def test_ca4_les_mots_inventes_sont_signales(options):
    anglais = passer_le_test(options, estimation.INVENTES["en"][:2])

    expect(anglais).to_contain_text("A1")
    expect(anglais).to_contain_text("2 mots inventés")
