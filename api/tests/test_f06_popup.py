"""F06, réviser au bon moment : le popup, dans un vrai Chromium.

Fiche : docs/features/F06-reviser.md
"""

import pytest
from playwright.sync_api import expect

from tests.test_f06_reviser import enregistrer, etat, regler


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


@pytest.fixture
def popup(navigateur, ana):
    navigateur.connecter(ana)

    def _ouvrir():
        page = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        page.goto(f"{base}popup/popup.html")
        expect(page.get_by_role("button", name="Apprendre cette page")).to_be_visible()
        return page

    return _ouvrir


def test_ca8_reviser_deux_mots_dans_le_popup(popup, client, ana, db):
    walnut = enregistrer(client, ana, "walnut")
    lantern = enregistrer(client, ana, "lantern")
    regler(db, lantern, etape=1, dans_jours=-1)  # En retard : proposé en premier.
    page = popup()

    expect(page.locator("body")).to_contain_text("2 mots à réviser")
    page.get_by_role("button", name="Réviser", exact=True).click()

    carte = page.locator("#revision")
    expect(carte).to_contain_text("lantern")
    expect(carte).to_contain_text("The lantern is here.")
    expect(carte).not_to_contain_text("fr-lantern")
    page.get_by_role("button", name="Voir la réponse").click()
    expect(carte).to_contain_text("fr-lantern")
    page.get_by_role("button", name="Je savais", exact=True).click()

    expect(carte).to_contain_text("walnut")
    expect(carte).not_to_contain_text("fr-walnut")
    page.get_by_role("button", name="Voir la réponse").click()
    page.get_by_role("button", name="Je ne savais pas").click()

    expect(page.locator("body")).to_contain_text("Aucun mot à réviser")
    assert etat(db, lantern) == (2, 3)
    assert etat(db, walnut) == (0, 1)


def test_aucun_mot_a_reviser_le_popup_le_dit(popup):
    page = popup()

    expect(page.locator("body")).to_contain_text("Aucun mot à réviser")
    expect(page.get_by_role("button", name="Réviser", exact=True)).to_be_hidden()


def test_le_texte_du_mot_n_est_pas_interprete(popup, client, ana, db):
    enregistrer(client, ana, "walnut")
    db.execute("UPDATE mots_utilisateur SET phrase = '<img src=x onerror=alert(1)> walnut'")
    page = popup()

    page.get_by_role("button", name="Réviser", exact=True).click()

    expect(page.locator("#revision")).to_contain_text("<img src=x onerror=alert(1)> walnut")
    assert page.locator("#revision img").count() == 0


def test_la_revision_disparait_au_changement_de_compte(popup, client, ana, inscrire):
    from tests.test_f05_controle import changer_de_compte

    inscrire("bob@exemple.fr")
    enregistrer(client, ana, "walnut")
    page = popup()
    page.get_by_role("button", name="Réviser", exact=True).click()
    expect(page.locator("#revision")).to_contain_text("walnut")

    changer_de_compte(page, "bob@exemple.fr")

    expect(page.locator("body")).not_to_contain_text("walnut")
    expect(page.locator("body")).to_contain_text("Aucun mot à réviser")
