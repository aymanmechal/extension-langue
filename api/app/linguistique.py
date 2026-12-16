"""Découpage en mots et forme de base. Fonctions pures, seule source de ces deux règles."""

import re
from typing import Literal

import simplemma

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
