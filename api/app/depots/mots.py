"""SQL des mots enregistrés."""

from psycopg import Connection
from psycopg.rows import dict_row


def _id_du_mot(bd: Connection, langue: str, lemme: str) -> int:
    """Crée le mot s'il n'existe pas encore. Il est partagé entre les utilisateurs."""
    bd.execute(
        "INSERT INTO mots (langue, lemme) VALUES (%s, %s)"
        " ON CONFLICT ON CONSTRAINT mots_langue_lemme_unique DO NOTHING",
        (langue, lemme),
    )
    return bd.execute(
        "SELECT id FROM mots WHERE langue = %s AND lemme = %s", (langue, lemme)
    ).fetchone()[0]


def enregistrer(
    bd: Connection,
    utilisateur_id: int,
    langue: str,
    lemme: str,
    statut: str,
    traduction: str | None,
    phrase: str | None,
) -> int:
    mot_id = _id_du_mot(bd, langue, lemme)
    # Même statut qu'avant : le WHERE ne modifie rien, donc l'avancement est gardé.
    bd.execute(
        "INSERT INTO mots_utilisateur AS m"
        " (utilisateur_id, mot_id, statut, traduction, phrase, prochaine_revision)"
        " VALUES (%(utilisateur)s, %(mot)s, %(statut)s, %(traduction)s, %(phrase)s,"
        "  CASE WHEN %(statut)s = 'a_apprendre' THEN current_date END)"
        " ON CONFLICT ON CONSTRAINT mots_utilisateur_pk DO UPDATE SET"
        "  statut = EXCLUDED.statut,"
        "  traduction = COALESCE(EXCLUDED.traduction, m.traduction),"
        "  phrase = COALESCE(EXCLUDED.phrase, m.phrase),"
        "  etape = 0,"
        "  prochaine_revision = EXCLUDED.prochaine_revision,"
        "  acquis_le = NULL"  # Un statut choisi par l'utilisateur n'est pas une acquisition (F13).
        " WHERE m.statut <> EXCLUDED.statut",
        {
            "utilisateur": utilisateur_id,
            "mot": mot_id,
            "statut": statut,
            "traduction": traduction,
            "phrase": phrase,
        },
    )
    return mot_id


def ajouter(
    bd: Connection,
    utilisateur_id: int,
    page_id: int,
    langue: str,
    lemme: str,
    traduction: str,
    phrase: str,
) -> bool:
    """Ajoute un mot à apprendre trouvé dans une page. Faux s'il était déjà enregistré."""
    resultat = bd.execute(
        "INSERT INTO mots_utilisateur"
        " (utilisateur_id, mot_id, page_id, statut, traduction, phrase, prochaine_revision)"
        " VALUES (%s, %s, %s, 'a_apprendre', %s, %s, current_date)"
        " ON CONFLICT ON CONSTRAINT mots_utilisateur_pk DO NOTHING",
        (utilisateur_id, _id_du_mot(bd, langue, lemme), page_id, traduction, phrase),
    )
    return resultat.rowcount == 1


def lister(bd: Connection, utilisateur_id: int, langue: str) -> list[dict]:
    return (
        bd.cursor(row_factory=dict_row)
        .execute(
            "SELECT m.id, m.lemme, u.statut, u.traduction, u.phrase"
            " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
            " WHERE u.utilisateur_id = %s AND m.langue = %s ORDER BY m.lemme",
            (utilisateur_id, langue),
        )
        .fetchall()
    )


def trouver(
    bd: Connection, utilisateur_id: int, langue: str, lemme: str
) -> tuple[str | None, str | None]:
    """Statut et traduction enregistrés par l'utilisateur, ou deux fois None."""
    ligne = bd.execute(
        "SELECT u.statut, u.traduction FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
        " WHERE u.utilisateur_id = %s AND m.langue = %s AND m.lemme = %s",
        (utilisateur_id, langue, lemme),
    ).fetchone()
    return ligne or (None, None)


def supprimer(bd: Connection, utilisateur_id: int, mot_id: int) -> bool:
    """Retire le mot de la liste de l'utilisateur. Faux s'il n'y était pas."""
    resultat = bd.execute(
        "DELETE FROM mots_utilisateur WHERE utilisateur_id = %s AND mot_id = %s",
        (utilisateur_id, mot_id),
    )
    return resultat.rowcount == 1


def lemmes_a_apprendre(bd: Connection, utilisateur_id: int, langue: str) -> set[str]:
    lignes = bd.execute(
        "SELECT m.lemme FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
        " WHERE u.utilisateur_id = %s AND m.langue = %s AND u.statut = 'a_apprendre'",
        (utilisateur_id, langue),
    )
    return {lemme for (lemme,) in lignes}
