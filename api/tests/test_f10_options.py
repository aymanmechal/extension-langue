"""F10, ma clé Claude et mon budget : options et popup, dans un vrai Chromium.

Fiche : docs/features/F10-claude-cle-budget-vitesse.md
"""

import pytest
from playwright.sync_api import expect

CLE = "sk-ant-api03-cle-perso-de-test-wxyz"


@pytest.fixture(autouse=True)
def _chiffrement(monkeypatch):
    monkeypatch.setenv("CLE_CHIFFREMENT", "secret-de-chiffrement-des-tests")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def ouvrir(navigateur, ana, fichier):
    navigateur.connecter(ana)
    page = navigateur.contexte.new_page()
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    page.goto(f"{base}{fichier}")
    return page


def test_ca10_enregistrer_puis_supprimer_sa_cle(navigateur, ana, client):
    page = ouvrir(navigateur, ana, "options/options.html")
    cle = page.get_by_role("group", name="Ta clé API Claude")

    cle.get_by_label("Ta clé API Claude").fill(CLE)
    cle.get_by_role("button", name="Enregistrer").click()

    expect(cle).to_contain_text("Clé enregistrée, se termine par …wxyz")
    expect(cle.get_by_label("Ta clé API Claude")).to_have_value("")
    assert CLE not in page.content()
    assert client.get("/claude/compte", headers=ana).json()["cle_perso"] is True

    cle.get_by_role("button", name="Supprimer").click()

    expect(cle).to_contain_text("Aucune clé")
    assert client.get("/claude/compte", headers=ana).json()["cle_perso"] is False


def test_ca10_budget_et_barre_dans_les_options_et_le_popup(navigateur, ana, client, db):
    db.execute(
        "INSERT INTO consommations_claude (utilisateur_id, modele, tokens_entree, tokens_sortie,"
        " cout_usd) SELECT id, 'claude-opus-5-5', 1, 1, 1 FROM utilisateurs"
    )
    page = ouvrir(navigateur, ana, "options/options.html")
    budget = page.get_by_role("group", name="Budget mensuel")

    budget.get_by_label("Budget mensuel ($)").fill("4")
    budget.get_by_role("button", name="Enregistrer").click()

    expect(page.get_by_text("Budget Claude ce mois : 75 % restant")).to_be_visible()
    assert client.get("/claude/compte", headers=ana).json()["budget_usd"] == 4

    popup = ouvrir(navigateur, ana, "popup/popup.html")
    expect(popup.get_by_text("Budget Claude ce mois : 75 % restant")).to_be_visible()


def test_ca10_budget_invalide_explique(navigateur, ana):
    page = ouvrir(navigateur, ana, "options/options.html")
    budget = page.get_by_role("group", name="Budget mensuel")

    budget.get_by_label("Budget mensuel ($)").fill("0")
    budget.get_by_role("button", name="Enregistrer").click()

    expect(budget.get_by_role("alert")).to_contain_text("budget")
