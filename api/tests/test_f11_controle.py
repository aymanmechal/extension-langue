"""F11, contrôle après essai réel du propriétaire (17/12) : si la vue d'ensemble échoue, la liste de mots s'affiche quand même.

Fiche : docs/features/F11-tableau-de-bord.md
"""

from playwright.sync_api import expect

from app.depots import tableau as depot_tableau


def test_les_mots_s_affichent_meme_si_les_chiffres_echouent(
    navigateur, inscrire, client, db, monkeypatch
):
    db.execute("TRUNCATE mots CASCADE")
    ana = inscrire("ana@exemple.fr")
    corps = {
        "langue": "en",
        "mot": "walnut",
        "statut": "a_apprendre",
        "traduction": "noix",
        "phrase": None,
    }
    assert client.put("/mots", json=corps, headers=ana).status_code == 200

    def en_panne(*_):
        raise RuntimeError("panne simulée")

    monkeypatch.setattr(depot_tableau, "meilleurs_scores", en_panne)
    navigateur.connecter(ana)
    base = navigateur.extension.url.removesuffix("fond/service-worker.js")
    page = navigateur.contexte.new_page()
    page.goto(base + "tableau/tableau.html")

    expect(page.locator("#liste li")).to_have_count(1)
    expect(page.locator("#liste")).to_contain_text("noix")
    expect(page.locator("#message")).not_to_be_empty()
