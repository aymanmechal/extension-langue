"""F12, agir sur une sélection : traduire un passage, l'API puis la page dans Chromium.

Fiche : docs/features/F12-agir-sur-une-selection.md
"""

import pytest
from playwright.sync_api import expect

from tests.test_f12_selection import ARTICLE, menu, selectionner

PASSAGE = "We have a walnut. The lantern is old."


@pytest.fixture
def ana(client, inscrire, db):
    db.execute("TRUNCATE mots CASCADE")
    return inscrire("ana@exemple.fr")


def traduire(client, entetes, texte=PASSAGE, langue="en"):
    return client.post(
        "/traductions/passage", json={"langue": langue, "texte": texte}, headers=entetes
    )


# --- API ---


def test_ca6_le_passage_est_traduit_par_claude(client, claude, ana):
    claude.repond({"traduction": "Nous avons une noix. La lanterne est vieille."})

    r = traduire(client, ana)

    assert r.status_code == 200
    assert r.json() == {"traduction": "Nous avons une noix. La lanterne est vieille."}
    assert PASSAGE in claude.texte_recu()


def test_ca6_sans_session_401(client, claude):
    assert traduire(client, {}).status_code == 401
    assert claude.requetes == []


@pytest.mark.parametrize("texte, code", [("a" * 500, 200), ("a" * 501, 422), ("", 422)])
def test_ca6_de_1_a_500_caracteres(client, claude, ana, texte, code):
    claude.repond({"traduction": "un"})

    assert traduire(client, ana, texte).status_code == code
    if code == 422:
        assert claude.requetes == []


def test_ca6_langue_non_geree_422(client, claude, ana):
    assert traduire(client, ana, langue="de").status_code == 422


def test_ca6_reponse_coupee_502(client, claude, ana):
    claude.repond({"traduction": "Nous avons"}, arret="max_tokens")

    assert traduire(client, ana).status_code == 502


def test_ca6_rien_d_un_autre_utilisateur_ne_part(client, claude, ana, inscrire):
    bob = inscrire("bob@exemple.fr")
    corps = {
        "langue": "en",
        "mot": "lantern",
        "statut": "a_apprendre",
        "traduction": "secret-de-bob",
    }
    assert client.put("/mots", json=corps, headers=bob).status_code == 200
    claude.reinitialiser()
    claude.repond({"traduction": "Nous avons une noix."})

    assert traduire(client, ana).status_code == 200
    assert "secret-de-bob" not in claude.texte_recu()
    assert "bob@exemple.fr" not in claude.texte_recu()


# --- Page ---


def test_ca5_la_traduction_s_affiche_sous_la_selection_en_texte(navigateur, ana, claude):
    navigateur.connecter(ana)
    page = navigateur.ouvrir(ARTICLE)
    selectionner(page, "#deux", "have", "walnut")
    claude.repond({"traduction": "Nous avons une <b>noix</b>."})

    menu(page).get_by_role("button", name="Traduire").click()

    expect(menu(page)).to_contain_text("Nous avons une <b>noix</b>.")
    assert menu(page).locator("b").count() == 0
    assert "have a walnut" in claude.texte_recu()
    assert "cat" not in claude.texte_recu()
