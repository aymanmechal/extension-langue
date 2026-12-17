"""Découpage en mots et forme de base. Fonctions pures, seule source de ces deux règles."""

import math
import re
from functools import cache
from typing import Literal

import simplemma
from wordfreq import top_n_list, zipf_frequency

# Ajouter une langue : ici, dans la table « langues » et dans extension/langues.js.
Langue = Literal["en", "es"]

# Des lettres, avec une apostrophe possible à l'intérieur : « don't ». Ni chiffre ni tiret,
# car un double-clic sur « well-known » ne sélectionne que « well ».
_MOT = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def mots(texte: str) -> list[str]:
    return _MOT.findall(texte)


def lemme(mot: str, langue: Langue) -> str:
    """Forme de base en minuscules : « Running » donne « run »."""
    forme = mot.lower().replace("’", "'")
    if langue == "en":
        forme = forme.removesuffix("'s")  # bank's -> bank
    return simplemma.lemmatize(forme, lang=langue).lower() if forme else ""


# Nombre de mots supposés connus. Voir « Mot connu : la règle unique » dans docs/architecture.md.
MOTS_CONNUS = {"A1": 500, "A2": 1000, "B1": 2000, "B2": 4000, "C1": 8000}

_FIN_DE_PHRASE = re.compile(r"(?<=[.!?…])\s+")


@cache
def _rangs(langue: Langue) -> dict[str, int]:
    """Rang de chaque forme de base, de la plus fréquente (0) à la plus rare."""
    rangs: dict[str, int] = {}
    for entree in top_n_list(langue, 30_000):
        for mot in mots(entree):
            rangs.setdefault(lemme(mot, langue), len(rangs))
    return rangs


def rang(forme_de_base: str, langue: Langue) -> float:
    return _rangs(langue).get(forme_de_base, math.inf)


def ordre_de_frequence(forme_de_base: str, langue: Langue) -> tuple[float, float]:
    """Clé de tri, du plus fréquent au plus rare. Au-delà des mots classés, la fréquence
    départage les mots que le rang laisse à égalité."""
    return rang(forme_de_base, langue), -zipf_frequency(forme_de_base, langue)


def est_connu(forme_de_base: str, langue: Langue, niveau: str, statut: str | None) -> bool:
    """Un statut choisi par l'utilisateur l'emporte toujours sur l'estimation par le niveau."""
    if statut is not None:
        return statut == "connu"
    return rang(forme_de_base, langue) < MOTS_CONNUS[niveau]


def pourcentage_connu(
    texte: str, langue: Langue, niveau: str, statuts: dict[str, str]
) -> int | None:
    """Part des mots du texte, comptés à chaque apparition, que l'utilisateur connaît.
    `statuts` donne le statut choisi pour chaque forme de base. None si le texte est sans mot."""
    formes = [lemme(mot, langue) for mot in mots(texte)]
    if not formes:
        return None
    connus = sum(est_connu(f, langue, niveau, statuts.get(f)) for f in formes)
    return round(100 * connus / len(formes))


def premieres_phrases(texte: str, langue: Langue) -> dict[str, str]:
    """Chaque forme de base du texte, avec la première phrase où elle apparaît."""
    resultat: dict[str, str] = {}
    for ligne in texte.splitlines():
        for phrase in _FIN_DE_PHRASE.split(ligne.strip()):
            for mot in mots(phrase):
                # Une lettre seule (« c », « s ») n'est pas un mot à apprendre.
                if len(mot) > 1:
                    resultat.setdefault(lemme(mot, langue), _couper(phrase, mot))
    return resultat


def _couper(phrase: str, mot: str, longueur: int = 500) -> str:
    """Garde au plus `longueur` caractères, autour du mot."""
    debut = max(0, min(phrase.find(mot) - longueur // 2, len(phrase) - longueur))
    return phrase[debut : debut + longueur]
