"""Formes d'une page à surligner."""

from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints

from app import linguistique
from app.bd import transaction
from app.depots import mots
from app.securite import Utilisateur

router = APIRouter()


class Demande(BaseModel):
    langue: linguistique.Langue
    formes: list[Annotated[str, StringConstraints(max_length=60)]] = Field(
        min_length=1, max_length=5000
    )


class Reponse(BaseModel):
    a_apprendre: list[str]


@router.post("/analyses")
def analyser(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    with transaction() as bd:
        lemmes = mots.lemmes_a_apprendre(bd, utilisateur_id, demande.langue)
    # Même fonction qu'à l'enregistrement : une forme et son mot se retrouvent toujours.
    return Reponse(
        a_apprendre=[f for f in demande.formes if linguistique.lemme(f, demande.langue) in lemmes]
    )
