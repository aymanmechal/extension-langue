"""F03, enregistrer un mot : l'API et la base. Chaque test cite son critère (CA).

CA7 (persistance après « docker compose down » puis « up ») se vérifie à la main.
Fiche : docs/features/F03-enregistrer-un-mot.md
"""

from datetime import date

import psycopg
import pytest

PHRASE = "They run a small shop."


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    # « mots » est partagée entre les comptes : vider « utilisateurs » ne la vide pas.
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(inscrire):
    return inscrire("ana@exemple.fr")


@pytest.fixture
def bob(inscrire):
    return inscrire("bob@exemple.fr")


def enregistrer(client, entetes, mot="run", statut="a_apprendre", **champs):
    corps = {
        "langue": "en",
        "mot": mot,
        "statut": statut,
        "traduction": "tenir",
        "phrase": PHRASE,
        **champs,
    }
    return client.put("/mots", json=corps, headers=entetes)


def lister(client, entetes, langue="en"):
    r = client.get("/mots", params={"langue": langue}, headers=entetes)
    assert r.status_code == 200, r.text
    return r.json()


def nombre(db, table):
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def avancement(db):
    """Statut, étape et prochaine révision du seul mot enregistré."""
    lignes = db.execute("SELECT statut, etape, prochaine_revision FROM mots_utilisateur").fetchall()
    assert len(lignes) == 1
    return lignes[0]


def avancer(db, etape, jours):
    db.execute(
        "UPDATE mots_utilisateur SET etape = %s, prochaine_revision = current_date + %s::int",
        (etape, jours),
    )


# --- Enregistrer ---


def test_ca1_un_mot_appris_est_liste_avec_sa_traduction_et_sa_phrase(client, ana):
    r = enregistrer(client, ana)

    assert r.status_code == 200
    assert r.json()["lemme"] == "run"
    assert r.json()["statut"] == "a_apprendre"
    [mot] = lister(client, ana)
    assert mot["id"] == r.json()["id"]
    assert mot["lemme"] == "run"
    assert mot["statut"] == "a_apprendre"
    assert mot["traduction"] == "tenir"
    assert mot["phrase"] == PHRASE


def test_un_mot_appris_est_a_reviser_le_jour_meme(client, ana, db):
    enregistrer(client, ana)

    aujourd_hui: date = db.execute("SELECT current_date").fetchone()[0]
    assert avancement(db) == ("a_apprendre", 0, aujourd_hui)


def test_ca2_deux_formes_du_meme_mot_font_une_seule_ligne(client, ana, db):
    premier = enregistrer(client, ana, "run")
    second = enregistrer(client, ana, "Running", phrase="Running a shop is hard.")

    assert second.status_code == 200
    assert second.json()["id"] == premier.json()["id"]
    assert len(lister(client, ana)) == 1
    assert nombre(db, "mots") == nombre(db, "mots_utilisateur") == 1


def test_ca3_apprendre_encore_garde_l_avancement(client, ana, db):
    enregistrer(client, ana)
    avancer(db, etape=3, jours=7)
    avant = avancement(db)

    assert enregistrer(client, ana).status_code == 200

    assert avancement(db) == avant


def test_ca4_un_mot_connu_n_a_plus_de_date_de_revision(client, ana, db):
    enregistrer(client, ana)

    r = enregistrer(client, ana, statut="connu")

    assert r.status_code == 200
    assert r.json()["statut"] == "connu"
    assert lister(client, ana)[0]["statut"] == "connu"
    statut, _, prochaine_revision = avancement(db)
    assert (statut, prochaine_revision) == ("connu", None)


def test_un_mot_jamais_enregistre_peut_etre_marque_connu(client, ana, db):
    assert enregistrer(client, ana, statut="connu").status_code == 200

    statut, _, prochaine_revision = avancement(db)
    assert (statut, prochaine_revision) == ("connu", None)


def test_un_mot_connu_remis_a_apprendre_repart_a_l_etape_0(client, ana, db):
    enregistrer(client, ana)
    avancer(db, etape=3, jours=7)
    enregistrer(client, ana, statut="connu")

    assert enregistrer(client, ana).status_code == 200

    aujourd_hui = db.execute("SELECT current_date").fetchone()[0]
    assert avancement(db) == ("a_apprendre", 0, aujourd_hui)


def test_la_liste_ne_contient_que_la_langue_demandee(client, ana):
    enregistrer(client, ana)
    enregistrer(client, ana, "casas", langue="es", traduction="maison", phrase="Mis casas.")

    assert [m["lemme"] for m in lister(client, ana, "en")] == ["run"]
    assert [m["lemme"] for m in lister(client, ana, "es")] == ["casa"]


