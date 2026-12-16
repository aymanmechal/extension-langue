"""F05, apprendre cette page : l'API et la base. Claude est simulé.

Contrat fixé ici : Claude reçoit les mots (forme de base) avec leur phrase, et répond
{"traductions": [{"mot": ..., "traduction": ..., "nom_propre": ...}]}.
Fiche : docs/features/F05-apprendre-cette-page.md
"""

import threading
import time

import psycopg
import pytest

# Au niveau A1, seuls ces cinq mots sont inconnus.
INCONNUS = ["walnut", "lantern", "kettle", "anvil", "thimble"]
ARTICLE = (
    "We have a large old house. We have a walnut. The lantern is old.\n"
    "She is in the kettle. My anvil is large. The thimble and the walnuts."
)
URL = "http://article.test/lecture"

FREQUENTS = [
    "kitchen",
    "garden",
    "bridge",
    "mountain",
    "island",
    "forest",
    "village",
    "window",
    "bottle",
    "hospital",
    "doctor",
    "teacher",
    "farmer",
    "soldier",
    "engine",
    "ticket",
    "dinner",
    "butter",
    "cheese",
    "chicken",
    "pocket",
    "shoulder",
    "finger",
    "mirror",
    "blanket",
    "candle",
    "hammer",
    "ladder",
    "basket",
    "pillow",
]
RARES = [
    "walnut",
    "thimble",
    "lantern",
    "kettle",
    "anvil",
    "parsnip",
    "beetroot",
    "trowel",
    "gherkin",
    "wheelbarrow",
]


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def ana(client, inscrire):
    entetes = inscrire("ana@exemple.fr")
    choisir_niveau(client, entetes, "A1")
    return entetes


def choisir_niveau(client, entetes, niveau):
    r = client.put("/niveaux/en", json={"niveau": niveau}, headers=entetes)
    assert r.status_code == 200


def traductions(mots, noms_propres=()):
    return {
        "traductions": [
            {"mot": m, "traduction": f"fr-{m}", "nom_propre": m in noms_propres} for m in mots
        ]
    }


def apprendre(client, entetes, texte=ARTICLE, **champs):
    corps = {"langue": "en", "url": URL, "titre": "Lecture", "texte": texte, **champs}
    return client.post("/pages", json=corps, headers=entetes)


def enregistrer(client, entetes, mot, statut):
    corps = {"langue": "en", "mot": mot, "statut": statut, "traduction": "déjà là"}
    assert client.put("/mots", json=corps, headers=entetes).status_code == 200


def contenu(db):
    """Nombre de lignes des trois tables écrites."""
    return tuple(
        db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        for table in ("pages", "mots", "mots_utilisateur")
    )


def ajoutes(reponse):
    return {a["mot"]: a["traduction"] for a in reponse.json()["ajoutes"]}


# --- Parcours normal ---


def test_ca1_la_page_et_ses_mots_inconnus_sont_enregistres(client, claude, ana, db):
    claude.repond(traductions(INCONNUS))

    r = apprendre(client, ana)

    assert r.status_code == 200, r.text
    assert ajoutes(r) == {m: f"fr-{m}" for m in INCONNUS}
    assert r.json()["restants"] == 0
    assert contenu(db) == (1, 5, 5)
    page = db.execute("SELECT id, url, titre, langue FROM pages").fetchone()
    assert page == (r.json()["page_id"], URL, "Lecture", "en")
    lignes = db.execute(
        "SELECT m.lemme, u.phrase, u.traduction, u.statut, u.etape, u.page_id,"
        " u.prochaine_revision = current_date"
        " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
    ).fetchall()
    walnut = next(ligne for ligne in lignes if ligne[0] == "walnut")
    assert walnut[1] == "We have a walnut."
    for lemme, phrase, *reste in lignes:
        assert lemme in phrase
        assert reste == [f"fr-{lemme}", "a_apprendre", 0, page[0], True]


def test_un_seul_appel_a_claude_avec_les_mots_et_leur_phrase_seulement(client, claude, ana):
    claude.repond(traductions(INCONNUS))

    apprendre(client, ana)

    assert len(claude.requetes) == 1
    assert "We have a walnut." in claude.texte_recu()
    # Phrase sans mot inconnu, adresse et titre restent sur la machine.
    assert "large old house" not in claude.texte_recu()
    assert "article.test" not in claude.texte_recu()
    assert "Lecture" not in claude.texte_recu()


