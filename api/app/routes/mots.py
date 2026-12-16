"""Mots à apprendre ou connus de l'utilisateur."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app import linguistique
from app.bd import transaction
from app.depots import mots
from app.securite import Utilisateur

router = APIRouter(prefix="/mots")

Statut = Literal["a_apprendre", "connu"]


class Demande(BaseModel):
    langue: linguistique.Langue
    mot: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    statut: Statut
    traduction: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = (
        None
    )
    phrase: str | None = Field(default=None, max_length=500)


class Enregistre(BaseModel):
    id: int
    lemme: str
    statut: Statut


class Mot(Enregistre):
    traduction: str | None
    phrase: str | None


@router.put("")
def enregistrer(demande: Demande, utilisateur_id: Utilisateur) -> Enregistre:
    if linguistique.mots(demande.mot) != [demande.mot]:
        raise HTTPException(422, "Il faut un seul mot, sans chiffre ni ponctuation.")
    traduction = demande.traduction or None
    if demande.statut == "a_apprendre" and traduction is None:
        raise HTTPException(422, "Il faut une traduction pour apprendre un mot.")

    lemme = linguistique.lemme(demande.mot, demande.langue)
    # Le mot et son lien avec l'utilisateur sont écrits ensemble, ou pas du tout.
    with transaction() as bd:
        mot_id = mots.enregistrer(
            bd, utilisateur_id, demande.langue, lemme, demande.statut, traduction, demande.phrase
        )
    return Enregistre(id=mot_id, lemme=lemme, statut=demande.statut)


@router.get("")
def lister(langue: linguistique.Langue, utilisateur_id: Utilisateur) -> list[Mot]:
    with transaction() as bd:
        return mots.lister(bd, utilisateur_id, langue)


@router.delete("/{mot_id}", status_code=204)
def supprimer(mot_id: int, utilisateur_id: Utilisateur) -> None:
    with transaction() as bd:
        if not mots.supprimer(bd, utilisateur_id, mot_id):
            raise HTTPException(404, "Ce mot n'est pas dans ta liste.")
