"""F03, enregistrer un mot : les boutons de la bulle, dans un vrai Chromium.

Fiche : docs/features/F03-enregistrer-un-mot.md
"""

import pytest
from playwright.sync_api import expect

PHRASE = "She left the bank."
ARTICLE = "<p>She left the <b id='mot'>bank</b>.</p>"


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


@pytest.fixture
def page(navigateur, ana):
    navigateur.connecter(ana)
    return navigateur.ouvrir(ARTICLE)


def bulle(page):
    return page.get_by_role("dialog", name="Traduction")


def bouton(page, nom):
    return bulle(page).get_by_role("button", name=nom, exact=True)


def mots(client, entetes):
    return client.get("/mots", params={"langue": "en"}, headers=entetes).json()


def test_ca1_apprendre_enregistre_le_mot_avec_sa_phrase(page, client, ana):
    page.dblclick("#mot")

    bouton(page, "Apprendre").click()

    expect(bulle(page)).to_contain_text("À apprendre")
    expect(bulle(page)).to_contain_text("banque")
    [mot] = mots(client, ana)
    assert (mot["lemme"], mot["statut"]) == ("bank", "a_apprendre")
    assert (mot["traduction"], mot["phrase"]) == ("banque", PHRASE)


def test_ca4_le_statut_est_rappele_plus_tard_et_peut_changer(page, client, ana):
    page.dblclick("#mot")
    bouton(page, "Apprendre").click()
    expect(bulle(page)).to_contain_text("À apprendre")
    page.keyboard.press("Escape")

    page.dblclick("#mot")
    expect(bulle(page)).to_contain_text("À apprendre")
    bouton(page, "Je connais").click()

    expect(bulle(page)).to_contain_text("Connu")
    expect(bulle(page)).not_to_contain_text("À apprendre")
    assert [m["statut"] for m in mots(client, ana)] == ["connu"]


def test_un_mot_jamais_enregistre_n_affiche_aucun_statut(page):
    page.dblclick("#mot")

    expect(bouton(page, "Apprendre")).to_be_visible()
    expect(bouton(page, "Je connais")).to_be_visible()
    expect(bulle(page)).not_to_contain_text("À apprendre")
    expect(bulle(page)).not_to_contain_text("Connu")


def test_api_eteinte_la_bulle_garde_la_traduction(page, navigateur, client, ana):
    page.dblclick("#mot")
    expect(bouton(page, "Apprendre")).to_be_visible()
    navigateur.extension.evaluate(
        "() => { self.vraiFetch = self.fetch;"
        " self.fetch = async () => { throw new TypeError('API éteinte'); }; }"
    )
    try:
        bouton(page, "Apprendre").click()

        expect(bulle(page)).to_contain_text("pas enregistré")
        expect(bulle(page)).to_contain_text("banque")
        expect(bulle(page)).not_to_contain_text("À apprendre")
    finally:
        navigateur.extension.evaluate("() => { self.fetch = self.vraiFetch; }")
    assert mots(client, ana) == []
