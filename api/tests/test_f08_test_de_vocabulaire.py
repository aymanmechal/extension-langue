"""F08, test de vocabulaire intégré : l'API.

Fiche : docs/features/F08-test-de-vocabulaire.md
"""

import pytest

from app.linguistique import MOTS_CONNUS, lemme, rang

NIVEAUX = list(MOTS_CONNUS)


def tranche(mot, langue="en"):
    """Tranche du mot selon la règle unique du mot connu, ou None pour un mot inventé."""
    r = rang(lemme(mot, langue), langue)
    return next((niveau for niveau, limite in MOTS_CONNUS.items() if r < limite), None)


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def liste(client, entetes, langue="en"):
    r = client.get(f"/tests-vocabulaire/{langue}", headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["mots"]


def estimer(client, entetes, coches, langue="en"):
    return client.post(f"/tests-vocabulaire/{langue}", json={"coches": coches}, headers=entetes)


def mots_des_tranches(mots, niveaux, langue="en"):
    return [m for m in mots if tranche(m, langue) in niveaux]


@pytest.mark.parametrize("langue", ["en", "es"])
def test_ca5_six_mots_par_tranche_et_six_mots_inventes(client, ana, langue):
    mots = liste(client, ana, langue)

    assert len(mots) == len(set(mots)) == 36
    tranches = [tranche(m, langue) for m in mots]
    for niveau in NIVEAUX:
        assert tranches.count(niveau) == 6, niveau
    assert tranches.count(None) == 6


def test_la_liste_ne_trahit_pas_les_tranches(client, ana):
    r = client.get("/tests-vocabulaire/en", headers=ana)

    assert set(r.json()) == {"mots"}
    assert r.json()["mots"] == sorted(r.json()["mots"])
    assert liste(client, ana) == r.json()["mots"]


@pytest.mark.parametrize("langue", ["en", "es"])
def test_ca1_les_mots_de_a1_a_b1_coches_donnent_b1(client, ana, langue):
    coches = mots_des_tranches(liste(client, ana, langue), ("A1", "A2", "B1"), langue)

    r = estimer(client, ana, coches, langue)

    assert r.status_code == 200, r.text
    assert r.json() == {"niveau": "B1", "inventes_coches": 0}


def test_ca3_tout_cocher_mots_inventes_compris_donne_a1(client, ana):
    r = estimer(client, ana, liste(client, ana))

    assert r.json() == {"niveau": "A1", "inventes_coches": 6}


def test_rien_coche_donne_a1(client, ana):
    assert estimer(client, ana, []).json() == {"niveau": "A1", "inventes_coches": 0}


def test_un_mot_invente_coche_est_signale(client, ana):
    mots = liste(client, ana)
    coches = mots_des_tranches(mots, ("A1", "A2", "B1")) + mots_des_tranches(mots, (None,))[:1]

    assert estimer(client, ana, coches).json() == {"niveau": "B1", "inventes_coches": 1}


def test_les_mots_inventes_corrigent_une_tranche_a_moitie_connue(client, ana):
    mots = liste(client, ana)
    base = mots_des_tranches(mots, ("A1", "A2")) + mots_des_tranches(mots, ("B1",))[:3]
    inventes = mots_des_tranches(mots, (None,))[:3]

    # B1 à moitié connue : réussie sans mot inventé, ratée avec la moitié des mots inventés.
    assert estimer(client, ana, base).json()["niveau"] == "B1"
    assert estimer(client, ana, base + inventes).json()["niveau"] == "A2"


def test_une_tranche_manquante_arrete_le_niveau(client, ana):
    coches = mots_des_tranches(liste(client, ana), ("A1", "B1", "B2", "C1"))

    assert estimer(client, ana, coches).json()["niveau"] == "A1"


def test_ca2_l_estimation_n_ecrit_rien(client, ana, db):
    assert client.put("/niveaux/en", json={"niveau": "C1"}, headers=ana).status_code == 200
    coches = mots_des_tranches(liste(client, ana), ("A1", "A2", "B1"))

    assert estimer(client, ana, coches).json()["niveau"] == "B1"
    assert estimer(client, ana, [], "es").status_code == 200

    assert client.get("/niveaux", headers=ana).json() == {"en": "C1", "es": None}
    assert db.execute("SELECT count(*) FROM niveaux").fetchone() == (1,)


def test_un_mot_hors_du_test_donne_422(client, ana):
    r = estimer(client, ana, ["maison"])

    assert r.status_code == 422
    assert set(r.json()) >= {"detail"}


def test_langue_non_geree(client, ana):
    assert client.get("/tests-vocabulaire/de", headers=ana).status_code == 422
    assert estimer(client, ana, [], "de").status_code == 422


def test_sans_session(client):
    assert client.get("/tests-vocabulaire/en").status_code == 401
    assert estimer(client, {}, []).status_code == 401