def test_supprimer_un_mot(client, ana):
    mot_id = enregistrer(client, ana).json()["id"]

    assert client.delete(f"/mots/{mot_id}", headers=ana).status_code == 204

    assert lister(client, ana) == []
    assert client.delete(f"/mots/{mot_id}", headers=ana).status_code == 404


def test_sans_lien_avec_l_utilisateur_le_mot_n_est_pas_conserve(client, ana, db):
    # L'erreur vient de PostgreSQL, après l'écriture dans « mots ».
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql
        AS $$ BEGIN RAISE EXCEPTION 'panne provoquee'; END $$
    """)
    db.execute(
        "CREATE TRIGGER panne BEFORE INSERT ON mots_utilisateur"
        " FOR EACH ROW EXECUTE FUNCTION panne()"
    )
    try:
        r = enregistrer(client, ana)
    finally:
        db.execute("DROP FUNCTION panne CASCADE")

    assert r.status_code == 500
    assert nombre(db, "mots") == 0


# --- Isolation entre utilisateurs ---


def test_ca5_les_mots_d_un_autre_sont_invisibles_et_intouchables(client, ana, bob):
    mot_id = enregistrer(client, ana).json()["id"]

    assert lister(client, bob) == []
    assert client.delete(f"/mots/{mot_id}", headers=bob).status_code == 404
    assert len(lister(client, ana)) == 1


def test_ca5_changer_son_mot_ne_change_pas_celui_d_un_autre(client, ana, bob):
    enregistrer(client, ana)
    enregistrer(client, bob, statut="connu")

    assert lister(client, ana)[0]["statut"] == "a_apprendre"


def test_ca6_un_mot_commun_n_existe_qu_une_fois(client, ana, bob, db):
    enregistrer(client, ana)
    enregistrer(client, bob)

    assert nombre(db, "mots") == 1
    assert nombre(db, "mots_utilisateur") == 2


# --- Statut dans la traduction (F02) ---


def traduire(client, entetes, mot, phrase):
    r = client.post(
        "/traductions", json={"langue": "en", "mot": mot, "phrase": phrase}, headers=entetes
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_la_traduction_indique_le_statut_du_mot(client, claude, ana, bob):
    assert traduire(client, ana, "run", PHRASE)["statut"] is None

    enregistrer(client, ana)

    assert traduire(client, ana, "running", "He is running home.")["statut"] == "a_apprendre"
    assert traduire(client, bob, "run", PHRASE)["statut"] is None


# --- Demandes refusées ---


@pytest.mark.parametrize(
    "champs",
    [
        {"traduction": None},
        {"traduction": "  "},
        {"statut": "oublie"},
        {"langue": "de"},
        {"mot": ""},
        {"mot": "a" * 61},
        {"mot": "42"},
        {"mot": "two words"},
        {"phrase": "a" * 501},
    ],
)
def test_enregistrement_invalide(client, ana, db, champs):
    r = enregistrer(client, ana, **champs)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert nombre(db, "mots") == 0


@pytest.mark.parametrize("parametres", [{}, {"langue": "de"}])
def test_liste_sans_langue_geree(client, ana, parametres):
    assert client.get("/mots", params=parametres, headers=ana).status_code == 422


def test_les_routes_exigent_une_session(client, db):
    assert enregistrer(client, {}).status_code == 401
    assert client.get("/mots", params={"langue": "en"}).status_code == 401
    assert client.delete("/mots/1").status_code == 401
    assert nombre(db, "mots") == 0


# --- CA8 : PostgreSQL refuse, même sans passer par l'API ---


@pytest.mark.parametrize(
    "requete, contrainte",
    [
        (
            "INSERT INTO mots (langue, lemme) VALUES ('en', 'run')",
            "mots_langue_lemme_unique",
        ),
        (
            (
                "INSERT INTO mots_utilisateur"
                " (utilisateur_id, mot_id, statut, traduction, prochaine_revision)"
                " SELECT utilisateur_id, mot_id, 'a_apprendre', 'courir', current_date"
                " FROM mots_utilisateur"
            ),
            "mots_utilisateur_pk",
        ),
        (
            "UPDATE mots_utilisateur SET traduction = NULL",
            "mots_utilisateur_traduction_si_a_apprendre",
        ),
        (
            "UPDATE mots_utilisateur SET statut = 'connu'",
            "mots_utilisateur_revision_si_a_apprendre",
        ),
        (
            "UPDATE mots_utilisateur SET prochaine_revision = NULL",
            "mots_utilisateur_revision_si_a_apprendre",
        ),
    ],
)
def test_ca8_postgresql_refuse_et_nomme_la_contrainte(client, ana, db, requete, contrainte):
    enregistrer(client, ana)

    with pytest.raises(psycopg.errors.IntegrityError) as erreur:
        db.execute(requete)
    assert erreur.value.diag.constraint_name == contrainte
