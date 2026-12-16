"""Traduction d'un mot dans sa phrase."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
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


@router.post("/traductions", response_model=Reponse)
def traduire(demande: Demande, utilisateur_id: Utilisateur) -> Reponse | JSONResponse:
    if demande.mot not in linguistique.mots(demande.phrase):
        raise HTTPException(422, "Ce mot n'apparaît pas dans la phrase.")
    try:
        resultat = ia.traduire(demande.langue, demande.mot, demande.phrase)
    except ia.CleManquante:
        resultat = None
    lemme = linguistique.lemme(demande.mot, demande.langue)
    # Après la réponse de Claude : aucune transaction ne reste ouverte pendant l'appel.
    with transaction() as bd:
        statut, enregistree = mots.trouver(bd, utilisateur_id, demande.langue, lemme)
    if resultat is None:
        # Sans Claude, la bulle montre ce que l'utilisateur a déjà, ou lui laisse traduire.
        sans_cle = {"lemme": lemme, "statut": statut, "traduction": enregistree}
        return JSONResponse(
            {"detail": ia.MESSAGE_CLE_MANQUANTE, "sans_cle": sans_cle}, status_code=503
        )
    return Reponse(
        mot=demande.mot,
        lemme=lemme,
        traduction=resultat.traduction,
        nature=resultat.nature,
        statut=statut,
    )
