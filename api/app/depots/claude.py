"""SQL de F10 : cache des traductions, consommation de Claude, clé et budget de l'utilisateur."""

from psycopg import Connection


def traduction_en_cache(
    bd: Connection, langue: str, lemme: str, phrase: str
) -> tuple[str, str] | None:
    """(traduction, nature) déjà obtenue pour ce mot dans cette phrase, ou None."""
    return bd.execute(
        "SELECT traduction, nature FROM traductions_cache"
        " WHERE langue = %s AND lemme = %s AND phrase = %s",
        (langue, lemme, phrase),
    ).fetchone()


def garder_traduction(
    bd: Connection, langue: str, lemme: str, phrase: str, traduction: str, nature: str
) -> None:
    bd.execute(
        "INSERT INTO traductions_cache (langue, lemme, phrase, traduction, nature)"
        " VALUES (%s, %s, %s, %s, %s) ON CONFLICT ON CONSTRAINT traductions_cache_pk DO NOTHING",
        (langue, lemme, phrase, traduction, nature),
    )


def noter_consommation(
    bd: Connection, utilisateur_id: int, modele: str, entree: int, sortie: int, cout: float
) -> None:
    bd.execute(
        "INSERT INTO consommations_claude"
        " (utilisateur_id, modele, tokens_entree, tokens_sortie, cout_usd)"
        " VALUES (%s, %s, %s, %s, %s)",
        (utilisateur_id, modele, entree, sortie, cout),
    )


def etat(bd: Connection, utilisateur_id: int) -> tuple[str | None, float | None, float]:
    """(fin de la clé, budget, dépense du mois civil en cours)."""
    fin_cle, budget, depense = bd.execute(
        "SELECT c.fin_cle, c.budget_usd,"
        " (SELECT coalesce(sum(cout_usd), 0) FROM consommations_claude"
        "  WHERE utilisateur_id = %s AND cree_le >= date_trunc('month', now()))"
        " FROM (SELECT 1) AS seul LEFT JOIN comptes_claude AS c ON c.utilisateur_id = %s",
        (utilisateur_id, utilisateur_id),
    ).fetchone()
    return fin_cle, None if budget is None else float(budget), float(depense)


def cle(bd: Connection, utilisateur_id: int, secret: str) -> str | None:
    """La clé personnelle déchiffrée, ou None."""
    ligne = bd.execute(
        "SELECT pgp_sym_decrypt(cle_chiffree, %s) FROM comptes_claude"
        " WHERE utilisateur_id = %s AND cle_chiffree IS NOT NULL",
        (secret, utilisateur_id),
    ).fetchone()
    return ligne and ligne[0]


def enregistrer_cle(bd: Connection, utilisateur_id: int, cle: str, secret: str) -> None:
    bd.execute(
        "INSERT INTO comptes_claude (utilisateur_id, cle_chiffree, fin_cle)"
        " VALUES (%s, pgp_sym_encrypt(%s, %s), %s)"
        " ON CONFLICT ON CONSTRAINT comptes_claude_pk"
        " DO UPDATE SET cle_chiffree = excluded.cle_chiffree, fin_cle = excluded.fin_cle",
        (utilisateur_id, cle, secret, cle[-4:]),
    )


def supprimer_cle(bd: Connection, utilisateur_id: int) -> None:
    bd.execute(
        "UPDATE comptes_claude SET cle_chiffree = NULL, fin_cle = NULL WHERE utilisateur_id = %s",
        (utilisateur_id,),
    )


def fixer_budget(bd: Connection, utilisateur_id: int, budget: float | None) -> None:
    bd.execute(
        "INSERT INTO comptes_claude (utilisateur_id, budget_usd) VALUES (%s, %s)"
        " ON CONFLICT ON CONSTRAINT comptes_claude_pk DO UPDATE SET budget_usd = excluded.budget_usd",
        (utilisateur_id, budget),
    )
