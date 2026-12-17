"""Révision espacée des mots à apprendre."""

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StrictBool, StrictInt

from app.bd import transaction
from app.depots import revisions
from app.securite import Utilisateur

router = APIRouter(prefix="/revisions")

# Jours avant la prochaine révision, selon la nouvelle étape (1 à 5).
INTERVALLES = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
ETAPE_MAX = 5


def prochaine_etape(etape: int, reussie: bool) -> tuple[int, int]:
    """Nouvelle étape et nombre de jours avant la prochaine révision."""
    if not reussie:
        return 0, 1
    nouvelle = min(etape + 1, ETAPE_MAX)
    return nouvelle, INTERVALLES[nouvelle]


class MotDuJour(BaseModel):
    mot_id: int
    langue: str
    mot: str
    phrase: str | None
    traduction: str
    etape: int


class Reponse(BaseModel):
    mot_id: StrictInt
    reussie: StrictBool


class Resultat(BaseModel):
    etape: int
    prochaine_revision: date


@router.get("")
def du_jour(utilisateur_id: Utilisateur) -> list[MotDuJour]:
    with transaction() as bd:
        return revisions.du_jour(bd, utilisateur_id)


@router.post("")
def reviser(reponse: Reponse, utilisateur_id: Utilisateur) -> Resultat:
    # L'historique et la prochaine date sont écrits ensemble, ou pas du tout.
    with transaction() as bd:
        etape = revisions.etape_si_du(bd, utilisateur_id, reponse.mot_id)
        if etape is None:
            raise HTTPException(404, "Ce mot n'est pas à réviser aujourd'hui.")
        nouvelle, jours = prochaine_etape(etape, reponse.reussie)
        revisions.noter(bd, utilisateur_id, reponse.mot_id, reponse.reussie)
        date_suivante = revisions.planifier(bd, utilisateur_id, reponse.mot_id, nouvelle, jours)
    return Resultat(etape=nouvelle, prochaine_revision=date_suivante)
