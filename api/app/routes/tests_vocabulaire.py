"""Test de vocabulaire : liste des mots, puis niveau proposé. Rien n'est écrit en base."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictStr

from app import estimation
from app.linguistique import Langue
from app.securite import Utilisateur

router = APIRouter(prefix="/tests-vocabulaire")


class Test(BaseModel):
    mots: list[str]


class Reponses(BaseModel):
    connus: Annotated[list[StrictStr], Field(max_length=100)]


class Proposition(BaseModel):
    niveau: str
    mots_inventes: int


@router.get("/{langue}")
def mots_du_test(langue: Langue, _: Utilisateur) -> Test:
    return Test(mots=estimation.liste(langue))


@router.post("/{langue}")
def proposer(langue: Langue, reponses: Reponses, _: Utilisateur) -> Proposition:
    connus = set(reponses.connus)
    if not connus <= set(estimation.liste(langue)):
        # Le mot reçu n'est pas répété : il vient du client.
        raise HTTPException(422, "Un des mots cochés ne fait pas partie du test.")
    niveau, inventes = estimation.estimer(langue, connus)
    return Proposition(niveau=niveau, mots_inventes=inventes)
