"""F01, compte et niveau. Chaque test cite son critère (CA) dans la fiche.

Fiche : docs/features/F01-compte-et-niveau.md
"""

from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from tests.conftest import MOT_DE_PASSE


def inscription(client, email, mot_de_passe=MOT_DE_PASSE):
    return client.post("/inscription", json={"email": email, "mot_de_passe": mot_de_passe})


def connexion(client, email, mot_de_passe=MOT_DE_PASSE):
    return client.post("/connexion", json={"email": email, "mot_de_passe": mot_de_passe})


def nombre(db, table):
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


# --- Compte ---


def test_ca1_inscription_donne_un_jeton_utilisable(client):
    r = inscription(client, "ana@exemple.fr")

    assert r.status_code == 201
    entetes = {"Authorization": f"Bearer {r.json()['jeton']}"}
    niveaux = client.get("/niveaux", headers=entetes)
    assert niveaux.status_code == 200
    assert niveaux.json() == {"en": None, "es": None}


def test_la_session_dure_30_jours(client):
    expire_le = datetime.fromisoformat(inscription(client, "ana@exemple.fr").json()["expire_le"])

    ecart = expire_le - (datetime.now(UTC) + timedelta(days=30))
    assert abs(ecart) < timedelta(minutes=1)


def test_ca2_un_email_ne_sert_qu_une_fois_quelle_que_soit_la_casse(client, db):
    assert inscription(client, " Ana@Exemple.fr ").status_code == 201

    assert inscription(client, "ana@exemple.fr").status_code == 409
    assert db.execute("SELECT email FROM utilisateurs").fetchall() == [("ana@exemple.fr",)]


def test_ca2_postgresql_refuse_aussi_un_email_en_double(client, db):
    inscription(client, "ana@exemple.fr")

    with pytest.raises(psycopg.errors.UniqueViolation) as erreur:
        db.execute(
            "INSERT INTO utilisateurs (email, mot_de_passe_hash) VALUES ('ana@exemple.fr', 'x')"
        )
    assert erreur.value.diag.constraint_name == "utilisateurs_email_unique"


def test_ca3_ni_mot_de_passe_ni_jeton_en_clair_en_base(client, db):
    jeton = inscription(client, "ana@exemple.fr").json()["jeton"]

    hache = db.execute("SELECT mot_de_passe_hash FROM utilisateurs").fetchone()[0]
    assert hache.startswith("$argon2id$")

    contenu = str(db.execute("SELECT u::text, s::text FROM utilisateurs u, sessions s").fetchall())
    for secret in (MOT_DE_PASSE, jeton):
        assert secret not in contenu
        # Une colonne bytea s'affiche en hexadécimal.
        assert secret.encode().hex() not in contenu


def test_connexion_donne_un_jeton_utilisable(client):
    inscription(client, "ana@exemple.fr")

    r = connexion(client, "Ana@exemple.fr")

    assert r.status_code == 200
    entetes = {"Authorization": f"Bearer {r.json()['jeton']}"}
    assert client.get("/niveaux", headers=entetes).status_code == 200


def test_ca4_meme_reponse_pour_mauvais_mot_de_passe_et_email_inconnu(client):
    inscription(client, "ana@exemple.fr")

    mauvais = connexion(client, "ana@exemple.fr", "mauvais-mot-de-passe")
    inconnu = connexion(client, "inconnu@exemple.fr")

    assert mauvais.status_code == inconnu.status_code == 401
    assert mauvais.json() == inconnu.json()


def test_ca5_la_deconnexion_supprime_la_session(client, db, inscrire):
    entetes = inscrire("ana@exemple.fr")

    assert client.post("/deconnexion", headers=entetes).status_code == 204

    assert client.get("/niveaux", headers=entetes).status_code == 401
    assert nombre(db, "sessions") == 0


def test_ca5_une_session_expiree_est_refusee(client, db, inscrire):
    entetes = inscrire("ana@exemple.fr")
    db.execute("UPDATE sessions SET expire_le = now() - interval '1 second'")

    assert client.get("/niveaux", headers=entetes).status_code == 401


