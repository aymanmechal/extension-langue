"""Traduction d'un mot dans sa phrase, gardée en cache pour la même phrase (F10)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from app import compte_claude, ia, linguistique
from app.bd import transaction
from app.depots import claude, mots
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
    langue, phrase = demande.langue, demande.phrase
    lemme = linguistique.lemme(demande.mot, langue)
    with transaction() as bd:
        statut, enregistree = mots.trouver(bd, utilisateur_id, langue, lemme)
        # Un mot de ma liste : ma traduction, avant le cache partagé, sans Claude (CA11).
        en_cache = (
            (enregistree, "")
            if enregistree
            else claude.traduction_en_cache(bd, langue, lemme, phrase)
        )
    if en_cache is None:
        # Aucune transaction ne reste ouverte pendant l'appel à Claude.
        cle = compte_claude.cle_pour_appeler(utilisateur_id)
        try:
            resultat, consommation = ia.traduire(langue, demande.mot, phrase, cle=cle)
        except ia.CleManquante:
            # Sans Claude, la bulle montre ce que l'utilisateur a déjà, ou lui laisse traduire.
            sans_cle = {"lemme": lemme, "statut": statut, "traduction": enregistree}
            return JSONResponse(
                {"detail": ia.MESSAGE_CLE_MANQUANTE, "sans_cle": sans_cle}, status_code=503
            )
        compte_claude.noter(utilisateur_id, consommation)
        en_cache = (resultat.traduction, resultat.nature)
        with transaction() as bd:
            claude.garder_traduction(bd, langue, lemme, phrase, *en_cache)
    traduction, nature = en_cache
    return Reponse(
        mot=demande.mot, lemme=lemme, traduction=traduction, nature=nature, statut=statut
    )
