"""Outils communs : un vrai PostgreSQL, vidé avant chaque test."""

import os

import psycopg
import pytest

MOT_DE_PASSE = "correct-cheval-2026"


@pytest.fixture
def db():
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url, autocommit=True) as connexion:
        # Garde-fou : le TRUNCATE ci-dessous effacerait les vrais comptes.
        assert connexion.info.dbname.endswith("_test"), "Les tests exigent une base *_test"
        # Le cache des traductions (F10) n'appartient à personne : le vider aussi.
        connexion.execute("TRUNCATE utilisateurs, traductions_cache CASCADE")
        yield connexion


@pytest.fixture
def client(db):
    from fastapi.testclient import TestClient

    from app.main import app

    # Une erreur interne doit donner une réponse 500, comme en vrai.
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def inscrire(client):
    """Crée un compte et renvoie les en-têtes de sa session."""

    def _inscrire(email):
        r = client.post("/inscription", json={"email": email, "mot_de_passe": MOT_DE_PASSE})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['jeton']}"}

    return _inscrire