@pytest.mark.parametrize("entetes", [{}, {"Authorization": "Bearer faux-jeton"}])
@pytest.mark.parametrize(
    "methode, route, corps",
    [
        ("GET", "/niveaux", None),
        ("PUT", "/niveaux/en", {"niveau": "B1"}),
        ("POST", "/deconnexion", None),
    ],
)
def test_ca5_les_routes_privees_exigent_une_session(client, methode, route, corps, entetes):
    assert client.request(methode, route, json=corps, headers=entetes).status_code == 401


def test_ca9_sans_session_creee_aucun_compte_n_est_conserve(client, db):
    # L'erreur vient de PostgreSQL, après l'écriture du compte.
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql
        AS $$ BEGIN RAISE EXCEPTION 'panne provoquee'; END $$
    """)
    db.execute(
        "CREATE TRIGGER panne BEFORE INSERT ON sessions FOR EACH ROW EXECUTE FUNCTION panne()"
    )
    try:
        r = inscription(client, "ana@exemple.fr")
    finally:
        db.execute("DROP FUNCTION panne CASCADE")

    assert r.status_code == 500
    assert "panne provoquee" not in r.text
    assert nombre(db, "utilisateurs") == 0
    # La même inscription réussit une fois la panne terminée.
    assert inscription(client, "ana@exemple.fr").status_code == 201


# --- Entrées invalides ---


@pytest.mark.parametrize(
    "email, mot_de_passe",
    [
        ("pas-un-email", MOT_DE_PASSE),
        ("", MOT_DE_PASSE),
        ("ana@exemple.fr", "a" * 9),
        ("ana@exemple.fr", "a" * 129),
    ],
)
def test_inscription_invalide(client, db, email, mot_de_passe):
    r = inscription(client, email, mot_de_passe)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert nombre(db, "utilisateurs") == 0


@pytest.mark.parametrize("longueur", [10, 128])
def test_longueurs_limites_du_mot_de_passe_acceptees(client, longueur):
    assert inscription(client, "ana@exemple.fr", "a" * longueur).status_code == 201


def test_une_erreur_ne_renvoie_jamais_le_mot_de_passe(client):
    r = inscription(client, "ana@exemple.fr", "secret-9x")

    assert r.status_code == 422
    assert "secret-9x" not in r.text


# --- Niveau ---


def test_ca6_changer_de_niveau_remplace_l_ancien(client, db, inscrire):
    entetes = inscrire("ana@exemple.fr")

    for niveau in ("B1", "B2"):
        r = client.put("/niveaux/en", json={"niveau": niveau}, headers=entetes)
        assert r.status_code == 200
        assert r.json() == {"langue": "en", "niveau": niveau}

    assert client.get("/niveaux", headers=entetes).json() == {"en": "B2", "es": None}
    assert nombre(db, "niveaux") == 1


def test_ca7_le_niveau_d_un_autre_compte_ne_change_pas(client, inscrire):
    ana, bob = inscrire("ana@exemple.fr"), inscrire("bob@exemple.fr")
    client.put("/niveaux/en", json={"niveau": "B1"}, headers=ana)
    client.put("/niveaux/en", json={"niveau": "C1"}, headers=bob)

    assert client.get("/niveaux", headers=ana).json()["en"] == "B1"
    assert client.get("/niveaux", headers=bob).json()["en"] == "C1"


def test_ca8_postgresql_refuse_un_niveau_invalide(client, db, inscrire):
    inscrire("ana@exemple.fr")

    with pytest.raises(psycopg.errors.CheckViolation) as erreur:
        db.execute(
            "INSERT INTO niveaux (utilisateur_id, langue, niveau)"
            " SELECT id, 'en', 'Z9' FROM utilisateurs"
        )
    assert erreur.value.diag.constraint_name == "niveaux_niveau_valide"


@pytest.mark.parametrize("langue, niveau, code", [("de", "B1", 404), ("en", "Z9", 422)])
def test_langue_inconnue_ou_niveau_invalide(client, db, inscrire, langue, niveau, code):
    r = client.put(
        f"/niveaux/{langue}", json={"niveau": niveau}, headers=inscrire("ana@exemple.fr")
    )

    assert r.status_code == code
    assert nombre(db, "niveaux") == 0
