"""Réécrire un article avec des mots que l'utilisateur connaît. Rien n'est écrit en base."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app import ia, linguistique
from app.bd import transaction
from app.depots import mots, niveaux
from app.securite import Utilisateur

router = APIRouter()

# Claude doit réécrire le texte en moins de 28 secondes : voir la fiche F07.
LONGUEUR_MAX = 5000


class Demande(BaseModel):
    langue: linguistique.Langue
    # La longueur est vérifiée dans la route, pour donner un message qui cite la limite.
    texte: str = Field(max_length=100_000)


class Reponse(BaseModel):
    paragraphes: list[str]
    connus_avant: int
    connus_apres: int


def _nombre(n: int) -> str:
    """5000 donne « 5 000 », comme on l'écrit en français."""
    return f"{n:,}".replace(",", " ")


@router.post("/reecritures")
def reecrire(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    langue, texte = demande.langue, demande.texte.strip()
    if len(texte) > LONGUEUR_MAX:
        raise HTTPException(
            413,
            f"Cet article est trop long pour être réécrit : {_nombre(len(texte))} caractères,"
            f" {_nombre(LONGUEUR_MAX)} au plus.",
        )
    with transaction() as bd:
        niveau = niveaux.lister(bd, utilisateur_id)[langue]
        statuts = {m["lemme"]: m["statut"] for m in mots.lister(bd, utilisateur_id, langue)}
    if niveau is None:
        raise HTTPException(409, "Choisis d'abord ton niveau dans cette langue.")
    avant = linguistique.pourcentage_connu(texte, langue, niveau, statuts)
    if avant is None:
        raise HTTPException(422, "Cette page ne contient pas de texte à réécrire.")

    # Les mots à apprendre ne sont pas remplacés : les revoir aide à les retenir.
    formes = dict.fromkeys(linguistique.lemme(m, langue) for m in linguistique.mots(texte))
    a_remplacer = [
        f
        for f in formes
        if statuts.get(f) is None and not linguistique.est_connu(f, langue, niveau, None)
    ]
    # Aucune transaction n'est ouverte ici : l'appel peut durer plusieurs secondes.
    paragraphes = ia.reecrire(langue, niveau, texte, a_remplacer)
    apres = linguistique.pourcentage_connu("\n".join(paragraphes), langue, niveau, statuts)
    return Reponse(paragraphes=paragraphes, connus_avant=avant, connus_apres=apres or 0)