def test_ca2_les_30_plus_frequents_d_abord_puis_les_autres(client, claude, ana, db):
    # Les rares viennent en premier dans le texte : seul le tri par fréquence les met après.
    texte = " ".join(f"We have a {mot}." for mot in RARES + FREQUENTS)
    claude.repond(traductions(RARES + FREQUENTS))

    premier = apprendre(client, ana, texte)
    assert set(ajoutes(premier)) == set(FREQUENTS)
    assert premier.json()["restants"] == 10

    second = apprendre(client, ana, texte)
    assert set(ajoutes(second)) == set(RARES)
    assert second.json()["restants"] == 0
    assert second.json()["page_id"] == premier.json()["page_id"]
    assert contenu(db) == (1, 40, 40)


def test_ca3_deux_formes_d_un_mot_comptent_une_fois(client, claude, ana, db):
    claude.repond(traductions(["walnut"]))

    r = apprendre(client, ana, "We have a walnut. The Walnuts and the walnut.")

    assert list(ajoutes(r)) == ["walnut"]
    assert contenu(db) == (1, 1, 1)


def test_ca4_les_mots_deja_enregistres_ne_changent_pas(client, claude, ana, db):
    enregistrer(client, ana, "walnut", "connu")
    enregistrer(client, ana, "lantern", "a_apprendre")
    db.execute("UPDATE mots_utilisateur SET etape = 3 WHERE statut = 'a_apprendre'")
    claude.repond(traductions(INCONNUS))

    r = apprendre(client, ana)

    assert set(ajoutes(r)) == {"kettle", "anvil", "thimble"}
    avant = db.execute(
        "SELECT m.lemme, u.statut, u.etape, u.traduction, u.page_id"
        " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
        " WHERE m.lemme IN ('walnut', 'lantern') ORDER BY m.lemme"
    ).fetchall()
    assert avant == [
        ("lantern", "a_apprendre", 3, "déjà là", None),
        ("walnut", "connu", 0, "déjà là", None),
    ]


@pytest.mark.parametrize("niveau, attendus", [("A1", {"river", "walnut"}), ("B1", {"walnut"})])
def test_ca4_les_mots_connus_dependent_du_niveau(client, claude, ana, niveau, attendus):
    # « river » est environ le 800e mot le plus fréquent : connu dès A2.
    choisir_niveau(client, ana, niveau)
    claude.repond(traductions(["river", "walnut"]))

    r = apprendre(client, ana, "We have a river. We have a walnut.")

    assert set(ajoutes(r)) == attendus


def test_les_noms_propres_signales_par_claude_sont_ecartes(client, claude, ana, db):
    claude.repond(traductions(INCONNUS, noms_propres=["anvil"]))

    r = apprendre(client, ana)

    assert set(ajoutes(r)) == set(INCONNUS) - {"anvil"}
    assert contenu(db) == (1, 4, 4)


def test_reapprendre_une_page_ne_la_duplique_pas(client, claude, ana, db):
    claude.repond(traductions(INCONNUS))
    premier = apprendre(client, ana, "We have a walnut.", url=f"{URL}#debut")

    second = apprendre(client, ana, "We have a lantern.", url=f"{URL}#fin")

    assert second.json()["page_id"] == premier.json()["page_id"]
    assert db.execute("SELECT url FROM pages").fetchall() == [(URL,)]


def test_deux_utilisateurs_apprennent_la_meme_page(client, claude, ana, inscrire, db):
    bob = inscrire("bob@exemple.fr")
    choisir_niveau(client, bob, "A1")
    claude.repond(traductions(INCONNUS))

    assert len(ajoutes(apprendre(client, ana))) == 5
    assert len(ajoutes(apprendre(client, bob))) == 5
    assert contenu(db) == (2, 5, 10)


def test_ca9_sans_mot_inconnu_rien_n_est_ecrit(client, claude, ana, db):
    r = apprendre(client, ana, "We have a large old house.")

    assert r.status_code == 200
    assert r.json() == {"page_id": None, "ajoutes": [], "restants": 0}
    assert claude.requetes == []
    assert contenu(db) == (0, 0, 0)


# --- Transaction ---


