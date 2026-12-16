"""F06, réviser au bon moment : le popup, dans un vrai Chromium.

Fiche : docs/features/F06-reviser.md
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

    def _ouvrir():
        popup = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        popup.goto(f"{base}popup/popup.html")
        expect(popup.get_by_role("button", name="Apprendre cette page")).to_be_visible()
        return popup

    return _ouvrir


def enregistrer(client, entetes, mot):
    corps = {
        "langue": "en",
        "mot": mot,
        "statut": "a_apprendre",
        "traduction": f"fr-{mot}",
        "phrase": f"We have a {mot}.",
    }
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def test_reviser_un_mot_de_bout_en_bout(ouvrir, client, ana, db):
    enregistrer(client, ana, "walnut")
    popup = ouvrir()
    corps = popup.locator("body")

    expect(corps).to_contain_text("1 mot à réviser")
    popup.get_by_role("button", name="Réviser").click()
    expect(corps).to_contain_text("walnut")
    expect(corps).to_contain_text("We have a walnut.")
    expect(corps).not_to_contain_text("fr-walnut")

    popup.get_by_role("button", name="Voir la réponse").click()
    expect(corps).to_contain_text("fr-walnut")
    popup.get_by_role("button", name="Je savais").click()

    expect(corps).to_contain_text("Aucun mot à réviser")
    assert db.execute("SELECT etape FROM mots_utilisateur").fetchone() == (1,)
    assert db.execute("SELECT reussie FROM revisions").fetchall() == [(True,)]


def test_je_ne_savais_pas_passe_au_mot_suivant(ouvrir, client, ana, db):
    enregistrer(client, ana, "walnut")
    enregistrer(client, ana, "lantern")
    popup = ouvrir()
    corps = popup.locator("body")

    expect(corps).to_contain_text("2 mots à réviser")
    popup.get_by_role("button", name="Réviser").click()
    popup.get_by_role("button", name="Voir la réponse").click()
    popup.get_by_role("button", name="Je ne savais pas").click()

    expect(corps).to_contain_text("1 mot à réviser")
    expect(popup.get_by_role("button", name="Voir la réponse")).to_be_visible()
    assert db.execute("SELECT reussie FROM revisions").fetchall() == [(False,)]


def test_aucun_mot_a_reviser(ouvrir):
    popup = ouvrir()

    expect(popup.locator("body")).to_contain_text("Aucun mot à réviser")
    expect(popup.get_by_role("button", name="Réviser")).to_be_hidden()


def test_le_texte_du_mot_n_est_pas_interprete(ouvrir, client, ana, db):
    corps = {
        "langue": "en",
        "mot": "walnut",
        "statut": "a_apprendre",
        "traduction": "<b>gras</b>",
        "phrase": "<img src=x onerror=alert(1)>",
    }
    assert client.put("/mots", json=corps, headers=ana).status_code == 200
    popup = ouvrir()

    popup.get_by_role("button", name="Réviser").click()
    popup.get_by_role("button", name="Voir la réponse").click()

    expect(popup.locator("body")).to_contain_text("<b>gras</b>")
    expect(popup.locator("body")).to_contain_text("<img src=x onerror=alert(1)>")
    assert popup.locator("main img, main b").count() == 0
