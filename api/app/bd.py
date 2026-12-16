"""Connexion à PostgreSQL."""

import os

import psycopg


def transaction() -> psycopg.Connection:
    """À utiliser avec `with` : valide tout à la fin du bloc, annule tout en cas d'erreur."""
    return psycopg.connect(os.environ["DATABASE_URL"])
