"""Tableau de bord (F11) : les chiffres de l'utilisateur, par langue."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.bd import transaction
from app.depots import niveaux
from app.depots import tableau as depot
from app.securite import Utilisateur

router = APIRouter(prefix="/tableau")


class Langue(BaseModel):
    niveau: str | None
    acquis: int  # Mots acquis grâce à Mot à mot (F13).
    a_apprendre: int
    connus: int
    a_reviser: int
    meilleur_score: int | None
    revisions_semaine: int
    reussite_semaine: int | None


class Tableau(BaseModel):
    langues: dict[str, Langue]


@router.get("")
def tableau(utilisateur_id: Utilisateur) -> Tableau:
    with transaction() as bd:
        niveau = niveaux.lister(bd, utilisateur_id)
        mots = depot.mots(bd, utilisateur_id)
        scores = depot.meilleurs_scores(bd, utilisateur_id)
        revisions = depot.revisions_semaine(bd, utilisateur_id)

    def langue(code: str) -> Langue:
        a_apprendre, connus, a_reviser, acquis = mots.get(code, (0, 0, 0, 0))
        total, reussies = revisions.get(code, (0, 0))
        return Langue(
            niveau=niveau[code],
            acquis=acquis,
            a_apprendre=a_apprendre,
            connus=connus,
            a_reviser=a_reviser,
            meilleur_score=scores.get(code),
            revisions_semaine=total,
            reussite_semaine=round(100 * reussies / total) if total else None,
        )

    return Tableau(langues={code: langue(code) for code in niveau})
