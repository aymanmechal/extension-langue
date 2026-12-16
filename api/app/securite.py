"""Mots de passe, jetons de session et identification de l'utilisateur."""

import hashlib
import secrets
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.bd import transaction
from app.depots import comptes

_argon2 = PasswordHasher()
# Vérifié quand l'email est inconnu, pour que la réponse prenne le même temps.
_HACHE_FACTICE = _argon2.hash(secrets.token_urlsafe())


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    return _argon2.hash(mot_de_passe)


def mot_de_passe_correct(hache: str | None, mot_de_passe: str) -> bool:
    try:
        _argon2.verify(hache or _HACHE_FACTICE, mot_de_passe)
    except VerifyMismatchError:
        return False
    return hache is not None


def nouveau_jeton() -> str:
    return secrets.token_urlsafe(32)


def hacher_jeton(jeton: str) -> bytes:
    """SHA-256 suffit ici : le jeton est aléatoire, donc impossible à deviner."""
    return hashlib.sha256(jeton.encode()).digest()


def _jeton_hash(
    entete: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> bytes:
    return hacher_jeton(entete.credentials if entete else "")


def _utilisateur_connecte(jeton_hash: Annotated[bytes, Depends(_jeton_hash)]) -> int:
    with transaction() as bd:
        utilisateur_id = comptes.utilisateur_de_session(bd, jeton_hash)
    if utilisateur_id is None:
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return utilisateur_id


JetonHash = Annotated[bytes, Depends(_jeton_hash)]
Utilisateur = Annotated[int, Depends(_utilisateur_connecte)]
