"""F13, mots acquis : le popup et le tableau de bord, dans un vrai Chromium.

Fiche : docs/features/F13-mots-acquis.md
"""

import pytest
from playwright.sync_api import expect


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


@pytest.fixture
def ouvrir(navigateur, ana):
    navigateur.connecter(ana)
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")

    def _ouvrir(chemin):
        page = navigateur.contexte.new_page()
        page.goto(base + chemin)
        return page

    return _ouvrir


def test_ca10_je_savais_puis_la_statistique(ouvrir, client, ana, db):
    corps = {"langue": "en", "mot": "walnut", "statut": "a_apprendre", "traduction": "noix"}
    assert client.put("/mots", json=corps, headers=ana).status_code == 200
    popup = ouvrir("popup/popup.html")
    expect(popup.locator("body")).to_contain_text("1 mot à réviser")
    expect(popup.locator("#acquis")).to_be_hidden()

    popup.get_by_role("button", name="Réviser").click()
    popup.get_by_role("button", name="Voir la réponse").click()
    popup.get_by_role("button", name="Je savais").click()

    expect(popup.locator("#acquis")).to_have_text("1 mot acquis grâce à Mot à mot")
    assert db.execute("SELECT statut FROM mots_utilisateur").fetchall() == [("connu",)]
    tableau = ouvrir("tableau/tableau.html")
    acquis = tableau.locator('[data-langue="en"] [data-chiffre="acquis"]')
    expect(acquis).to_have_text("1")
    expect(tableau.locator('[data-langue="en"]')).to_contain_text(
        "Mots acquis grâce à Mot à mot"
    )
