"""F10, ma clé Claude, mon budget, plus de vitesse : l'API. Claude est simulé (voir api/conftest.py).

Fiche : docs/features/F10-claude-cle-budget-vitesse.md
"""

import pytest

from app import ia

PHRASE = "She left the bank."
CLE = "sk-ant-api03-cle-perso-de-test-wxyz"
BUDGET_ATTEINT = "Budget Claude du mois atteint"


@pytest.fixture(autouse=True)
def _chiffrement(monkeypatch):
    monkeypatch.setenv("CLE_CHIFFREMENT", "secret-de-chiffrement-des-tests")
    monkeypatch.delenv("CLAUDE_MODELE_MOT", raising=False)
    ia._client.cache_clear()
    yield
    ia._client.cache_clear()


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes)
    return entetes


@pytest.fixture
def bob(client, inscrire):
    entetes = inscrire("bob@exemple.fr")
    client.put("/niveaux/en", json={"niveau": "A1"}, headers=entetes)
    return entetes


def traduire(client, entetes, mot="bank", phrase=PHRASE, langue="en"):
    corps = {"langue": langue, "mot": mot, "phrase": phrase}
    return client.post("/traductions", json=corps, headers=entetes)


def compte(client, entetes):
    r = client.get("/claude/compte", headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()


def budget(client, entetes, valeur):
    return client.put("/claude/budget", json={"budget_usd": valeur}, headers=entetes)


def depenser(db, email, cout, quand="now()"):
    db.execute(
        "INSERT INTO consommations_claude"
        " (utilisateur_id, modele, tokens_entree, tokens_sortie, cout_usd, cree_le)"
        f" SELECT id, 'claude-opus-5-5', 10, 10, %s, {quand} FROM utilisateurs WHERE email = %s",
        (cout, email),
    )


# --- Vitesse ---


def test_ca1_une_traduction_deja_obtenue_vient_du_cache(client, claude, ana, bob):
    premiere = traduire(client, ana)
    deuxieme = traduire(client, ana)
    autre_utilisateur = traduire(client, bob)

    assert premiere.status_code == deuxieme.status_code == autre_utilisateur.status_code == 200
    assert premiere.json() == deuxieme.json() == autre_utilisateur.json()
    assert len(claude.requetes) == 1


def test_ca1_le_cache_garde_le_statut_propre_a_l_utilisateur(client, claude, ana, bob):
    traduire(client, ana)
    corps = {"langue": "en", "mot": "bank", "statut": "a_apprendre", "traduction": "banque"}
    assert client.put("/mots", json=corps, headers=bob).status_code == 200

    assert traduire(client, bob).json()["statut"] == "a_apprendre"
    assert traduire(client, ana).json()["statut"] is None
    assert len(claude.requetes) == 1


def test_ca2_autre_phrase_ou_autre_langue_rappelle_claude(client, claude, ana):
    traduire(client, ana)
    traduire(client, ana, phrase="The bank is closed.")
    traduire(client, ana, mot="banco", phrase="El banco.", langue="es")

    assert len(claude.requetes) == 3


def test_ca3_modele_rapide_et_requete_courte_pour_un_mot(client, claude, ana, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODELE_MOT", "claude-haiku-5-5")

    assert traduire(client, ana).status_code == 200

    [requete] = claude.requetes
    assert requete["model"] == "claude-haiku-5-5"
    assert requete["max_tokens"] <= 1024


def test_ca3_sans_reglage_le_mot_reste_sur_opus(client, claude, ana):
    traduire(client, ana)

    assert claude.requetes[0]["model"] == "claude-opus-5-5"


# --- Consommation et budget ---


def test_ca4_chaque_appel_est_compte(client, claude, ana, db):
    claude.corps["usage"] = {"input_tokens": 1000, "output_tokens": 2000}

    assert traduire(client, ana).status_code == 200

    [ligne] = db.execute(
        "SELECT modele, tokens_entree, tokens_sortie, cout_usd FROM consommations_claude"
    ).fetchall()
    # Opus 5.5 : 4 $ et 20 $ par million de tokens.
    assert ligne[:3] == ("claude-opus-5-5", 1000, 2000)
    assert float(ligne[3]) == pytest.approx(0.044)
    assert compte(client, ana)["depense_usd"] == pytest.approx(0.044)


def test_ca4_le_cache_ne_coute_rien(client, claude, ana, db):
    traduire(client, ana)
    traduire(client, ana)

    assert db.execute("SELECT count(*) FROM consommations_claude").fetchone() == (1,)


def test_ca4_prix_de_haiku(client, claude, ana, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODELE_MOT", "claude-haiku-5-5")
    claude.corps["usage"] = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}

    traduire(client, ana)

    assert compte(client, ana)["depense_usd"] == pytest.approx(0.60)


def test_ca5_budget_atteint_refuse_les_appels(client, claude, ana, db):
    assert budget(client, ana, 1).status_code == 200
    depenser(db, "ana@exemple.fr", 1)

    reponses = [
        traduire(client, ana),
        client.post(
            "/pages",
            json={"langue": "en", "url": "http://a.test/", "titre": "A", "texte": "A walnut."},
            headers=ana,
        ),
        client.post(
            "/reecritures",
            json={"langue": "en", "titre": "A", "texte": "We have a walnut."},
            headers=ana,
        ),
    ]

    for r in reponses:
        assert r.status_code == 402
        assert BUDGET_ATTEINT in r.json()["detail"]
    assert claude.requetes == []
    assert compte(client, ana)["pourcentage_restant"] == 0


def test_ca5_le_cache_reste_servi_budget_atteint(client, claude, ana, db):
    traduire(client, ana)
    budget(client, ana, 0.01)
    depenser(db, "ana@exemple.fr", 5)

    assert traduire(client, ana).status_code == 200
    assert len(claude.requetes) == 1


def test_ca5_seul_le_mois_en_cours_compte(client, claude, ana, db):
    budget(client, ana, 1)
    depenser(db, "ana@exemple.fr", 5, "now() - interval '40 days'")

    assert traduire(client, ana).status_code == 200
    assert compte(client, ana)["depense_usd"] < 1


def test_ca5_le_budget_d_un_autre_ne_bloque_pas(client, claude, ana, bob, db):
    budget(client, bob, 1)
    depenser(db, "bob@exemple.fr", 5)

    assert traduire(client, ana).status_code == 200
    assert traduire(client, bob, phrase="The bank is closed.").status_code == 402


@pytest.mark.parametrize("valeur", [0, -1, 10_001, "beaucoup"])
def test_ca6_budget_invalide(client, ana, valeur):
    r = budget(client, ana, valeur)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert compte(client, ana)["budget_usd"] is None


def test_ca6_pourcentage_restant(client, ana, db):
    assert compte(client, ana) == {
        "cle_perso": False,
        "fin_cle": None,
        "budget_usd": None,
        "depense_usd": 0,
        "pourcentage_restant": None,
    }
    depenser(db, "ana@exemple.fr", 1)

    r = budget(client, ana, 4)

    assert r.status_code == 200
    assert r.json()["budget_usd"] == 4
    assert r.json()["depense_usd"] == pytest.approx(1)
    assert r.json()["pourcentage_restant"] == 75
    assert budget(client, ana, None).json()["pourcentage_restant"] is None


# --- Clé personnelle ---


def test_ca7_la_cle_est_chiffree_et_jamais_renvoyee(client, ana, db):
    r = client.put("/claude/cle", json={"cle": CLE}, headers=ana)

    assert r.status_code == 200
    assert CLE not in r.text
    assert r.json()["cle_perso"] is True
    assert r.json()["fin_cle"] == "wxyz"
    assert CLE not in client.get("/claude/compte", headers=ana).text
    dump = str(db.execute("SELECT * FROM comptes_claude").fetchall())
    assert CLE not in dump
    assert CLE.encode().hex() not in dump


def test_ca7_les_appels_utilisent_la_cle_de_l_utilisateur(client, claude, ana, bob):
    client.put("/claude/cle", json={"cle": CLE}, headers=ana)

    traduire(client, ana)
    traduire(client, bob, phrase="The bank is closed.")

    assert [e["x-api-key"] for e in claude.entetes] == [CLE, "cle-de-test"]


def test_ca7_supprimer_sa_cle_revient_a_celle_du_serveur(client, claude, ana):
    client.put("/claude/cle", json={"cle": CLE}, headers=ana)

    r = client.delete("/claude/cle", headers=ana)
    traduire(client, ana)

    assert r.status_code == 200
    assert (r.json()["cle_perso"], r.json()["fin_cle"]) == (False, None)
    assert claude.entetes[0]["x-api-key"] == "cle-de-test"


@pytest.mark.parametrize(
    "cle", ["", "abc", "sk-ant-court", "sk-ant-" + "a" * 300, "sk-ant-avec espace-123"]
)
def test_ca7_format_de_cle_refuse(client, ana, cle):
    r = client.put("/claude/cle", json={"cle": cle}, headers=ana)

    assert r.status_code == 422
    if cle:
        assert cle not in r.text


def test_ca7_sans_secret_de_chiffrement(client, ana, monkeypatch):
    monkeypatch.setenv("CLE_CHIFFREMENT", "")

    r = client.put("/claude/cle", json={"cle": CLE}, headers=ana)

    assert r.status_code == 503
    assert "CLE_CHIFFREMENT" in r.json()["detail"]


def test_ca8_isolation(client, ana, bob, db):
    client.put("/claude/cle", json={"cle": CLE}, headers=ana)
    budget(client, ana, 3)
    depenser(db, "ana@exemple.fr", 1)

    assert compte(client, bob) == {
        "cle_perso": False,
        "fin_cle": None,
        "budget_usd": None,
        "depense_usd": 0,
        "pourcentage_restant": None,
    }
    assert client.delete("/claude/cle", headers=bob).status_code == 200
    assert compte(client, ana)["cle_perso"] is True


@pytest.mark.parametrize(
    "methode, route",
    [
        ("GET", "/claude/compte"),
        ("PUT", "/claude/budget"),
        ("PUT", "/claude/cle"),
        ("DELETE", "/claude/cle"),
    ],
)
def test_sans_session_401(client, methode, route):
    assert client.request(methode, route, json={}).status_code == 401


# --- Contraintes ---


@pytest.mark.parametrize(
    "sql, contrainte",
    [
        (
            "INSERT INTO comptes_claude (utilisateur_id, budget_usd) VALUES (%s, 0)",
            "comptes_claude_budget_positif",
        ),
        (
            "INSERT INTO comptes_claude (utilisateur_id, fin_cle) VALUES (%s, 'abcd')",
            "comptes_claude_cle_complete",
        ),
        (
            (
                "INSERT INTO consommations_claude (utilisateur_id, modele, tokens_entree, tokens_sortie,"
                " cout_usd) VALUES (%s, 'm', -1, 0, 0)"
            ),
            "consommations_claude_tokens_positifs",
        ),
        (
            (
                "INSERT INTO consommations_claude (utilisateur_id, modele, tokens_entree, tokens_sortie,"
                " cout_usd) VALUES (%s, 'm', 0, 0, -1)"
            ),
            "consommations_claude_cout_positif",
        ),
    ],
)
def test_ca9_contraintes_nommees(client, ana, db, sql, contrainte):
    import psycopg

    [(uid,)] = db.execute("SELECT id FROM utilisateurs").fetchall()
    with pytest.raises(psycopg.errors.CheckViolation) as erreur:
        db.execute(sql, (uid,))
    assert erreur.value.diag.constraint_name == contrainte
