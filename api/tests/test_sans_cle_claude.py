"""Sans clé Claude : un message clair, et le reste de l'extension fonctionne.

Demande du propriétaire du 2026-12-16. Fiches : F02, F03 et F05.
"""

import pytest
from playwright.sync_api import expect

from app import ia

MESSAGE = "clé Claude manquante dans .env"
ARTICLE = "<p>She left the <b id='mot'>banks</b>.</p>"


@pytest.fixture(autouse=True)
def _sans_cle(claude, monkeypatch, db):
    db.execute("TRUNCATE mots CASCADE")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    ia._client.cache_clear()
    yield
    ia._client.cache_clear()
    assert claude.requetes == []


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes)
    return entetes


@pytest.fixture
def bulle(navigateur, ana):
    navigateur.connecter(ana)
    page = navigateur.ouvrir(ARTICLE)
    page.dblclick("#mot")
    bulle = page.get_by_role("dialog", name="Traduction")
    expect(bulle).to_contain_text(MESSAGE)
    return bulle


def bouton(bulle, nom):
    return bulle.get_by_role("button", name=nom, exact=True)


def mots(client, entetes):
    return client.get("/mots", params={"langue": "en"}, headers=entetes).json()


def test_l_api_explique_que_la_cle_manque(client, ana):
    traduction = client.post(
        "/traductions",
        json={"langue": "en", "mot": "bank", "phrase": "The bank."},
        headers=ana,
    )
    page = client.post(
        "/pages",
        json={
            "langue": "en",
            "url": "http://article.test/",
            "titre": "Article",
            "texte": "We have a walnut.",
        },
        headers=ana,
    )

    for r in (traduction, page):
        assert r.status_code == 503
        assert MESSAGE in r.json()["detail"]


def test_une_panne_de_claude_garde_son_propre_message(client, claude, ana, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "cle-de-test")
    ia._client.cache_clear()
    claude.tombe_en_panne(401)

    r = client.post(
        "/traductions",
        json={"langue": "en", "mot": "bank", "phrase": "The bank."},
        headers=ana,
    )

    assert r.status_code == 503
    assert MESSAGE not in r.json()["detail"]
    claude.requetes.clear()


@pytest.mark.parametrize("valider", ["bouton", "Entrée"])
def test_apprendre_avec_sa_propre_traduction(bulle, client, ana, valider):
    champ = bulle.get_by_role("textbox", name="Ta traduction")
    champ.click()
    champ.press_sequentially("banque")

    if valider == "bouton":
        bouton(bulle, "Apprendre").click()
    else:
        champ.press("Enter")

    expect(bulle).to_contain_text("À apprendre")
    expect(bulle).to_contain_text("banque")
    [mot] = mots(client, ana)
    assert (mot["lemme"], mot["statut"]) == ("bank", "a_apprendre")
    assert (mot["traduction"], mot["phrase"]) == ("banque", "She left the banks.")
    bulle.page.wait_for_function(
        "() => [...(CSS.highlights.get('mots-a-apprendre') ?? [])].map(String).join() === 'banks'"
    )


def test_apprendre_sans_rien_saisir_n_enregistre_rien(bulle, client, ana):
    bouton(bulle, "Apprendre").click()

    expect(bulle.get_by_role("textbox", name="Ta traduction")).to_be_focused()
    expect(bulle).not_to_contain_text("À apprendre")
    assert mots(client, ana) == []


def test_je_connais_ne_demande_pas_de_traduction(bulle, client, ana):
    bouton(bulle, "Je connais").click()

    expect(bulle).to_contain_text("Connu")
    assert [(m["lemme"], m["statut"]) for m in mots(client, ana)] == [("bank", "connu")]


def test_un_mot_deja_enregistre_montre_sa_traduction(client, ana, navigateur):
    corps = {"langue": "en", "mot": "bank", "statut": "a_apprendre", "traduction": "banque"}
    client.put("/mots", json=corps, headers=ana)
    navigateur.connecter(ana)
    page = navigateur.ouvrir(ARTICLE)

    page.dblclick("#mot")

    bulle = page.get_by_role("dialog", name="Traduction")
    expect(bulle).to_contain_text("banque")
    expect(bulle).to_contain_text("À apprendre")
    expect(bulle).to_contain_text(MESSAGE)
    expect(bulle.get_by_role("textbox")).to_have_count(0)


def test_le_popup_explique_que_la_cle_manque(navigateur, ana):
    navigateur.connecter(ana)
    article = navigateur.ouvrir("<article>We have a walnut.</article>")
    popup = navigateur.contexte.new_page()
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    popup.goto(f"{base}popup/popup.html")
    article.bring_to_front()

    popup.get_by_role("button", name="Apprendre cette page").click()

    expect(popup.get_by_role("alert")).to_contain_text(MESSAGE)
