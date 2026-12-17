"""F07, à mon niveau : la réécriture remplace le texte dans la page, dans un vrai Chromium.

Fiche : docs/features/F07-a-mon-niveau.md
"""

import pytest
from playwright.sync_api import expect

ARTICLE = (
    "<article><p id='un'>We have a <i>walnut</i>.</p><p id='deux'>The lantern is old.</p></article>"
)
REECRIT = ["We have a <b>house</b>.", "The lantern is old."]
SURLIGNES = """() => [...(CSS.highlights.get("mots-a-apprendre") ?? [])]
    .map(plage => plage.toString()).sort()"""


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
        expect(reecrire(popup)).to_be_visible()
        article.bring_to_front()
        return article, popup

    return _ouvrir


def reecrire(popup):
    return popup.get_by_role("button", name="À mon niveau")


def bandeau(page):
    return page.get_by_role("region", name="À mon niveau")


def double_cliquer(page, mot):
    """Double-clic de souris réel sur la première occurrence de `mot` dans la page."""
    x, y = page.evaluate(
        """mot => {
            const marcheur = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            while (marcheur.nextNode()) {
                const i = marcheur.currentNode.data.indexOf(mot);
                if (i < 0) continue;
                const plage = document.createRange();
                plage.setStart(marcheur.currentNode, i);
                plage.setEnd(marcheur.currentNode, i + mot.length);
                const r = plage.getBoundingClientRect();
                return [r.x + r.width / 2, r.y + r.height / 2];
            }
            throw new Error("mot absent : " + mot);
        }""",
        mot,
    )
    page.mouse.dblclick(x, y)


def test_ca5_ca6_le_texte_est_remplace_dans_ses_elements(ouvrir, navigateur, claude):
    claude.repond({"paragraphes": REECRIT})
    article, popup = ouvrir()
    pages = len(navigateur.contexte.pages)

    reecrire(popup).click()

    expect(article.locator("#un")).to_have_text("We have a <b>house</b>.")
    expect(article.locator("#deux")).to_have_text("The lantern is old.")
    assert article.locator("article b").count() == 0
    expect(bandeau(article)).to_contain_text("75 %")
    # « b » de la balise affichée en clair compte comme un mot connu : 9 sur 10.
    expect(bandeau(article)).to_contain_text("90 %")
    expect(bandeau(article)).to_contain_text("IA")
    assert len(navigateur.contexte.pages) == pages


def test_ca3_revenir_rend_la_page_a_l_identique(ouvrir, claude):
    claude.repond({"paragraphes": REECRIT})
    article, popup = ouvrir()
    avant = article.content()

    reecrire(popup).click()
    expect(article.locator("#un")).to_have_text("We have a <b>house</b>.")
    bandeau(article).get_by_role("button", name="Revenir au texte original").click()

    expect(bandeau(article)).to_have_count(0)
    assert article.content() == avant


def test_ca4_reponse_inutilisable_la_page_n_est_pas_modifiee(ouvrir, claude):
    claude.repond({"paragraphes": REECRIT}, arret="max_tokens")
    article, popup = ouvrir()
    avant = article.content()

    reecrire(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("Claude")
    expect(bandeau(article)).to_have_count(0)
    assert article.content() == avant


def test_ca7_le_texte_reecrit_se_traduit_s_apprend_et_se_surligne(ouvrir, claude, client, ana):
    corps = {"langue": "en", "mot": "lantern", "statut": "a_apprendre", "traduction": "lanterne"}
    assert client.put("/mots", json=corps, headers=ana).status_code == 200
    claude.repond({"paragraphes": ["We have a house.", "The lamp is old, the lantern too."]})
    article, popup = ouvrir()

    reecrire(popup).click()
    expect(article.locator("#un")).to_have_text("We have a house.")
    article.wait_for_function(
        f"() => JSON.stringify(({SURLIGNES})()) === JSON.stringify(['lantern'])"
    )

    claude.repond({"traduction": "maison", "nature": "nom"})
    double_cliquer(article, "house")
    bulle = article.get_by_role("dialog", name="Traduction")
    expect(bulle).to_contain_text("maison")
    bulle.get_by_role("button", name="Apprendre", exact=True).click()
    expect(bulle).to_contain_text("À apprendre")

    mots = client.get("/mots", params={"langue": "en"}, headers=ana).json()
    house = next(m for m in mots if m["lemme"] == "house")
    assert house["phrase"] == "We have a house."
    article.wait_for_function(
        f"() => JSON.stringify(({SURLIGNES})()) === JSON.stringify(['house', 'lantern'])"
    )


def test_ca8_moins_de_paragraphes_que_de_blocs(ouvrir, claude):
    claude.repond({"paragraphes": ["We have a house."]})
    article, popup = ouvrir()
    avant = article.content()

    reecrire(popup).click()

    expect(article.locator("#un")).to_have_text("We have a house.")
    expect(article.locator("#deux")).to_have_text("")
    bandeau(article).get_by_role("button", name="Revenir au texte original").click()
    expect(bandeau(article)).to_have_count(0)
    assert article.content() == avant


def test_plus_de_paragraphes_que_de_blocs_rien_n_est_perdu(ouvrir, claude):
    claude.repond({"paragraphes": ["We have a house.", "The lamp is old.", "It is red."]})
    article, popup = ouvrir()

    reecrire(popup).click()

    expect(article.locator("#deux")).to_have_text("The lamp is old. It is red.")


def test_relancer_repart_du_texte_original(ouvrir, claude):
    claude.repond({"paragraphes": REECRIT})
    article, popup = ouvrir()
    reecrire(popup).click()
    expect(article.locator("#un")).to_have_text("We have a <b>house</b>.")

    reecrire(popup).click()

    expect(bandeau(article)).to_have_count(1)
    expect(article.locator("#un")).to_have_text("We have a <b>house</b>.")
    texte_envoye = claude.requetes[-1]["messages"][0]["content"]
    assert "walnut" in str(texte_envoye)
