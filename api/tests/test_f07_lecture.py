"""F07, lire un article à mon niveau : le popup et la vue de lecture, dans un vrai Chromium.

Fiche : docs/features/F07-a-mon-niveau.md
"""

from playwright.sync_api import expect

from tests.test_f05_popup import ana, niveau_a1, ouvrir  # noqa: F401

ARTICLE = "<article><p>We have a walnut.</p><p>The lantern is old.</p></article>"
REECRIT = {"paragraphes": ["We have a nut.", "The lamp is old."]}


def a_mon_niveau(popup):
    return popup.get_by_role("button", name="À mon niveau")


def vue(article):
    return article.get_by_role("dialog", name="Article à mon niveau")


def test_ca3_la_vue_s_affiche_puis_se_ferme_sans_changer_la_page(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(ARTICLE)
    claude.repond(REECRIT)
    avant = article.evaluate("document.documentElement.outerHTML")

    a_mon_niveau(popup).click()

    expect(popup.locator("body")).to_contain_text("affiché sur la page")
    expect(vue(article)).to_contain_text("We have a nut.")
    expect(vue(article)).to_contain_text("The lamp is old.")
    expect(vue(article)).to_contain_text("par une IA")
    expect(vue(article)).to_contain_text("Mots connus : 75 % dans l'article")
    expect(vue(article)).to_contain_text("Article")  # Le titre de la page.
    vue(article).get_by_role("button", name="Revenir à l'article").click()

    expect(vue(article)).to_have_count(0)
    assert article.evaluate("document.documentElement.outerHTML") == avant


def test_echap_ferme_la_vue(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(ARTICLE)
    claude.repond(REECRIT)
    a_mon_niveau(popup).click()
    expect(vue(article)).to_be_visible()

    article.keyboard.press("Escape")

    expect(vue(article)).to_have_count(0)


def test_ca4_une_reponse_coupee_n_affiche_rien(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(ARTICLE)
    claude.repond(REECRIT, arret="max_tokens")

    a_mon_niveau(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("Claude")
    expect(popup.get_by_role("button", name="Réessayer")).to_be_visible()
    expect(vue(article)).to_have_count(0)


def test_ca5_un_article_trop_long_est_explique(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(f"<article><p>{'We have a walnut. ' * 300}</p></article>")

    a_mon_niveau(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("trop long")
    expect(popup.get_by_role("alert")).to_contain_text("5 000")
    expect(popup.get_by_role("button", name="Réessayer")).to_be_hidden()
    assert claude.requetes == []
    expect(vue(article)).to_have_count(0)


def test_sans_niveau_le_popup_mene_aux_options(ouvrir, claude):  # noqa: F811
    _, popup = ouvrir(ARTICLE)

    a_mon_niveau(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("niveau")
    expect(popup.get_by_role("button", name="Régler mes niveaux")).to_be_visible()
    assert claude.requetes == []


def test_le_texte_de_claude_n_est_pas_interprete(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(ARTICLE)
    claude.repond({"paragraphes": ["<img src=x onerror=alert(1)> We have a nut."]})

    a_mon_niveau(popup).click()

    expect(vue(article)).to_contain_text("<img src=x onerror=alert(1)> We have a nut.")
    assert vue(article).locator("img").count() == 0


def test_seul_le_texte_part_vers_claude(ouvrir, niveau_a1, claude):  # noqa: F811
    article, popup = ouvrir(ARTICLE)
    claude.repond(REECRIT)

    a_mon_niveau(popup).click()

    expect(vue(article)).to_be_visible()
    assert "walnut" in claude.texte_recu()
    assert "article.test" not in claude.texte_recu()
