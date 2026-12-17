"""Composition d'une partie de quiz et barème (F09). Fonctions pures."""

import datetime
import random

NB_QUESTIONS = 10
NB_CHOIX = 4
TYPES = ["traduction", "mot", "ecoute"]
# Une bonne réponse vaut 10 points, plus 5 par bonne réponse d'affilée juste avant, bonus plafonné.
BAREME = {"bonne": 10, "serie": 5, "bonus_max": 20}


class PasAssezDeMots(Exception):
    pass


def composer(mots: list[dict], aujourd_hui: datetime.date, hasard: random.Random) -> list[dict]:
    """Questions d'une partie, à partir des mots à apprendre d'une langue.

    Chaque mot a `mot_id`, `lemme`, `traduction`, `phrase` et `prochaine_revision`.
    """
    if len({m["traduction"] for m in mots}) < NB_CHOIX:
        raise PasAssezDeMots

    dus = sorted(
        (m for m in mots if m["prochaine_revision"] <= aujourd_hui),
        key=lambda m: m["prochaine_revision"],
    )
    autres = [m for m in mots if m["prochaine_revision"] > aujourd_hui]
    hasard.shuffle(autres)
    retenus = (dus + autres)[:NB_QUESTIONS]
    hasard.shuffle(retenus)

    # À tour de rôle, puis mélangés : avec 3 questions ou plus, les trois types sont présents.
    types = [TYPES[i % len(TYPES)] for i in range(len(retenus))]
    hasard.shuffle(types)

    questions = []
    for mot, type_ in zip(retenus, types, strict=True):
        champ = "lemme" if type_ == "mot" else "traduction"
        reponse = mot[champ]
        autres_valeurs = sorted({m[champ] for m in mots} - {reponse})
        choix = [reponse, *hasard.sample(autres_valeurs, NB_CHOIX - 1)]
        hasard.shuffle(choix)
        questions.append(
            {
                "mot_id": mot["mot_id"],
                "type": type_,
                "lemme": mot["lemme"],
                "traduction": mot["traduction"],
                "phrase": mot["phrase"],
                "choix": choix,
                "reponse": reponse,
            }
        )
    return questions


def score(reussites: list[bool]) -> int:
    """Points d'une partie, selon l'ordre des réponses."""
    total = serie = 0
    for reussie in reussites:
        if reussie:
            total += BAREME["bonne"] + min(serie * BAREME["serie"], BAREME["bonus_max"])
            serie += 1
        else:
            serie = 0
    return total
