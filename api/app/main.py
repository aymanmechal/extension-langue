"""Point d'entrée de l'API."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import DataError

from app import ia
from app.routes import (
    analyses,
    claude,
    comptes,
    mots,
    niveaux,
    pages,
    quiz,
    reecritures,
    revisions,
    tableau,
    tests_vocabulaire,
    traductions,
)

journal = logging.getLogger(__name__)

app = FastAPI(title="API d'apprentissage des langues")
app.include_router(analyses.router)
app.include_router(claude.router)
app.include_router(comptes.router)
app.include_router(mots.router)
app.include_router(niveaux.router)
app.include_router(pages.router)
app.include_router(quiz.router)
app.include_router(reecritures.router)
app.include_router(revisions.router)
app.include_router(tableau.router)
app.include_router(tests_vocabulaire.router)
app.include_router(traductions.router)

MESSAGES = {
    "email": "Cet email n'est pas valide.",
    "mot_de_passe": "Le mot de passe doit faire de 10 à 128 caractères.",
    "niveau": "Le niveau doit être A1, A2, B1, B2 ou C1.",
    "langue": "Cette langue n'est pas gérée.",
    "url": "Cette adresse n'est pas valide.",
    "titre": "Le titre est trop long.",
    "texte": "Le texte doit faire 100 000 caractères au plus.",
    "formes": "Il faut de 1 à 5 000 mots à analyser.",
    "mot": "Le mot doit faire de 1 à 60 caractères.",
    "statut": "Le statut doit être a_apprendre ou connu.",
    "traduction": "La traduction doit faire 500 caractères au plus.",
    "phrase": "La phrase doit faire 500 caractères au plus.",
    "budget_usd": "Le budget doit être un nombre de dollars, de 0,01 à 10 000.",
    "cle": "La clé doit commencer par sk-ant- et faire de 20 à 300 caractères, sans espace.",
}


@app.exception_handler(RequestValidationError)
def entree_invalide(_: Request, erreur: RequestValidationError) -> JSONResponse:
    # La réponse par défaut de FastAPI répète la valeur reçue, donc parfois le mot de passe.
    noms = [str(e["loc"][-1]) for e in erreur.errors()]
    champs = {nom: MESSAGES[nom] for nom in noms if nom in MESSAGES}
    detail = " ".join(champs.values()) or "La demande est invalide."
    return JSONResponse({"detail": detail, "champs": champs}, status_code=422)


@app.exception_handler(DataError)
def valeur_refusee(_: Request, erreur: DataError) -> JSONResponse:
    # Valeur que PostgreSQL ne sait pas représenter, comme un texte avec un caractère nul.
    # Seul le type est noté : le message peut contenir la valeur reçue.
    journal.warning("Valeur refusée par PostgreSQL : %s", type(erreur).__name__)
    return JSONResponse({"detail": "La demande est invalide."}, status_code=422)


@app.exception_handler(ia.CleManquante)
def cle_manquante(_: Request, __: ia.CleManquante) -> JSONResponse:
    # La traduction a son propre message ; ici, « Apprendre cette page » ou « À mon niveau ».
    return JSONResponse(
        {"detail": "Indisponible pour le moment : clé Claude manquante dans .env."}, status_code=503
    )


@app.exception_handler(ia.ClaudeIndisponible)
def claude_indisponible(_: Request, __: ia.ClaudeIndisponible) -> JSONResponse:
    return JSONResponse({"detail": "Claude ne répond pas pour le moment."}, status_code=503)


@app.exception_handler(ia.ReponseInutilisable)
def reponse_inutilisable(_: Request, __: ia.ReponseInutilisable) -> JSONResponse:
    return JSONResponse({"detail": "Claude n'a pas donné de réponse utilisable."}, status_code=502)


@app.exception_handler(Exception)
def erreur_interne(_: Request, __: Exception) -> JSONResponse:
    # Le détail part dans les logs du serveur, jamais dans la réponse.
    return JSONResponse({"detail": "Erreur interne du serveur."}, status_code=500)
