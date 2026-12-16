"""SQL des comptes et des sessions."""

from datetime import datetime

from psycopg import Connection


def creer_utilisateur(bd: Connection, email: str, mot_de_passe_hash: str) -> int:
    return bd.execute(
        "INSERT INTO utilisateurs (email, mot_de_passe_hash) VALUES (%s, %s) RETURNING id",
        (email, mot_de_passe_hash),
    ).fetchone()[0]


def identifiants(bd: Connection, email: str) -> tuple[int, str] | None:
    return bd.execute(
        "SELECT id, mot_de_passe_hash FROM utilisateurs WHERE email = %s", (email,)
    ).fetchone()


def creer_session(bd: Connection, utilisateur_id: int, jeton_hash: bytes) -> datetime:
    return bd.execute(
        "INSERT INTO sessions (jeton_hash, utilisateur_id, expire_le)"
        " VALUES (%s, %s, now() + interval '30 days') RETURNING expire_le",
        (jeton_hash, utilisateur_id),
    ).fetchone()[0]


def utilisateur_de_session(bd: Connection, jeton_hash: bytes) -> int | None:
    ligne = bd.execute(
        "SELECT utilisateur_id FROM sessions WHERE jeton_hash = %s AND expire_le > now()",
        (jeton_hash,),
    ).fetchone()
    return ligne[0] if ligne else None


def supprimer_session(bd: Connection, jeton_hash: bytes) -> None:
    bd.execute("DELETE FROM sessions WHERE jeton_hash = %s", (jeton_hash,))