def test_ca5_une_erreur_au_12e_mot_annule_tout(client, claude, ana, db):
    texte = " ".join(f"We have a {mot}." for mot in FREQUENTS)
    claude.repond(traductions(FREQUENTS))
    db.execute("""
        CREATE FUNCTION panne() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF (SELECT count(*) FROM mots_utilisateur) >= 11 THEN
                RAISE EXCEPTION 'panne provoquee au 12e mot';
            END IF;
            RETURN NEW;
        END $$
    """)
    db.execute(
        "CREATE TRIGGER panne BEFORE INSERT ON mots_utilisateur"
        " FOR EACH ROW EXECUTE FUNCTION panne()"
    )
    try:
        r = apprendre(client, ana, texte)
    finally:
        db.execute("DROP FUNCTION panne CASCADE")

    assert r.status_code == 500
    assert "panne provoquee" not in r.text
    assert contenu(db) == (0, 0, 0)
    # La même demande réussit une fois la panne terminée.
    assert len(ajoutes(apprendre(client, ana, texte))) == 30


def pendant_l_appel_a_claude(client, claude, ana, action):
    """Exécute `action` pendant que Claude réfléchit, puis renvoie la réponse de l'API."""
    claude.lenteurs = {"walnut": 1.5}
    reponses = []
    fil = threading.Thread(target=lambda: reponses.append(apprendre(client, ana)))
    fil.start()
    limite = time.time() + 5
    while not claude.requetes:
        assert time.time() < limite, "Claude n'a pas été appelé"
        time.sleep(0.02)
    action()
    assert not reponses, "La réponse est arrivée avant la fin de l'essai"
    fil.join()
    return reponses[0]


def test_ca7_aucune_transaction_pendant_l_appel_a_claude(client, claude, ana, db):
    claude.repond(traductions(INCONNUS))
    ouvertes = []

    def compter():
        ouvertes.append(
            db.execute(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND pid <> pg_backend_pid() AND xact_start IS NOT NULL"
            ).fetchone()[0]
        )

    r = pendant_l_appel_a_claude(client, claude, ana, compter)

    assert r.status_code == 200
    assert ouvertes == [0]


def test_un_mot_enregistre_pendant_l_appel_garde_son_statut(client, claude, ana, db):
    claude.repond(traductions(INCONNUS))

    r = pendant_l_appel_a_claude(
        client, claude, ana, lambda: enregistrer(client, ana, "walnut", "connu")
    )

    assert set(ajoutes(r)) == set(INCONNUS) - {"walnut"}
    mots = client.get("/mots", params={"langue": "en"}, headers=ana).json()
    assert {m["lemme"]: m["statut"] for m in mots}["walnut"] == "connu"


# --- Refus et erreurs : rien n'est écrit ---


def test_ca6_une_traduction_manquante_donne_502(client, claude, ana, db):
    claude.repond(traductions(INCONNUS[:-1]))

    assert apprendre(client, ana).status_code == 502
    assert contenu(db) == (0, 0, 0)


def test_claude_injoignable_donne_503(client, claude, ana, db):
    claude.tombe_en_panne(401)

    assert apprendre(client, ana).status_code == 503
    assert contenu(db) == (0, 0, 0)


def test_sans_niveau_choisi(client, claude, inscrire, db):
    r = apprendre(client, inscrire("bob@exemple.fr"))

    assert r.status_code == 409
    assert claude.requetes == []
    assert contenu(db) == (0, 0, 0)


@pytest.mark.parametrize(
    "champs", [{"langue": "de"}, {"url": "pas une adresse"}, {"texte": "a" * 100_001}]
)
def test_demande_invalide(client, claude, ana, champs):
    r = apprendre(client, ana, **champs)

    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
    assert claude.requetes == []


def test_sans_session(client, claude):
    assert apprendre(client, {}).status_code == 401
    assert claude.requetes == []


def test_ca8_postgresql_refuse_de_lier_mon_mot_a_la_page_d_un_autre(client, ana, inscrire, db):
    enregistrer(client, ana, "walnut", "a_apprendre")
    inscrire("bob@exemple.fr")
    db.execute(
        "INSERT INTO pages (utilisateur_id, url, titre, langue)"
        " SELECT id, 'http://article.test/bob', 'Page de Bob', 'en'"
        " FROM utilisateurs WHERE email = 'bob@exemple.fr'"
    )

    with pytest.raises(psycopg.errors.ForeignKeyViolation) as erreur:
        db.execute("UPDATE mots_utilisateur SET page_id = (SELECT id FROM pages)")
    assert erreur.value.diag.constraint_name == "mots_utilisateur_page_fk"


def test_oublier_une_page_garde_ses_mots(client, claude, ana, db):
    claude.repond(traductions(INCONNUS))
    apprendre(client, ana)

    db.execute("DELETE FROM pages")

    assert contenu(db) == (0, 5, 5)
