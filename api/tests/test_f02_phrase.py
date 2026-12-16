"""F02 : la phrase envoyée à Claude, selon le HTML de la page.

Défauts trouvés par le contrôle indépendant du 2026-12-16.
Fiche : docs/features/F02-traduire-un-mot.md
"""

import json

import pytest
from playwright.sync_api import expect


@pytest.fixture
def phrase_envoyee(navigateur, inscrire, claude):
    navigateur.connecter(inscrire("ana@exemple.fr"))

    def _phrase_envoyee(corps, preparer=lambda page: None):
        page = navigateur.ouvrir(corps)
        preparer(page)
        page.dblclick("#mot")
        bulle = page.get_by_role("dialog", name="Traduction")
        expect(bulle).to_contain_text("banque")
        [requete] = claude.requetes
        return json.loads(requete["messages"][0]["content"])["phrase"]

    return _phrase_envoyee


@pytest.mark.parametrize(
    "corps, phrase",
    [
        ("<p>She left the<br><b id='mot'>bank</b> today.</p>", "She left the bank today."),
        ("<p>She left the <b id='mot'>bank</b><br>at noon.</p>", "She left the bank at noon."),
        # Un titre ou un paragraphe voisin n'est pas la même phrase.
        ("<div><h2>News</h2><b id='mot'>bank</b> is open.</div>", "bank is open."),
        ("<div>The <b id='mot'>bank</b><p>Other text.</p></div>", "The bank"),
        (
            "<div>The <script>var secret = 'x'</script><b id='mot'>bank</b> is open.</div>",
            "The bank is open.",
        ),
        # Un mot coupé par une balise de mise en forme reste un seul mot.
        ("<p>The old <b id='mot'>ban</b><i>ks</i> close.</p>", "The old banks close."),
    ],
)
def test_les_balises_separent_les_mots_comme_a_l_ecran(phrase_envoyee, corps, phrase):
    assert phrase_envoyee(corps) == phrase


@pytest.mark.parametrize(
    "zone",
    [
        "<span id='zone' contenteditable>draft</span>",
        "<textarea id='zone'>draft</textarea>",
    ],
)
def test_le_contenu_d_une_zone_de_saisie_voisine_n_est_pas_envoye(phrase_envoyee, zone):
    def saisir(page):
        page.click("#zone")
        page.keyboard.type("typed secret")

    phrase = phrase_envoyee(f"<div><b id='mot'>bank</b> {zone} is open.</div>", saisir)

    assert phrase == "bank is open."


def test_rien_n_est_lu_autour_d_un_element_fige_dans_un_editeur(navigateur, inscrire, claude):
    # Comme une mention dans un éditeur de messages : elle est figée, mais le brouillon est privé.
    navigateur.connecter(inscrire("ana@exemple.fr"))
    page = navigateur.ouvrir(
        "<div contenteditable>private draft"
        " <span contenteditable='false'><b id='mot'>bank</b></span></div>"
    )

    page.dblclick("#mot")

    page.wait_for_timeout(500)
    expect(page.get_by_role("dialog", name="Traduction")).to_have_count(0)
    assert claude.requetes == []


@pytest.mark.parametrize(
    "element",
    [
        "<img alt='' width='9' height='9'>",
        "<svg width='9' height='9'><title>External link</title></svg> ",
        "<button>Edit</button>",
    ],
)
def test_une_image_ou_un_bouton_separe_les_mots(phrase_envoyee, element):
    corps = f"<p>The <b id='mot'>bank</b>{element}opens.</p>"

    assert phrase_envoyee(corps) == "The bank opens."


# Le mot visé est du texte brut : dans une balise <b>, le défaut passait inaperçu.
@pytest.mark.parametrize("attributs", ["", "onmousedown='event.preventDefault()'"])
@pytest.mark.parametrize("zone", ["<div id='zone' contenteditable></div>", "<p id='zone'></p>"])
def test_un_bouton_ne_traduit_pas_le_mot_selectionne_ailleurs(
    navigateur, inscrire, claude, zone, attributs
):
    navigateur.connecter(inscrire("ana@exemple.fr"))
    page = navigateur.ouvrir(f"{zone}<button id='gras' {attributs}>Bold</button>")
    page.evaluate("""() => {
        const zone = document.querySelector("#zone");
        zone.textContent = "my typed secret about bank";
        zone.focus();
        getSelection().setBaseAndExtent(zone.firstChild, 22, zone.firstChild, 26);
    }""")

    page.dblclick("#gras")

    page.wait_for_timeout(500)
    expect(page.get_by_role("dialog", name="Traduction")).to_have_count(0)
    assert claude.requetes == []


def test_un_double_clic_autour_d_un_editeur_ne_lit_pas_son_contenu(navigateur, inscrire, claude):
    navigateur.connecter(inscrire("ana@exemple.fr"))
    # Le cadre contient l'éditeur : le clic tombe sur le cadre, la sélection reste dans l'éditeur.
    page = navigateur.ouvrir(
        "<div id='cadre' style='padding: 60px; user-select: none'>"
        "<div id='zone' contenteditable style='user-select: text'>my typed secret about bank</div>"
        "</div>"
    )
    page.evaluate("""() => {
        const texte = document.querySelector("#zone").firstChild;
        document.querySelector("#zone").focus();
        getSelection().setBaseAndExtent(texte, 22, texte, 26);
    }""")

    page.dblclick("#cadre", position={"x": 10, "y": 10})

    page.wait_for_timeout(500)
    expect(page.get_by_role("dialog", name="Traduction")).to_have_count(0)
    assert claude.requetes == []


def test_une_zone_modifiable_par_le_style_n_est_pas_envoyee(phrase_envoyee):
    zone = "<span id='zone' tabindex='0' style='-webkit-user-modify: read-write'>draft</span>"

    phrase = phrase_envoyee(f"<div><b id='mot'>bank</b> {zone} is open.</div>")

    assert phrase == "bank is open."
