"""Deux révisions simultanées du même mot (contrôle F13, point non bloquant, lot 4 du PLAN).

Fiche : docs/features/F13-mots-acquis.md, section « Cas d'erreur ».
"""

import os
import threading
import time

import psycopg
import pytest

from app.depots import revisions


@pytest.fixture(autouse=True)
def _aucun_mot(db):
    db.execute("TRUNCATE mots CASCADE")


@pytest.fixture
def mot(client, inscrire, db):
    """Un mot à apprendre, à l'étape 2 : (utilisateur_id, mot_id)."""
    ana = inscrire("ana@exemple.fr")
    corps = {
        "langue": "en",
        "mot": "kettle",
        "statut": "a_apprendre",
        "traduction": "bouilloire",
        "phrase": "The kettle is hot.",
    }
    r = client.put("/mots", json=corps, headers=ana)
    assert r.status_code == 200, r.text
    db.execute("UPDATE mots_utilisateur SET etape = 2")
    return db.execute("SELECT utilisateur_id, mot_id FROM mots_utilisateur").fetchone()


def reviser_en_meme_temps(db, utilisateur_id, mot_id, premiere, seconde):
    """La seconde révision commence avant que la première soit validée.

    Renvoie le résultat de la seconde, ou l'exception qu'elle a levée.
    """
    url = os.environ["DATABASE_URL"]
    resultat = {}
    with psycopg.connect(url) as c1, psycopg.connect(url) as c2:
        revisions.noter(c1, utilisateur_id, mot_id, premiere)  # Transaction ouverte.

        def seconde_revision():
            try:
                with c2.transaction():
                    resultat["valeur"] = revisions.noter(c2, utilisateur_id, mot_id, seconde)
            except psycopg.Error as e:
                resultat["valeur"] = e

        fil = threading.Thread(target=seconde_revision)
        fil.start()
        # Attendre que la seconde soit bloquée par le verrou de la première.
        for _ in range(100):
            if db.execute(
                "SELECT count(*) FROM pg_stat_activity WHERE pid = %s AND wait_event_type = 'Lock'",
                (c2.info.backend_pid,),
            ).fetchone()[0]:
                break
            time.sleep(0.05)
        c1.commit()
        fil.join(timeout=10)
    return resultat["valeur"]


def lignes(db):
    return db.execute("SELECT reussie FROM revisions").fetchall()


def test_deux_reussites_simultanees_ne_comptent_qu_une_fois(db, mot):
    seconde = reviser_en_meme_temps(db, *mot, True, True)

    assert seconde is None  # Le mot est déjà acquis : la route répond 404.
    assert lignes(db) == [(True,)]
    assert db.execute("SELECT etape, statut FROM mots_utilisateur").fetchone() == (3, "connu")


def test_une_reussite_puis_un_echec_simultanes_ne_donnent_pas_d_erreur(db, mot):
    seconde = reviser_en_meme_temps(db, *mot, True, False)

    assert seconde is None  # Et non une violation de contrainte, qui donnerait 500.
    assert lignes(db) == [(True,)]
    assert db.execute(
        "SELECT etape, statut, prochaine_revision FROM mots_utilisateur"
    ).fetchone() == (3, "connu", None)
