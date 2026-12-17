"""SQL des révisions."""

import datetime

from psycopg import Connection
from psycopg.rows import dict_row


def du_jour(bd: Connection, utilisateur_id: int) -> list[dict]:
    """Mots à réviser aujourd'hui ou en retard, les plus en retard d'abord."""
    return (
        bd.cursor(row_factory=dict_row)
        .execute(
            "SELECT m.id AS mot_id, m.langue, m.lemme, u.traduction, u.phrase, u.etape"
            " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
            " WHERE u.utilisateur_id = %s AND u.statut = 'a_apprendre'"
            "  AND u.prochaine_revision <= current_date"
            " ORDER BY u.prochaine_revision, m.lemme",
            (utilisateur_id,),
        )
        .fetchall()
    )


def noter(
    bd: Connection, utilisateur_id: int, mot_id: int, reussie: bool
) -> tuple[int, datetime.date | None] | None:
    """Écrit la révision, puis rend le mot acquis ou le fait revenir demain.

    None si le mot n'est pas à apprendre.
    """
    ecrite = bd.execute(
        "INSERT INTO revisions (utilisateur_id, mot_id, reussie)"
        " SELECT utilisateur_id, mot_id, %s FROM mots_utilisateur"
        " WHERE utilisateur_id = %s AND mot_id = %s AND statut = 'a_apprendre'",
        (reussie, utilisateur_id, mot_id),
    )
    if ecrite.rowcount == 0:
        return None
    # Réussie : le mot est acquis (F13). Ratée : étape 0, il revient demain.
    # Le calcul se fait dans l'UPDATE : deux révisions simultanées ne perdent pas d'étape.
    return bd.execute(
        "UPDATE mots_utilisateur SET"
        "  etape = CASE WHEN %(reussie)s THEN LEAST(etape + 1, 5) ELSE 0 END,"
        "  statut = CASE WHEN %(reussie)s THEN 'connu' ELSE statut END,"
        "  acquis_le = CASE WHEN %(reussie)s THEN now() END,"
        "  prochaine_revision = CASE WHEN NOT %(reussie)s THEN current_date + 1 END"
        " WHERE utilisateur_id = %(utilisateur)s AND mot_id = %(mot)s"
        " RETURNING etape, prochaine_revision",
        {"reussie": reussie, "utilisateur": utilisateur_id, "mot": mot_id},
    ).fetchone()
