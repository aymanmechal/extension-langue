"""SQL des niveaux par langue."""

from psycopg import Connection


def lister(bd: Connection, utilisateur_id: int) -> dict[str, str | None]:
    """Toutes les langues gérées, avec None quand le niveau n'est pas choisi."""
    return dict(
        bd.execute(
            "SELECT l.code, n.niveau FROM langues l"
            " LEFT JOIN niveaux n ON n.langue = l.code AND n.utilisateur_id = %s"
            " ORDER BY l.code",
            (utilisateur_id,),
        ).fetchall()
    )


def choisir(bd: Connection, utilisateur_id: int, langue: str, niveau: str) -> None:
    bd.execute(
        "INSERT INTO niveaux (utilisateur_id, langue, niveau) VALUES (%s, %s, %s)"
        " ON CONFLICT (utilisateur_id, langue) DO UPDATE SET niveau = EXCLUDED.niveau",
        (utilisateur_id, langue, niveau),
    )
