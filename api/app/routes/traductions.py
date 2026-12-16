"""Traduction d'un mot dans sa phrase."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app import ia, linguistique
from app.bd import transaction
from app.depots import mots
from app.securite import Utilisateur

router = APIRouter()


class Demande(BaseModel):
    langue: linguistique.Langue
    mot: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    phrase: str = Field(max_length=500)


class Reponse(BaseModel):
    mot: str
    lemme: str
    traduction: str
    nature: str
    statut: str | None


@router.post("/traductions")
def traduire(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    if demande.mot not in linguistique.mots(demande.phrase):
        raise HTTPException(422, "Ce mot n'apparaît pas dans la phrase.")
    resultat = ia.traduire(demande.langue, demande.mot, demande.phrase)
    lemme = linguistique.lemme(demande.mot, demande.langue)
    # Après la réponse de Claude : aucune transaction ne reste ouverte pendant l'appel.
    with transaction() as bd:
        statut = mots.statut(bd, utilisateur_id, demande.langue, lemme)
    return Reponse(
        mot=demande.mot,
        lemme=lemme,
        traduction=resultat.traduction,
        nature=resultat.nature,
        statut=statut,
    )
