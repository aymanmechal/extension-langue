"""Réviser les mots à apprendre au bon moment."""

import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.bd import transaction
from app.depots import revisions
from app.securite import Utilisateur

router = APIRouter(prefix="/revisions")


class MotDuJour(BaseModel):
    mot_id: int
    langue: str
    lemme: str
    traduction: str
    phrase: str | None
    etape: int


class Demande(BaseModel):
    mot_id: int
    reussie: bool


class Reponse(BaseModel):
    etape: int
    prochaine_revision: datetime.date | None  # None : le mot est acquis (F13).


@router.get("")
def du_jour(utilisateur_id: Utilisateur) -> list[MotDuJour]:
    with transaction() as bd:
        return revisions.du_jour(bd, utilisateur_id)


@router.post("")
def reviser(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    # L'historique et le nouvel état du mot (acquis ou à revoir) sont écrits ensemble, ou pas du tout.
    with transaction() as bd:
        resultat = revisions.noter(bd, utilisateur_id, demande.mot_id, demande.reussie)
    if resultat is None:
        raise HTTPException(404, "Ce mot n'est pas dans ta liste à apprendre.")
    etape, prochaine = resultat
    return Reponse(etape=etape, prochaine_revision=prochaine)
