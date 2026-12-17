"""Quiz sur les mots à apprendre (F09). Une partie terminée compte comme une révision.

Une bonne réponse rend le mot acquis (F13), comme « Je savais ».
"""

import datetime
import random

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app import quiz
from app.bd import transaction
from app.depots import quiz as depot
from app.depots import revisions
from app.linguistique import Langue
from app.securite import Utilisateur

router = APIRouter(prefix="/quiz")

PAS_ASSEZ = "Enregistre au moins 4 mots pour jouer."
MOT_ABSENT = "Un mot de la partie n'est plus dans ta liste à apprendre."


class Question(BaseModel):
    mot_id: int
    type: str
    lemme: str
    traduction: str
    phrase: str | None
    choix: list[str]
    reponse: str


class Partie(BaseModel):
    questions: list[Question]
    bareme: dict[str, int]
    meilleur_score: int | None


class Reponse(BaseModel):
    mot_id: int
    reussie: bool


class Reponses(BaseModel):
    reponses: list[Reponse] = Field(min_length=1, max_length=quiz.NB_QUESTIONS)

    @field_validator("reponses")
    @classmethod
    def sans_doublon(cls, reponses: list[Reponse]) -> list[Reponse]:
        if len({r.mot_id for r in reponses}) != len(reponses):
            raise ValueError("Un mot apparaît deux fois.")
        return reponses


class Resultat(BaseModel):
    score: int
    meilleur_score: int
    record: bool


@router.get("/{langue}")
def nouvelle_partie(langue: Langue, utilisateur_id: Utilisateur) -> Partie:
    with transaction() as bd:
        mots = depot.mots_a_apprendre(bd, utilisateur_id, langue)
        meilleur = depot.meilleur_score(bd, utilisateur_id, langue)
    try:
        questions = quiz.composer(mots, datetime.date.today(), random.Random())
    except quiz.PasAssezDeMots:
        raise HTTPException(409, PAS_ASSEZ) from None
    return Partie(questions=questions, bareme=quiz.BAREME, meilleur_score=meilleur)


@router.post("/{langue}/parties", status_code=201)
def finir_partie(langue: Langue, demande: Reponses, utilisateur_id: Utilisateur) -> Resultat:
    score = quiz.score([r.reussie for r in demande.reponses])
    mot_ids = [r.mot_id for r in demande.reponses]
    # La partie et la révision de chaque mot sont écrites ensemble, ou pas du tout.
    with transaction() as bd:
        if not depot.tous_a_apprendre(bd, utilisateur_id, langue, mot_ids):
            raise HTTPException(404, MOT_ABSENT)
        precedent = depot.meilleur_score(bd, utilisateur_id, langue) or 0
        depot.enregistrer_partie(bd, utilisateur_id, langue, score, len(mot_ids))
        for r in demande.reponses:
            # Même règle que « Je savais » ou « Je ne savais pas » (F06).
            if revisions.noter(bd, utilisateur_id, r.mot_id, r.reussie) is None:
                raise HTTPException(404, MOT_ABSENT)  # Annule aussi la partie.
    return Resultat(score=score, meilleur_score=max(score, precedent), record=score > precedent)
