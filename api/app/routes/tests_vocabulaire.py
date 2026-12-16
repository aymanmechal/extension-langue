"""Test de vocabulaire pour estimer son niveau. Rien n'est enregistré."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import linguistique
from app.securite import Utilisateur

router = APIRouter(prefix="/tests-vocabulaire")


class Test(BaseModel):
    mots: list[str]


class Reponses(BaseModel):
    connus: list[str] = Field(max_length=100)


class Estimation(BaseModel):
    niveau: str


@router.get("/{langue}")
def mots_du_test(langue: linguistique.Langue, _: Utilisateur) -> Test:
    return Test(mots=linguistique.mots_du_test(langue))


@router.post("/{langue}")
def estimer(langue: linguistique.Langue, reponses: Reponses, _: Utilisateur) -> Estimation:
    return Estimation(niveau=linguistique.niveau_estime(langue, set(reponses.connus)))
