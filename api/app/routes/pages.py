"""Apprendre d'un coup les mots inconnus d'une page."""

from typing import Annotated
from urllib.parse import urldefrag, urlsplit

from fastapi import APIRouter, HTTPException
from pydantic import AfterValidator, BaseModel, Field

from app import compte_claude, ia, linguistique
from app.bd import transaction
from app.depots import mots, niveaux, pages
from app.securite import Utilisateur

router = APIRouter()

MOTS_PAR_CLIC = 30


def _adresse(url: str) -> str:
    """Adresse web sans la partie après « # », qui désigne un endroit de la même page."""
    morceaux = urlsplit(url)
    if morceaux.scheme not in ("http", "https") or not morceaux.netloc:
        raise ValueError("adresse web attendue")
    return urldefrag(url).url


class Demande(BaseModel):
    langue: linguistique.Langue
    # 2 000 : une adresse plus longue ne tient pas dans l'index de la contrainte d'unicité.
    url: Annotated[str, Field(max_length=2000), AfterValidator(_adresse)]
    titre: str = Field(max_length=500)
    texte: str = Field(max_length=100_000)


class Ajout(BaseModel):
    mot: str
    traduction: str


class Reponse(BaseModel):
    page_id: int | None
    ajoutes: list[Ajout]
    restants: int


@router.post("/pages")
def apprendre(demande: Demande, utilisateur_id: Utilisateur) -> Reponse:
    langue = demande.langue
    with transaction() as bd:
        niveau = niveaux.lister(bd, utilisateur_id)[langue]
        statuts = {m["lemme"]: m["statut"] for m in mots.lister(bd, utilisateur_id, langue)}
    if niveau is None:
        raise HTTPException(409, "Choisis d'abord ton niveau dans cette langue.")

    phrases = linguistique.premieres_phrases(demande.texte, langue)
    inconnus = [
        mot
        for mot in phrases
        if mot not in statuts and not linguistique.est_connu(mot, langue, niveau, None)
    ]
    inconnus.sort(key=lambda mot: linguistique.ordre_de_frequence(mot, langue))
    choisis = inconnus[:MOTS_PAR_CLIC]
    restants = len(inconnus) - len(choisis)
    if not choisis:
        return Reponse(page_id=None, ajoutes=[], restants=0)

    # Claude répond avant l'ouverture de la transaction : l'appel peut durer plusieurs secondes.
    cle = compte_claude.cle_pour_appeler(utilisateur_id)
    traductions, consommation = ia.traduire_liste(
        langue, {mot: phrases[mot] for mot in choisis}, cle=cle
    )
    compte_claude.noter(utilisateur_id, consommation)

    # La page, les mots et leurs liens sont écrits ensemble, ou pas du tout.
    with transaction() as bd:
        page_id = pages.enregistrer(bd, utilisateur_id, demande.url, demande.titre, langue)
        # Toujours dans le même ordre : deux demandes simultanées ne peuvent pas se bloquer.
        ajoutes = {
            mot
            for mot in sorted(traductions)
            if mots.ajouter(
                bd, utilisateur_id, page_id, langue, mot, traductions[mot], phrases[mot]
            )
        }
        if not ajoutes:
            # Que des noms propres, ou des mots enregistrés entre-temps : pas de page vide.
            bd.rollback()
            page_id = None
    return Reponse(
        page_id=page_id,
        ajoutes=[Ajout(mot=m, traduction=traductions[m]) for m in choisis if m in ajoutes],
        restants=restants,
    )
