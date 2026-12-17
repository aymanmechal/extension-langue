"""F10, CA11 : un mot déjà dans ma liste s'affiche avec ma traduction, sans rappeler Claude.

Fiche : docs/features/F10-claude-cle-budget-vitesse.md (décision du propriétaire, 17/12, 13 h 15)
"""

import pytest

from app import ia


@pytest.fixture
def ana(client, inscrire):
    return inscrire("ana@exemple.fr")


def garder(client, entetes, mot, traduction, statut="a_apprendre"):
    corps = {"langue": "en", "mot": mot, "statut": statut, "traduction": traduction}
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def traduire(client, entetes, mot, phrase):
    corps = {"langue": "en", "mot": mot, "phrase": phrase}
    return client.post("/traductions", json=corps, headers=entetes)


def test_ca11_un_mot_de_ma_liste_vient_de_ma_liste_sans_claude(client, claude, ana):
    garder(client, ana, "walnut", "noix")

    r = traduire(client, ana, "walnut", "I ate a walnut today.")

    assert r.status_code == 200, r.text
    assert r.json()["traduction"] == "noix"
    assert r.json()["statut"] == "a_apprendre"
    assert claude.requetes == []


def test_ca11_une_autre_forme_du_mot_aussi(client, claude, ana):
    garder(client, ana, "run", "courir")

    r = traduire(client, ana, "running", "He is running home.")

    assert r.status_code == 200, r.text
    assert r.json()["traduction"] == "courir"
    assert claude.requetes == []


def test_ca11_meme_sans_cle_claude(client, claude, ana, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ia._client.cache_clear()
    garder(client, ana, "walnut", "noix", statut="connu")

    r = traduire(client, ana, "walnut", "A walnut.")

    assert r.status_code == 200, r.text
    assert r.json()["traduction"] == "noix"
    assert r.json()["statut"] == "connu"


def test_ca11_le_mot_d_un_autre_ne_compte_pas(client, claude, ana, inscrire):
    bob = inscrire("bob@exemple.fr")
    garder(client, bob, "walnut", "noix de bob")

    r = traduire(client, ana, "walnut", "I ate a walnut.")

    assert r.status_code == 200, r.text
    assert r.json()["traduction"] != "noix de bob"
    assert len(claude.requetes) == 1


def test_ca11_ma_traduction_passe_avant_le_cache_partage(client, claude, ana, inscrire):
    bob = inscrire("bob@exemple.fr")
    phrase = "We sat on the bank."
    claude.repond({"traduction": "rive", "nature": "nom"})
    assert traduire(client, bob, "bank", phrase).status_code == 200
    garder(client, ana, "bank", "banque")

    r = traduire(client, ana, "bank", phrase)

    assert r.status_code == 200, r.text
    assert r.json()["traduction"] == "banque"
    assert len(claude.requetes) == 1
