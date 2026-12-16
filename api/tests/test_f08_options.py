"""F08, test de vocabulaire : la page des options, dans un vrai Chromium.

Fiche : docs/features/F08-test-de-vocabulaire.md
"""

import pytest
from playwright.sync_api import expect

from app.linguistique import MOTS_CONNUS, rang


@pytest.fixture
def options(navigateur, client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    assert client.put("/niveaux/en", json={"niveau": "A2"}, headers=entetes).status_code == 200
    navigateur.connecter(entetes)
    page = navigateur.contexte.new_page()
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    page.goto(f"{base}options/options.html")
    expect(page.get_by_role("radio", name="A2").first).to_be_checked()
    return page, entetes


def cocher_jusqu_a_b1(page):
    anglais = page.get_by_role("group", name="Anglais")
    anglais.get_by_role("button", name="Faire le test").click()
    cases = anglais.get_by_role("checkbox")
    expect(cases).to_have_count(28)
    for case in cases.all():
        mot = case.get_attribute("value")
        if rang(mot, "en") < MOTS_CONNUS["B1"]:
            case.check()
    anglais.get_by_role("button", name="Voir mon niveau").click()
    expect(anglais).to_contain_text("Niveau estimé : B1")
    return anglais


def niveau_enregistre(client, entetes):
    return client.get("/niveaux", headers=entetes).json()["en"]


def test_accepter_le_niveau_propose(options, client):
    page, entetes = options
    anglais = cocher_jusqu_a_b1(page)

    anglais.get_by_role("button", name="Choisir ce niveau").click()

    expect(anglais.get_by_role("radio", name="B1")).to_be_checked()
    assert niveau_enregistre(client, entetes) == "B1"


def test_ca2_refuser_le_niveau_propose(options, client):
    page, entetes = options
    anglais = cocher_jusqu_a_b1(page)

    anglais.get_by_role("button", name="Garder mon niveau").click()

    expect(anglais.get_by_role("checkbox")).to_have_count(0)
    expect(anglais.get_by_role("radio", name="A2")).to_be_checked()
    assert niveau_enregistre(client, entetes) == "A2"
