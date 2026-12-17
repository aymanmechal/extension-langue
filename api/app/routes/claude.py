"""Clé Claude personnelle et budget mensuel (F10). Contrat de GET /claude/compte partagé."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app import compte_claude
from app.bd import transaction
from app.depots import claude as depot
from app.securite import Utilisateur

router = APIRouter(prefix="/claude")


class Compte(BaseModel):
    cle_perso: bool
    fin_cle: str | None
    budget_usd: float | None
    depense_usd: float
    pourcentage_restant: float | None


class Budget(BaseModel):
    budget_usd: Annotated[float, Field(ge=0.01, le=10_000)] | None


class Cle(BaseModel):
    cle: Annotated[str, StringConstraints(pattern=r"^sk-ant-\S{13,293}$")]


@router.get("/compte", response_model=Compte)
def lire(utilisateur_id: Utilisateur) -> dict:
    return compte_claude.compte(utilisateur_id)


@router.put("/budget", response_model=Compte)
def fixer_budget(demande: Budget, utilisateur_id: Utilisateur) -> dict:
    with transaction() as bd:
        depot.fixer_budget(bd, utilisateur_id, demande.budget_usd)
    return compte_claude.compte(utilisateur_id)


@router.put("/cle", response_model=Compte)
def enregistrer_cle(demande: Cle, utilisateur_id: Utilisateur) -> dict:
    if not compte_claude.secret():
        raise HTTPException(503, "Clé personnelle indisponible : CLE_CHIFFREMENT manque dans .env.")
    with transaction() as bd:
        depot.enregistrer_cle(bd, utilisateur_id, demande.cle, compte_claude.secret())
    return compte_claude.compte(utilisateur_id)


@router.delete("/cle", response_model=Compte)
def supprimer_cle(utilisateur_id: Utilisateur) -> dict:
    with transaction() as bd:
        depot.supprimer_cle(bd, utilisateur_id)
    return compte_claude.compte(utilisateur_id)
