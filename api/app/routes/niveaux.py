"""Niveau de l'utilisateur dans chaque langue."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from psycopg.errors import ForeignKeyViolation
from pydantic import BaseModel

from app.bd import transaction
from app.depots import niveaux
from app.securite import Utilisateur

router = APIRouter(prefix="/niveaux")


class Choix(BaseModel):
    niveau: Literal["A1", "A2", "B1", "B2", "C1"]


@router.get("")
def lister(utilisateur_id: Utilisateur) -> dict[str, str | None]:
    with transaction() as bd:
        return niveaux.lister(bd, utilisateur_id)


@router.put("/{langue}")
def choisir(langue: str, choix: Choix, utilisateur_id: Utilisateur) -> dict[str, str]:
    try:
        with transaction() as bd:
            niveaux.choisir(bd, utilisateur_id, langue, choix.niveau)
    except ForeignKeyViolation as erreur:
        if erreur.diag.constraint_name != "niveaux_langue_fk":
            raise
        raise HTTPException(404, "Cette langue n'est pas gérée.") from None
    return {"langue": langue, "niveau": choix.niveau}
