"""SQL des révisions. Toujours filtré sur l'utilisateur de la session."""

from datetime import date

from psycopg import Connection
from psycopg.rows import dict_row


def du_jour(bd: Connection, utilisateur_id: int) -> list[dict]:
    """Mots à apprendre dont la date est aujourd'hui ou passée, les plus en retard d'abord."""
    return (
        bd.cursor(row_factory=dict_row)
        .execute(
            "SELECT u.mot_id, m.langue, m.lemme AS mot, u.phrase, u.traduction, u.etape"
            " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
            " WHERE u.utilisateur_id = %s AND u.statut = 'a_apprendre'"
            "  AND u.prochaine_revision <= current_date"
            " ORDER BY u.prochaine_revision, m.lemme",
            (utilisateur_id,),
        )
        .fetchall()
    )


def etape_si_du(bd: Connection, utilisateur_id: int, mot_id: int) -> int | None:
    """Étape du mot s'il est à réviser aujourd'hui, sinon None. Verrouille la ligne :
    deux réponses simultanées au même mot passent l'une après l'autre."""
    ligne = bd.execute(
        "SELECT etape FROM mots_utilisateur"
        " WHERE utilisateur_id = %s AND mot_id = %s AND statut = 'a_apprendre'"
        "  AND prochaine_revision <= current_date"
        " FOR UPDATE",
        (utilisateur_id, mot_id),
    ).fetchone()
    return ligne[0] if ligne else None


def noter(bd: Connection, utilisateur_id: int, mot_id: int, reussie: bool) -> None:
    bd.execute(
        "INSERT INTO revisions (utilisateur_id, mot_id, reussie) VALUES (%s, %s, %s)",
        (utilisateur_id, mot_id, reussie),
    )


def planifier(bd: Connection, utilisateur_id: int, mot_id: int, etape: int, jours: int) -> date:
    return bd.execute(
        "UPDATE mots_utilisateur SET etape = %s, prochaine_revision = current_date + %s"
        " WHERE utilisateur_id = %s AND mot_id = %s RETURNING prochaine_revision",
        (etape, jours, utilisateur_id, mot_id),
    ).fetchone()[0]
