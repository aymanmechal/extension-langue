"""F02, traduire un mot dans sa phrase : l'API. Claude est simulé (voir api/conftest.py).

Fiche : docs/features/F02-traduire-un-mot.md
"""

import pytest

PHRASE = "She left the bank."


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


def traduire(client, entetes, mot="bank", phrase=PHRASE, langue="en"):
    corps = {"langue": langue, "mot": mot, "phrase": phrase}
    return client.post("/traductions", json=corps, headers=entetes)


def test_ca1_claude_recoit_le_mot_et_sa_phrase(client, claude, ana):
    claude.repond({"traduction": "banque", "nature": "nom"})

    r = traduire(client, ana)

    assert r.status_code == 200
    assert r.json() == {
        "mot": "bank",
        "lemme": "bank",
        "traduction": "banque",
        "nature": "nom",
        "statut": None,
    }
    assert len(claude.requetes) == 1
    assert claude.requetes[0]["model"] == "claude-opus-5-5"
    messages = str(claude.requetes[0]["messages"])
    assert PHRASE in messages
    assert "bank" in messages.replace(PHRASE, "")


@pytest.mark.parametrize(
    "langue, mot, phrase, lemme",
    [
        ("en", "running", "He is running home.", "run"),
        ("en", "Running", "Running is fun.", "run"),
        ("es", "casas", "Las casas son blancas.", "casa"),
    ],
)
def test_ca2_la_forme_de_base_vient_de_l_api(client, claude, ana, langue, mot, phrase, lemme):
    r = traduire(client, ana, mot, phrase, langue)

    assert r.status_code == 200
    assert r.json()["lemme"] == lemme


@pytest.mark.parametrize(
    "mot, phrase, langue",
    [
        ("river", PHRASE, "en"),  # absent de la phrase
        ("ban", PHRASE, "en"),  # seulement un morceau de mot
        ("", PHRASE, "en"),
        ("  ", PHRASE, "en"),
        ("42", "She is 42 today.", "en"),  # pas un mot
        ("a" * 61, "a" * 61, "en"),
        ("bank", "bank " + "a" * 496, "en"),  # 501 caractères
        ("Bank", "Die Bank ist offen.", "de"),
    ],
)
def test_ca3_demande_invalide_sans_appel_a_claude(client, claude, ana, mot, phrase, langue):
    r = traduire(client, ana, mot, phrase, langue)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert claude.requetes == []


def test_une_phrase_de_500_caracteres_est_acceptee(client, claude, ana):
    assert traduire(client, ana, phrase="bank " + "a" * 495).status_code == 200


def test_ca4_sans_session_claude_n_est_pas_appele(client, claude):
    assert traduire(client, {}).status_code == 401
    assert claude.requetes == []


def test_ca5_rien_n_est_ecrit_en_base(client, claude, ana, db):
    # Décision du propriétaire (F10, 2026-12-17) : le cache des traductions et le compteur de
    # consommation de Claude écrivent à chaque appel. Rien d'autre ne doit changer.
    tables = [
        t
        for (t,) in db.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        )
        if t not in ("traductions_cache", "consommations_claude")
    ]

    def compter():
        return {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}

    avant = compter()
    assert traduire(client, ana).status_code == 200
    assert compter() == avant


@pytest.mark.parametrize("statut", [401, 429, 500, 529])
def test_claude_indisponible_donne_503(client, claude, ana, statut):
    claude.tombe_en_panne(statut)

    r = traduire(client, ana)

    assert r.status_code == 503
    assert "detail interne" not in r.text


@pytest.mark.parametrize(
    "contenu, arret",
    [
        ("", "refusal"),
        ('{"traduction": "ban', "max_tokens"),
        ("Voici la traduction : banque", "end_turn"),
        ({"nature": "nom"}, "end_turn"),
        ({"traduction": " ", "nature": "nom"}, "end_turn"),
    ],
)
def test_reponse_de_claude_inutilisable_donne_502(client, claude, ana, contenu, arret):
    claude.repond(contenu, arret)

    r = traduire(client, ana)

    assert r.status_code == 502
    assert isinstance(r.json()["detail"], str)
