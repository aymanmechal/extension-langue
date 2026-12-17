"""F11, tableau de bord : la page de l'extension et le thème sombre, dans un vrai Chromium.

Fiche : docs/features/F11-tableau-de-bord.md
"""

import re

import pytest
from playwright.sync_api import expect

SOMBRE = "rgb(28, 21, 18)"  # --bg du thème sombre, #1C1512


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


def enregistrer(client, entetes, langue, mot, statut="a_apprendre", traduction=None, phrase=None):
    corps = {"langue": langue, "mot": mot, "statut": statut,
             "traduction": traduction or f"trad {mot}", "phrase": phrase}  # fmt: skip
    r = client.put("/mots", json=corps, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["id"]


@pytest.fixture
def ouvrir(navigateur, ana):
    navigateur.connecter(ana)
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")

    def _ouvrir(chemin="tableau/tableau.html"):
        page = navigateur.contexte.new_page()
        page.goto(base + chemin)
        return page

    return _ouvrir


def chiffre(page, langue, nom):
    return page.locator(f'[data-langue="{langue}"] [data-chiffre="{nom}"]')


def test_ca5_ouvert_depuis_le_popup_avec_les_bons_chiffres(ouvrir, navigateur, client, db, ana):
    assert client.put("/niveaux/en", json={"niveau": "B2"}, headers=ana).status_code == 200
    for mot in ("walnut", "kettle", "pebble"):
        enregistrer(client, ana, "en", mot)
    enregistrer(client, ana, "en", "house", "connu")
    db.execute(
        "INSERT INTO parties (utilisateur_id, langue, nb_questions, score)"
        " SELECT id, 'en', 4, 55 FROM utilisateurs"
    )
    popup = ouvrir("popup/popup.html")

    with navigateur.contexte.expect_page() as nouvelle:
        popup.get_by_role("button", name="Tableau de bord").click()
    tableau = nouvelle.value

    expect(tableau).to_have_url(re.compile(r"tableau/tableau\.html$"))
    expect(chiffre(tableau, "en", "niveau")).to_have_text("B2")
    expect(chiffre(tableau, "en", "a_apprendre")).to_have_text("3")
    expect(chiffre(tableau, "en", "connus")).to_have_text("1")
    expect(chiffre(tableau, "en", "a_reviser")).to_have_text("3")
    expect(chiffre(tableau, "en", "meilleur_score")).to_have_text("55")
    expect(chiffre(tableau, "es", "a_apprendre")).to_have_text("0")
    expect(tableau.get_by_role("link", name="Test de vocabulaire")).to_be_visible()
    expect(tableau.get_by_role("link", name="Réglages")).to_be_visible()


def test_ca6_recherche_et_filtres(ouvrir, client, ana):
    enregistrer(client, ana, "en", "walnut", traduction="noix", phrase="A walnut here.")
    enregistrer(client, ana, "en", "house", "connu")
    enregistrer(client, ana, "es", "perro", traduction="chien")
    tableau = ouvrir()
    liste = tableau.locator("#liste li")
    expect(liste).to_have_count(3)
    expect(tableau.locator("#liste")).to_contain_text("noix")
    expect(tableau.locator("#liste")).to_contain_text("A walnut here.")

    tableau.locator("#filtre-langue").select_option("es")
    expect(liste).to_have_count(1)
    expect(liste).to_contain_text("perro")

    tableau.locator("#filtre-langue").select_option("")
    tableau.locator("#filtre-statut").select_option("connu")
    expect(liste).to_have_count(1)
    expect(liste).to_contain_text("house")

    tableau.locator("#filtre-statut").select_option("")
    tableau.get_by_label("Chercher un mot").fill("noi")
    expect(liste).to_have_count(1)
    expect(liste).to_contain_text("walnut")


def test_ca7_changer_le_statut_puis_retirer(ouvrir, client, db, ana):
    mot_id = enregistrer(client, ana, "en", "walnut", traduction="noix")
    tableau = ouvrir()
    ligne = tableau.locator(f'#liste li[data-mot-id="{mot_id}"]')

    ligne.get_by_role("button", name="Je le connais").click()
    expect(ligne.get_by_role("button", name="À apprendre")).to_be_visible()
    assert db.execute("SELECT statut FROM mots_utilisateur").fetchall() == [("connu",)]
    expect(chiffre(tableau, "en", "connus")).to_have_text("1")

    ligne.get_by_role("button", name="Retirer").click()
    expect(ligne).to_have_count(0)
    assert db.execute("SELECT count(*) FROM mots_utilisateur").fetchone() == (0,)


def test_ca8_le_html_d_une_phrase_reste_du_texte(ouvrir, client, ana):
    enregistrer(client, ana, "en", "walnut", traduction="<b>noix</b>",
                phrase="<img src=x onerror=alert(1)>")  # fmt: skip
    tableau = ouvrir()

    expect(tableau.locator("#liste")).to_contain_text("<img src=x onerror=alert(1)>")
    assert tableau.locator("main img, main b").count() == 0


def test_ca9_toutes_les_pages_en_theme_sombre(ouvrir):
    for chemin in ("popup/popup.html", "options/options.html", "quiz/quiz.html?langue=en",
                   "tableau/tableau.html"):  # fmt: skip
        page = ouvrir(chemin)
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        fond = page.evaluate("getComputedStyle(document.body).backgroundColor")
        assert fond == SOMBRE, chemin


def test_ca10_budget_cache_si_la_route_repond_404(ouvrir):
    tableau = ouvrir()

    expect(chiffre(tableau, "en", "a_apprendre")).to_have_text("0")
    expect(tableau.locator("#budget")).to_be_hidden()
