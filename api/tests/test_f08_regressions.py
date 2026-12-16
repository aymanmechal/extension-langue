"""F08 : défauts trouvés au contrôle indépendant du 2026-12-16."""

import pytest
from wordfreq import top_n_list

from app import ia
from app.linguistique import MOTS_CONNUS, MOTS_INVENTES, rang


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


@pytest.mark.parametrize("langue", ["en", "es"])
def test_les_mots_du_test_sont_des_mots_reels(client, ana, langue):
    # simplemma fabrique parfois une forme de base qui n'existe pas : « jamar », « vivar ».
    reels = set(top_n_list(langue, 30_000))
    mots = client.get(f"/tests-vocabulaire/{langue}", headers=ana).json()["mots"]

    vrais = [m for m in mots if m not in MOTS_INVENTES[langue]]
    assert len(vrais) == 25
    assert set(vrais) <= reels
    assert not {"jamar", "vivar"} & set(mots)


def test_ca1_en_espagnol_les_tranches_a1_a_b1_donnent_b1(client, ana):
    mots = client.get("/tests-vocabulaire/es", headers=ana).json()["mots"]
    connus = [m for m in mots if rang(m, "es") < MOTS_CONNUS["B1"]]

    r = client.post("/tests-vocabulaire/es", json={"connus": connus}, headers=ana)

    assert r.json() == {"niveau": "B1"}


def test_sans_cle_la_reecriture_ne_parle_pas_de_traduction(client, claude, ana, monkeypatch):
    client.put("/niveaux/en", json={"niveau": "A1"}, headers=ana)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    ia._client.cache_clear()
    try:
        corps = {"langue": "en", "titre": "Lecture", "texte": "We have a walnut."}
        r = client.post("/reecritures", json=corps, headers=ana)
    finally:
        ia._client.cache_clear()

    assert r.status_code == 503
    assert "clé Claude manquante dans .env" in r.json()["detail"]
    assert "Traduction" not in r.json()["detail"]
    assert claude.requetes == []
