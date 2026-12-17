"""Clé personnelle, budget du mois et compteur de consommation de Claude (F10).

Chaque fonction ouvre sa propre courte transaction : à appeler avant ou après Claude, jamais pendant.
"""

import os

from fastapi import HTTPException

from app import ia
from app.bd import transaction
from app.depots import claude as depot

# Dollars par million de tokens (envoyés, reçus), relevés dans docs/cle-api.md le 2026-12-17.
PRIX = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2, 10),
    "claude-opus-5-5": (4, 20),
}
MESSAGE_BUDGET = "Budget Claude du mois atteint. Augmente-le dans les options."


def secret() -> str:
    return os.environ.get("CLE_CHIFFREMENT", "")


def cout(consommation: ia.Consommation) -> float:
    # Modèle inconnu : le prix le plus haut, pour ne jamais sous-estimer.
    entree, sortie = PRIX.get(consommation.modele, PRIX["claude-opus-5-5"])
    return (consommation.tokens_entree * entree + consommation.tokens_sortie * sortie) / 1_000_000


def compte(utilisateur_id: int) -> dict:
    with transaction() as bd:
        fin_cle, budget, depense = depot.etat(bd, utilisateur_id)
    restant = None if budget is None else round(max(0.0, (budget - depense) / budget * 100))
    return {
        "cle_perso": fin_cle is not None,
        "fin_cle": fin_cle,
        "budget_usd": budget,
        "depense_usd": depense,
        "pourcentage_restant": restant,
    }


def cle_pour_appeler(utilisateur_id: int) -> str | None:
    """La clé personnelle, ou None pour celle du serveur. 402 si le budget du mois est atteint."""
    with transaction() as bd:
        _, budget, depense = depot.etat(bd, utilisateur_id)
        cle = depot.cle(bd, utilisateur_id, secret()) if secret() else None
    if budget is not None and depense >= budget:
        raise HTTPException(402, MESSAGE_BUDGET)
    return cle


def noter(utilisateur_id: int, consommation: ia.Consommation) -> None:
    with transaction() as bd:
        depot.noter_consommation(
            bd,
            utilisateur_id,
            consommation.modele,
            consommation.tokens_entree,
            consommation.tokens_sortie,
            cout(consommation),
        )
