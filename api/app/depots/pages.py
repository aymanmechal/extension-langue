"""SQL des pages apprises."""

from psycopg import Connection


def enregistrer(bd: Connection, utilisateur_id: int, url: str, titre: str, langue: str) -> int:
    """Crée la page, ou retrouve celle que l'utilisateur a déjà apprise."""
    return bd.execute(
        "INSERT INTO pages (utilisateur_id, url, titre, langue) VALUES (%s, %s, %s, %s)"
        " ON CONFLICT ON CONSTRAINT pages_utilisateur_url_unique"
        " DO UPDATE SET titre = EXCLUDED.titre RETURNING id",
        (utilisateur_id, url, titre, langue),
    ).fetchone()[0]
