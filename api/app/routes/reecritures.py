"""Réécrire un article avec des mots que l'utilisateur connaît. Rien n'est conservé."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app import ia, linguistique
from app.bd import transaction
from app.depots import mots, niveaux
from app.securite import Utilisateur

router = APIRouter()

# Au-delà, Claude met plus de 30 secondes, et Chrome coupe la demande.
LONGUEUR_MAX = 5000


class Demande(BaseModel):
    langue: linguistique.Langue
    titre: str = Field(max_length=500)
    texte: str = Field(max_length=100_000)


class Reponse(BaseModel):
    paragraphes: list[str]
    connus_avant: int
    connus_apres: int


@router.post("/reecritures")
def reecrire(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    langue = demande.langue
    if len(demande.texte) > LONGUEUR_MAX:
        raise HTTPException(
            422, "L'article est trop long pour être réécrit : 5 000 caractères au plus."
        )
    with transaction() as bd:
        niveau = niveaux.lister(bd, utilisateur_id)[langue]
        statuts = {m["lemme"]: m["statut"] for m in mots.lister(bd, utilisateur_id, langue)}
    if niveau is None:
        raise HTTPException(409, "Choisis d'abord ton niveau dans cette langue.")
    avant = linguistique.part_connue(demande.texte, langue, niveau, statuts)
    if avant is None:
        raise HTTPException(422, "Cette page ne contient pas de texte à lire.")

    # Les mots à apprendre restent : les revoir aide à les retenir.
    inconnus = sorted(
        {
            m
            for m in linguistique.premieres_phrases(demande.texte, langue)
            if m not in statuts and not linguistique.est_connu(m, langue, niveau, None)
        }
    )
    # Aucune transaction n'est ouverte pendant l'appel.
    paragraphes = ia.reecrire(langue, niveau, demande.texte, inconnus)
    apres = linguistique.part_connue("\n".join(paragraphes), langue, niveau, statuts) or 0
    return Reponse(paragraphes=paragraphes, connus_avant=avant, connus_apres=apres)
