"""F02 : défauts trouvés à l'essai, après la validation des premiers tests."""

import pytest
from playwright.sync_api import expect

from app import ia


@pytest.mark.parametrize("cle", ["", None])
def test_sans_cle_claude_l_api_repond_503(client, claude, inscrire, monkeypatch, cle):
    if cle is None:
        monkeypatch.delenv("ANTHROPIC_API_KEY")
    else:
        monkeypatch.setenv("ANTHROPIC_API_KEY", cle)
    ia._client.cache_clear()

    corps = {"langue": "en", "mot": "bank", "phrase": "She left the bank."}
    r = client.post("/traductions", json=corps, headers=inscrire("ana@exemple.fr"))

    ia._client.cache_clear()
    assert r.status_code == 503
    assert claude.requetes == []


@pytest.fixture
def connecte(navigateur, inscrire):
    navigateur.connecter(inscrire("ana@exemple.fr"))
    return navigateur


def test_un_retour_a_la_ligne_du_html_ne_coupe_pas_la_phrase(connecte, claude):
    page = connecte.ouvrir("<p>They\n  left the <b id='mot'>bank</b>,\n  then went\n  home.</p>")

    page.dblclick("#mot")

    expect(page.get_by_role("dialog", name="Traduction")).to_contain_text("banque")
    assert "They left the bank, then went home." in claude.texte_recu()


def test_les_styles_du_site_ne_touchent_pas_la_bulle(connecte, claude):
    style = "<style>div { border: 3px solid red; text-transform: uppercase; width: 9px }</style>"
    page = connecte.ouvrir(style + "<p>She left the <b id='mot'>bank</b>.</p>")

    page.dblclick("#mot")

    bulle = page.get_by_role("dialog", name="Traduction")
    expect(bulle).to_contain_text("banque")
    expect(bulle).to_have_css("text-transform", "none")
    hote = "el => getComputedStyle(el.getRootNode().host).borderTopWidth"
    assert bulle.evaluate(hote) == "0px"
