"""SQL du tableau de bord (F11). Lecture seule, une requête par bloc."""

from psycopg import Connection


def mots(bd: Connection, utilisateur_id: int) -> dict[str, tuple[int, int, int, int]]:
    """Par langue : mots à apprendre, connus, à réviser aujourd'hui, acquis (F13)."""
    lignes = bd.execute(
        "SELECT m.langue,"
        "  count(*) FILTER (WHERE u.statut = 'a_apprendre'),"
        "  count(*) FILTER (WHERE u.statut = 'connu'),"
        "  count(*) FILTER (WHERE u.statut = 'a_apprendre' AND u.prochaine_revision <= current_date),"
        "  count(*) FILTER (WHERE u.acquis_le IS NOT NULL)"
        " FROM mots_utilisateur u JOIN mots m ON m.id = u.mot_id"
        " WHERE u.utilisateur_id = %s GROUP BY m.langue",
        (utilisateur_id,),
    )
    return {langue: tuple(chiffres) for langue, *chiffres in lignes}


def meilleurs_scores(bd: Connection, utilisateur_id: int) -> dict[str, int]:
    return dict(
        bd.execute(
            "SELECT langue, max(score) FROM parties WHERE utilisateur_id = %s GROUP BY langue",
            (utilisateur_id,),
        ).fetchall()
    )


def revisions_semaine(bd: Connection, utilisateur_id: int) -> dict[str, tuple[int, int]]:
    """Par langue : révisions des 7 derniers jours, et combien sont réussies."""
    lignes = bd.execute(
        "SELECT m.langue, count(*), count(*) FILTER (WHERE r.reussie)"
        " FROM revisions r JOIN mots m ON m.id = r.mot_id"
        " WHERE r.utilisateur_id = %s AND r.faite_le > now() - interval '7 days'"
        " GROUP BY m.langue",
        (utilisateur_id,),
    )
    return {langue: (total, reussies) for langue, total, reussies in lignes}
