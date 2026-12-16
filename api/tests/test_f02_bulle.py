"""F02, traduire un mot dans sa phrase : la bulle, dans un vrai Chromium.

Fiche : docs/features/F02-traduire-un-mot.md
"""

import pytest
from playwright.sync_api import expect

ARTICLE = "<p>She left the <b id='mot'>bank</b>. It was late.</p><p id='autre'>Private note.</p>"


@pytest.fixture
def connecte(navigateur, inscrire):
    navigateur.connecter(inscrire("ana@exemple.fr"))
    return navigateur


def bulle(page):
    return page.get_by_role("dialog", name="Traduction")


def aucune_bulle(page, claude):
    page.wait_for_timeout(500)
    expect(bulle(page)).to_have_count(0)
    assert claude.requetes == []


def test_ca6_double_clic_affiche_la_traduction_et_echap_la_ferme(connecte, claude):
    page = connecte.ouvrir(ARTICLE)

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text("banque")
    expect(bulle(page)).to_contain_text("nom")
    page.keyboard.press("Escape")
    expect(bulle(page)).to_have_count(0)


def test_cliquer_ailleurs_ferme_la_bulle(connecte, claude):
    page = connecte.ouvrir(ARTICLE + "<p id='loin' style='margin-top: 400px'>Far away.</p>")
    page.dblclick("#mot")
    expect(bulle(page)).to_contain_text("banque")

    page.click("#loin")

    expect(bulle(page)).to_have_count(0)


def test_seule_la_phrase_du_mot_est_envoyee(connecte, claude):
    page = connecte.ouvrir(ARTICLE)

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text("banque")
    assert "She left the bank." in claude.texte_recu()
    assert "It was late" not in claude.texte_recu()
    assert "Private note" not in claude.texte_recu()
    assert "article.test" not in claude.texte_recu()


def test_une_phrase_tres_longue_est_coupee_autour_du_mot(connecte, claude):
    page = connecte.ouvrir(f"<p>{'many words ' * 80}<b id='mot'>bank</b>{' and more' * 80}.</p>")

    page.dblclick("#mot")

    # Au-delà de 500 caractères, l'API aurait refusé la demande.
    expect(bulle(page)).to_contain_text("banque")


def test_ca7_du_html_dans_la_traduction_reste_du_texte(connecte, claude):
    piege = "<img src=x onerror=alert(1)>"
    claude.repond({"traduction": piege, "nature": "nom"})
    page = connecte.ouvrir(ARTICLE)

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text(piege)
    expect(bulle(page).locator("img")).to_have_count(0)


@pytest.mark.parametrize(
    "zone",
    [
        "<input id='zone' value='bank'>",
        "<textarea id='zone'>bank</textarea>",
        "<div id='zone' contenteditable>bank</div>",
    ],
)
def test_ca8_aucune_bulle_dans_une_zone_de_saisie(connecte, claude, zone):
    page = connecte.ouvrir(zone)

    page.dblclick("#zone", position={"x": 12, "y": 10})

    aucune_bulle(page, claude)


def test_aucune_bulle_dans_une_autre_langue(connecte, claude):
    page = connecte.ouvrir("<p>La <b id='mot'>banque</b> est ouverte.</p>", langue="fr")

    page.dblclick("#mot")

    aucune_bulle(page, claude)


def test_la_langue_est_detectee_sans_attribut_lang(connecte, claude):
    claude.repond({"traduction": "maison", "nature": "nom"})
    texte = "Las casas de este pueblo son blancas y sus calles son muy estrechas. " * 5
    page = connecte.ouvrir(f"<p>{texte}</p><p>Mi <b id='mot'>casa</b> es pequeña.</p>", langue=None)

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text("maison")


def test_une_reponse_en_retard_ne_remplace_pas_la_bulle_suivante(connecte, claude):
    page = connecte.ouvrir(
        "<p>The <b id='lent'>river</b> is deep.</p>"
        "<p style='margin-top: 400px'>She left the <b id='mot'>bank</b>.</p>"
    )
    claude.lenteurs = {"The river is deep": 1.5}
    claude.repond({"traduction": "fleuve", "nature": "nom"})
    page.dblclick("#lent")
    page.wait_for_timeout(500)
    claude.repond({"traduction": "banque", "nature": "nom"})

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text("banque")
    page.wait_for_timeout(1800)
    expect(bulle(page)).to_have_count(1)
    expect(bulle(page)).to_contain_text("banque")


def test_claude_en_panne_permet_de_reessayer(connecte, claude):
    claude.tombe_en_panne(401)
    page = connecte.ouvrir(ARTICLE)
    page.dblclick("#mot")
    reessayer = bulle(page).get_by_role("button", name="Réessayer")
    expect(reessayer).to_be_visible()

    claude.repond({"traduction": "banque", "nature": "nom"})
    reessayer.click()

    expect(bulle(page)).to_contain_text("banque")


def test_sans_connexion_la_bulle_invite_a_se_connecter(navigateur, claude):
    page = navigateur.ouvrir(ARTICLE)

    page.dblclick("#mot")

    expect(bulle(page)).to_contain_text("Connecte-toi")
    assert claude.requetes == []
