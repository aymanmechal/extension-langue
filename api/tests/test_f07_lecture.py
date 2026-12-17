"""F07, lire un article à mon niveau : le popup et la vue de lecture, dans un vrai Chromium.

Fiche : docs/features/F07-a-mon-niveau.md
"""

import pytest
from playwright.sync_api import expect

ARTICLE = "<article><p>We have a walnut.</p><p>The lantern is old.</p></article>"
REECRIT = ["We have a <b>house</b>.", "The lantern is old."]


@pytest.fixture
def ana(client, inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    entetes = inscrire("ana@exemple.fr")
    assert client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes).status_code == 200
    return entetes


@pytest.fixture
def ouvrir(navigateur, ana):
    navigateur.connecter(ana)

    def _ouvrir(corps=ARTICLE):
        article = navigateur.ouvrir(corps)
        popup = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        popup.goto(f"{base}popup/popup.html")
        expect(bouton(popup)).to_be_visible()
        article.bring_to_front()
        return article, popup

    return _ouvrir


def bouton(popup):
    return popup.get_by_role("button", name="À mon niveau")


def test_la_reecriture_s_ouvre_puis_se_ferme_sans_toucher_l_article(ouvrir, navigateur, claude):
    claude.repond({"paragraphes": REECRIT})
    article, popup = ouvrir()
    avant = article.content()

    with navigateur.contexte.expect_page() as nouvelle:
        bouton(popup).click()
    lecture = nouvelle.value
    corps = lecture.locator("body")

    expect(corps).to_contain_text("We have a <b>house</b>.")
    expect(corps).to_contain_text("The lantern is old.")
    expect(corps).to_contain_text("75 %")
    # « b » de la balise affichée en clair compte comme un mot connu : 9 sur 10.
    expect(corps).to_contain_text("90 %")
    expect(corps).to_contain_text("IA")
    assert lecture.locator("b").count() == 0

    with lecture.expect_event("close"):
        lecture.get_by_role("button", name="Revenir à l'article").click()
    assert article.content() == avant


def test_reponse_inutilisable_rien_ne_s_ouvre(ouvrir, navigateur, claude):
    claude.repond({"paragraphes": REECRIT}, arret="max_tokens")
    _, popup = ouvrir()
    pages = len(navigateur.contexte.pages)

    bouton(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("Claude")
    assert len(navigateur.contexte.pages) == pages


def test_article_trop_long_le_popup_le_dit(ouvrir, claude):
    _, popup = ouvrir(f"<article><p>{'word ' * 1100}</p></article>")

    bouton(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("trop long")
    assert claude.requetes == []
