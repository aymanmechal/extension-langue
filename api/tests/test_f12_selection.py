"""F12, agir sur une sélection : le menu et « À mon niveau » sur les paragraphes choisis, dans Chromium.

Fiche : docs/features/F12-agir-sur-une-selection.md
"""

import pytest
from playwright.sync_api import expect

ARTICLE = (
    "<article><p id='un'>The cat is here.</p><p id='deux'>We have a walnut.</p>"
    "<p id='trois'>The lantern is old.</p></article>"
)


@pytest.fixture
def ana(client, inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    entetes = inscrire("ana@exemple.fr")
    assert client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes).status_code == 200
    return entetes


@pytest.fixture
def ouvrir(navigateur, ana):
    navigateur.connecter(ana)
    return navigateur.ouvrir


def menu(page):
    return page.get_by_role("toolbar", name="Mot à mot")


def bandeau(page):
    return page.get_by_role("region", name="À mon niveau")


def selectionner(page, selecteur, debut, fin):
    """Sélection à la souris, du premier mot `debut` au dernier mot `fin` de l'élément."""
    depart, arrivee = page.evaluate(
        """([selecteur, debut, fin]) => {
            const noeud = document.querySelector(selecteur).firstChild;
            const rect = (i, n) => {
                const plage = document.createRange();
                plage.setStart(noeud, i);
                plage.setEnd(noeud, i + n);
                return plage.getBoundingClientRect();
            };
            const a = rect(noeud.data.indexOf(debut), debut.length);
            const b = rect(noeud.data.lastIndexOf(fin), fin.length);
            return [[a.left + 1, a.top + a.height / 2], [b.right - 1, b.top + b.height / 2]];
        }""",
        [selecteur, debut, fin],
    )
    page.mouse.move(*depart)
    page.mouse.down()
    page.mouse.move(*arrivee, steps=5)
    page.mouse.up()


def test_ca1_une_selection_de_plusieurs_mots_ouvre_le_menu(ouvrir):
    page = ouvrir(ARTICLE)

    selectionner(page, "#deux", "have", "walnut")

    expect(menu(page).get_by_role("button", name="À mon niveau")).to_be_visible()
    expect(menu(page).get_by_role("button", name="Traduire")).to_be_visible()


def test_ca2_le_double_clic_sur_un_mot_garde_la_bulle_sans_menu(ouvrir):
    page = ouvrir("<p>She left the <b id='mot'>bank</b>.</p>")

    page.dblclick("#mot")

    expect(page.get_by_role("dialog", name="Traduction")).to_contain_text("banque")
    expect(menu(page)).to_have_count(0)


def test_ca3_seul_le_paragraphe_selectionne_est_reecrit(ouvrir, claude):
    page = ouvrir(ARTICLE)
    avant = page.content()
    selectionner(page, "#deux", "have", "walnut")
    claude.repond({"paragraphes": ["We have a nut."]})

    menu(page).get_by_role("button", name="À mon niveau").click()

    expect(page.locator("#deux")).to_have_text("We have a nut.")
    expect(page.locator("#un")).to_have_text("The cat is here.")
    expect(page.locator("#trois")).to_have_text("The lantern is old.")
    envoye = str(claude.requetes[-1]["messages"])
    assert "We have a walnut." in envoye
    assert "cat" not in envoye and "lantern" not in envoye
    expect(menu(page)).to_have_count(0)

    bandeau(page).get_by_role("button", name="Revenir au texte original").click()
    expect(bandeau(page)).to_have_count(0)
    assert page.content() == avant


def test_ca4_selection_trop_longue_message_clair_sans_claude(ouvrir, claude):
    page = ouvrir(f"<p id='long' style='font-size: 4px'>{'word ' * 1020}</p>")
    # Un triple-clic déclencherait le double-clic de F02, qui appelle Claude pour un mot.
    selectionner(page, "#long", "word", "word")

    menu(page).get_by_role("button", name="À mon niveau").click()

    expect(menu(page)).to_contain_text("Sélection trop longue : 5 000 caractères au plus")
    assert claude.requetes == []


def test_le_menu_se_ferme_quand_la_selection_devient_vide(ouvrir):
    page = ouvrir(ARTICLE)
    selectionner(page, "#deux", "have", "walnut")
    expect(menu(page)).to_have_count(1)

    page.evaluate("getSelection().removeAllRanges()")

    expect(menu(page)).to_have_count(0)
