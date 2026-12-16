"""F08, test de vocabulaire : l'API.

Fiche : docs/features/F08-test-de-vocabulaire.md
"""

import pytest

from app.linguistique import MOTS_CONNUS, rang

NIVEAUX = list(MOTS_CONNUS)


def tranche(mot, langue):
    """Niveau dont la tranche de fréquence contient le mot, ou None pour un mot inventé."""
    r = rang(mot, langue)
    return next((n for n in NIVEAUX if r < MOTS_CONNUS[n]), None)


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def mots_du_test(client, entetes, langue="en"):
    r = client.get(f"/tests-vocabulaire/{langue}", headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()["mots"]


def estimer(client, entetes, connus, langue="en"):
    return client.post(f"/tests-vocabulaire/{langue}", json={"connus": connus}, headers=entetes)


@pytest.mark.parametrize("langue", ["en", "es"])
def test_cinq_mots_par_tranche_et_trois_inventes(client, ana, langue):
    mots = mots_du_test(client, ana, langue)

    tranches = [tranche(m, langue) for m in mots]
    assert {n: tranches.count(n) for n in NIVEAUX} == dict.fromkeys(NIVEAUX, 5)
    assert tranches.count(None) == 3
    assert mots == sorted(mots)
    assert mots_du_test(client, ana, langue) == mots


def test_ca1_les_tranches_a1_a_b1_donnent_b1(client, ana):
    mots = mots_du_test(client, ana)
    connus = [m for m in mots if tranche(m, "en") in ("A1", "A2", "B1")]

    r = estimer(client, ana, connus)

    assert r.status_code == 200
    assert r.json() == {"niveau": "B1"}


@pytest.mark.parametrize(
    "tranches, attendu",
    [
        ((), "A1"),
        (("A1",), "A1"),
        (("A1", "A2", "B1", "B2", "C1"), "C1"),
        (("A1", "B1", "B2"), "A1"),  # Un trou en A2 arrête la progression.
    ],
)
def test_le_niveau_suit_les_tranches_acquises(client, ana, tranches, attendu):
    connus = [m for m in mots_du_test(client, ana) if tranche(m, "en") in tranches]

    assert estimer(client, ana, connus).json() == {"niveau": attendu}


def test_quatre_mots_sur_cinq_suffisent(client, ana):
    mots = mots_du_test(client, ana)
    a1 = [m for m in mots if tranche(m, "en") == "A1"]
    a2 = [m for m in mots if tranche(m, "en") == "A2"]

    assert estimer(client, ana, a1 + a2[:4]).json() == {"niveau": "A2"}
    assert estimer(client, ana, a1 + a2[:3]).json() == {"niveau": "A1"}


def test_chaque_mot_invente_coche_retire_un_niveau(client, ana):
    mots = mots_du_test(client, ana)
    vrais = [m for m in mots if tranche(m, "en") in ("A1", "A2", "B1")]
    inventes = [m for m in mots if tranche(m, "en") is None]

    assert estimer(client, ana, vrais + inventes[:1]).json() == {"niveau": "A2"}
    assert estimer(client, ana, vrais + inventes).json() == {"niveau": "A1"}


def test_ca2_estimer_n_enregistre_rien(client, ana, db):
    assert client.put("/niveaux/en", json={"niveau": "A2"}, headers=ana).status_code == 200

    estimer(client, ana, mots_du_test(client, ana))

    assert client.get("/niveaux", headers=ana).json()["en"] == "A2"


def test_mot_hors_du_test_ignore(client, ana):
    assert estimer(client, ana, ["the", "walnut"]).json() == {"niveau": "A1"}


def test_langue_inconnue(client, ana):
    assert client.get("/tests-vocabulaire/de", headers=ana).status_code == 422
    assert estimer(client, ana, [], "de").status_code == 422


def test_sans_session(client):
    assert client.get("/tests-vocabulaire/en").status_code == 401
    assert estimer(client, {}, []).status_code == 401
