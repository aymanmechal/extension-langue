"""SQL du quiz (F09)."""

from psycopg import Connection
from psycopg.rows import dict_row


def mots_a_apprendre(bd: Connection, utilisateur_id: int, langue: str) -> list[dict]:
    return (
        bd.cursor(row_factory=dict_row)
        .execute(
            "SELECT m.id AS mot_id, m.lemme, u.traduction, u.phrase, u.prochaine_revision"
            " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
            " WHERE u.utilisateur_id = %s AND m.langue = %s AND u.statut = 'a_apprendre'",
            (utilisateur_id, langue),
        )
        .fetchall()
    )


def tous_a_apprendre(bd: Connection, utilisateur_id: int, langue: str, mot_ids: list[int]) -> bool:
    """Vrai si chaque mot est un mot à apprendre de l'utilisateur dans cette langue."""
    (nombre,) = bd.execute(
        "SELECT count(*) FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
        " WHERE u.utilisateur_id = %s AND m.langue = %s AND u.statut = 'a_apprendre'"
        "  AND u.mot_id = ANY(%s)",
        (utilisateur_id, langue, mot_ids),
    ).fetchone()
    return nombre == len(mot_ids)


def meilleur_score(bd: Connection, utilisateur_id: int, langue: str) -> int | None:
    (meilleur,) = bd.execute(
        "SELECT max(score) FROM parties WHERE utilisateur_id = %s AND langue = %s",
        (utilisateur_id, langue),
    ).fetchone()
    return meilleur


def enregistrer_partie(
    bd: Connection, utilisateur_id: int, langue: str, score: int, nb_questions: int
) -> None:
    bd.execute(
        "INSERT INTO parties (utilisateur_id, langue, score, nb_questions) VALUES (%s, %s, %s, %s)",
        (utilisateur_id, langue, score, nb_questions),
    )
