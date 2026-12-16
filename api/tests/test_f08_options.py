"""F08, test de vocabulaire intégré : la page des options, dans un vrai Chromium.

Fiche : docs/features/F08-test-de-vocabulaire.md
"""

import pytest
from playwright.sync_api import expect

from tests.test_f08_test_de_vocabulaire import tranche


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    assert client.put("/niveaux/en", json={"niveau": "A2"}, headers=entetes).status_code == 200
    return entetes


@pytest.fixture
def options(navigateur, ana):
    navigateur.connecter(ana)
    page = navigateur.contexte.new_page()
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    page.goto(f"{base}options/options.html")
    anglais = page.get_by_role("group", name="Anglais")
    anglais.get_by_role("button", name="Faire le test de vocabulaire").click()
    expect(anglais.get_by_role("checkbox")).to_have_count(36)
    return page, anglais


def cocher_a1_a_b1(client, ana, anglais):
    for mot in client.get("/tests-vocabulaire/en", headers=ana).json()["mots"]:
        if tranche(mot) in ("A1", "A2", "B1"):
            anglais.get_by_role("checkbox", name=mot, exact=True).check()


def niveau_enregistre(client, ana):
    return client.get("/niveaux", headers=ana).json()["en"]


def test_ca2_proposition_refusee_le_niveau_ne_change_pas(options, client, ana):
    page, anglais = options
    cocher_a1_a_b1(client, ana, anglais)

    anglais.get_by_role("button", name="Voir mon niveau").click()
    expect(anglais).to_contain_text("Niveau estimé : B1")
    expect(anglais).to_contain_text("estimation")
    anglais.get_by_role("button", name="Garder mon niveau").click()

    expect(anglais.get_by_role("checkbox")).to_have_count(0)
    assert niveau_enregistre(client, ana) == "A2"
    expect(page.locator('input[name="en"][value="A2"]')).to_be_checked()


def test_ca4_proposition_acceptee_le_niveau_est_enregistre(options, client, ana):
    page, anglais = options
    cocher_a1_a_b1(client, ana, anglais)

    anglais.get_by_role("button", name="Voir mon niveau").click()
    anglais.get_by_role("button", name="Choisir B1").click()

    expect(page.get_by_role("status")).to_contain_text("B1 enregistré")
    assert niveau_enregistre(client, ana) == "B1"
    expect(page.locator('input[name="en"][value="B1"]')).to_be_checked()


def test_test_abandonne_rien_n_est_enregistre(options, client, ana):
    page, anglais = options
    cocher_a1_a_b1(client, ana, anglais)

    anglais.get_by_role("button", name="Annuler").click()

    expect(anglais.get_by_role("checkbox")).to_have_count(0)
    assert niveau_enregistre(client, ana) == "A2"
    expect(page.locator('input[name="en"][value="A2"]')).to_be_checked()


def test_mots_inventes_coches_signales(options, client, ana):
    _, anglais = options
    for mot in client.get("/tests-vocabulaire/en", headers=ana).json()["mots"]:
        anglais.get_by_role("checkbox", name=mot, exact=True).check()

    anglais.get_by_role("button", name="Voir mon niveau").click()

    expect(anglais).to_contain_text("Niveau estimé : A1")
    expect(anglais).to_contain_text("6 mots inventés")
