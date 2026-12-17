"""Test de vocabulaire : propose un niveau. N'écrit rien, l'extension enregistre par PUT /niveaux."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app import estimation
from app.linguistique import Langue
from app.securite import Utilisateur

router = APIRouter()


class Test(BaseModel):
    mots: list[str]


class Reponses(BaseModel):
    coches: list[Annotated[str, StringConstraints(max_length=60)]] = Field(max_length=100)


class Estimation(BaseModel):
    niveau: str
    inventes_coches: int


@router.get("/tests-vocabulaire/{langue}")
def proposer(langue: Langue, _: Utilisateur) -> Test:
    return Test(mots=estimation.mots_du_test(langue))


@router.post("/tests-vocabulaire/{langue}")
def estimer(langue: Langue, reponses: Reponses, _: Utilisateur) -> Estimation:
    coches = set(reponses.coches)
    if not coches <= set(estimation.mots_du_test(langue)):
        raise HTTPException(422, "Un mot coché ne fait pas partie du test.")
    niveau, inventes = estimation.estimer(langue, coches)
    return Estimation(niveau=niveau, inventes_coches=inventes)
