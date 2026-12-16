"""F05, apprendre cette page : le popup et l'article, dans un vrai Chromium.

Fiche : docs/features/F05-apprendre-cette-page.md
"""

import pytest
from playwright.sync_api import expect

MOTS = ["walnut", "lantern"]
ARTICLE = (
    "<nav>We have a thimble.</nav>"
    "<article><p>We have a walnut.</p><p>The lantern is old.</p>"
    "<div contenteditable>private kettle</div><textarea>private anvil</textarea></article>"
)


@pytest.fixture
def ana(inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


@pytest.fixture
def niveau_a1(client, ana):
    r = client.put("/niveaux/en", json={"niveau": "A1"}, headers=ana)
    assert r.status_code == 200


@pytest.fixture
def ouvrir(navigateur, ana, claude):
    """Affiche un article, puis le popup comme s'il était ouvert au-dessus."""
    navigateur.connecter(ana)
    claude.repond(
        {"traductions": [{"mot": m, "traduction": f"fr-{m}", "nom_propre": False} for m in MOTS]}
    )

    def _ouvrir(corps=ARTICLE, langue="en"):
        article = navigateur.ouvrir(corps, langue)
        popup = navigateur.contexte.new_page()
        base = navigateur.extension.url.removesuffix("fond/service-worker.js")
        popup.goto(f"{base}popup/popup.html")
        expect(apprendre(popup)).to_be_visible()
        article.bring_to_front()  # L'onglet actif est l'article, comme dans Chrome.
        return article, popup

    return _ouvrir


def apprendre(popup):
    return popup.get_by_role("button", name="Apprendre cette page")


def nombre_de_mots(db):
    return db.execute("SELECT count(*) FROM mots_utilisateur").fetchone()[0]


def test_un_clic_ajoute_les_mots_et_les_surligne(ouvrir, niveau_a1, claude, db):
    article, popup = ouvrir()

    apprendre(popup).click()

    for mot in MOTS:
        expect(popup.locator("body")).to_contain_text(mot)
        expect(popup.locator("body")).to_contain_text(f"fr-{mot}")
    assert nombre_de_mots(db) == 2
    assert db.execute("SELECT url, titre FROM pages").fetchall() == [
        ("http://article.test/", "Article")
    ]
    article.wait_for_function(
        "() => [...(CSS.highlights.get('mots-a-apprendre') ?? [])].map(String).sort().join()"
        " === 'lantern,walnut'"
    )
    # Le menu et les zones de saisie ne sont pas lus.
    for absent in ("thimble", "private", "kettle", "anvil"):
        assert absent not in claude.texte_recu()


def test_le_bouton_est_bloque_pendant_la_demande(ouvrir, niveau_a1, claude):
    claude.lenteurs = {"walnut": 1.5}
    _, popup = ouvrir()

    apprendre(popup).click()

    expect(popup.locator("body")).to_contain_text("en cours")
    expect(popup.get_by_role("button", name="cette page")).to_be_disabled()
    expect(popup.locator("body")).to_contain_text("fr-walnut")
    assert len(claude.requetes) == 1


def test_sans_niveau_le_popup_mene_aux_options(ouvrir, claude, db):
    _, popup = ouvrir()

    apprendre(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text("niveau")
    expect(popup.get_by_role("button", name="Régler mes niveaux")).to_be_visible()
    assert claude.requetes == []


@pytest.mark.parametrize(
    "corps, langue, message",
    [
        ("<p>Le matin est calme.</p>", "fr", "anglais"),
        ("<img alt=''>", "en", "texte"),
    ],
)
def test_page_illisible_le_popup_l_explique(ouvrir, niveau_a1, claude, db, corps, langue, message):
    _, popup = ouvrir(corps, langue)

    apprendre(popup).click()

    expect(popup.get_by_role("alert")).to_contain_text(message)
    assert claude.requetes == []
    assert nombre_de_mots(db) == 0


def test_claude_injoignable_le_popup_permet_de_recommencer(ouvrir, niveau_a1, claude, db):
    reponse = claude.corps
    _, popup = ouvrir()
    claude.tombe_en_panne(401)
    apprendre(popup).click()
    expect(popup.get_by_role("alert")).to_contain_text("Claude")
    assert nombre_de_mots(db) == 0

    claude.statut, claude.corps = 200, reponse
    popup.get_by_role("button", name="Réessayer").click()

    expect(popup.locator("body")).to_contain_text("fr-walnut")
    assert nombre_de_mots(db) == 2
