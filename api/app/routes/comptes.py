"""Inscription, connexion et déconnexion."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException
from psycopg import Connection
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, BeforeValidator, EmailStr, Field

from app import securite
from app.bd import transaction
from app.depots import comptes

router = APIRouter()


def _normaliser(email: object) -> object:
    return email.strip().lower() if isinstance(email, str) else email


class Inscription(BaseModel):
    email: Annotated[EmailStr, BeforeValidator(_normaliser)]
    mot_de_passe: str = Field(min_length=10, max_length=128)


class Connexion(BaseModel):
    email: Annotated[str, BeforeValidator(_normaliser)]
    # Sans minimum : un mot de passe trop court est simplement faux. Le maximum borne le calcul.
    mot_de_passe: str = Field(max_length=128)


class Session(BaseModel):
    jeton: str
    expire_le: datetime


def _ouvrir_session(bd: Connection, utilisateur_id: int) -> Session:
    jeton = securite.nouveau_jeton()
    expire_le = comptes.creer_session(bd, utilisateur_id, securite.hacher_jeton(jeton))
    return Session(jeton=jeton, expire_le=expire_le)


@router.post("/inscription", status_code=201)
def inscription(demande: Inscription) -> Session:
    hache = securite.hacher_mot_de_passe(demande.mot_de_passe)
    try:
        # Le compte et sa session sont créés ensemble, ou pas du tout.
        with transaction() as bd:
            return _ouvrir_session(bd, comptes.creer_utilisateur(bd, demande.email, hache))
    except UniqueViolation:
        raise HTTPException(409, "Un compte existe déjà avec cet email.") from None


@router.post("/connexion")
def connexion(demande: Connexion) -> Session:
    with transaction() as bd:
        utilisateur_id, hache = comptes.identifiants(bd, demande.email) or (None, None)
        if not securite.mot_de_passe_correct(hache, demande.mot_de_passe):
            raise HTTPException(401, "Email ou mot de passe incorrect.")
        return _ouvrir_session(bd, utilisateur_id)


@router.post("/deconnexion", status_code=204)
def deconnexion(_: securite.Utilisateur, jeton_hash: securite.JetonHash) -> None:
    with transaction() as bd:
        comptes.supprimer_session(bd, jeton_hash)
