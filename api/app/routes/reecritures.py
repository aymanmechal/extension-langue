"""Réécrire un article avec des mots connus. Seule la consommation de Claude est écrite (F10)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app import compte_claude, ia, linguistique
from app.bd import transaction
from app.depots import mots, niveaux
from app.securite import Utilisateur

router = APIRouter()

# Chrome coupe une demande après 30 secondes : un texte plus long prend plus de temps à réécrire.
LONGUEUR_MAX = 5000


class Demande(BaseModel):
    langue: linguistique.Langue
    titre: str = Field(max_length=500)
    texte: str


class Reponse(BaseModel):
    paragraphes: list[str]
    connus_avant: int
    connus_apres: int


@router.post("/reecritures")
def reecrire(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    langue, texte = demande.langue, demande.texte
    # Vérifié ici et non par Pydantic, pour un message propre à cette route.
    if len(texte) > LONGUEUR_MAX:
        raise HTTPException(422, "Cet article est trop long : 5 000 caractères au plus.")
    if not linguistique.mots(texte):
        raise HTTPException(422, "Ce texte ne contient aucun mot à réécrire.")
    with transaction() as bd:
        niveau = niveaux.lister(bd, utilisateur_id)[langue]
        statuts = {m["lemme"]: m["statut"] for m in mots.lister(bd, utilisateur_id, langue)}
    if niveau is None:
        raise HTTPException(409, "Choisis d'abord ton niveau dans cette langue.")

    # Les mots à apprendre restent : les revoir aide à les retenir.
    formes = dict.fromkeys(linguistique.lemme(m, langue) for m in linguistique.mots(texte))
    inconnus = [
        f
        for f in formes
        if f not in statuts and not linguistique.est_connu(f, langue, niveau, None)
    ]
    cle = compte_claude.cle_pour_appeler(utilisateur_id)
    paragraphes, consommation = ia.reecrire(langue, niveau, texte, inconnus, cle=cle)
    compte_claude.noter(utilisateur_id, consommation)
    apres = linguistique.part_connue("\n".join(paragraphes), langue, niveau, statuts)
    if apres is None:
        raise ia.ReponseInutilisable
    return Reponse(
        paragraphes=paragraphes,
        connus_avant=linguistique.part_connue(texte, langue, niveau, statuts),
        connus_apres=apres,
    )
