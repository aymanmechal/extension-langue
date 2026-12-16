"""Découpage en mots et forme de base. Fonctions pures, seule source de ces deux règles."""

import math
import re
from functools import cache
from typing import Literal

import simplemma
from wordfreq import top_n_list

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


def est_connu(forme_de_base: str, langue: Langue, niveau: str, statut: str | None) -> bool:
    """Un statut choisi par l'utilisateur l'emporte toujours sur l'estimation par le niveau."""
    if statut is not None:
        return statut == "connu"
    return rang(forme_de_base, langue) < MOTS_CONNUS[niveau]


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


def part_connue(texte: str, langue: Langue, niveau: str, statuts: dict[str, str]) -> int | None:
    """Pourcentage arrondi des mots du texte qui sont connus. Chaque occurrence compte."""
    lemmes = [lemme(mot, langue) for mot in mots(texte)]
    if not lemmes:
        return None
    connus = sum(est_connu(m, langue, niveau, statuts.get(m)) for m in lemmes)
    return round(100 * connus / len(lemmes))


# F08. Mots qui n'existent pas : les cocher trahit une réponse trop optimiste.
MOTS_INVENTES: dict[Langue, list[str]] = {
    "en": ["frandle", "glorp", "plimber"],
    "es": ["borlacio", "cuspillo", "tremuja"],
}
MOTS_PAR_TRANCHE = 5


@cache
def _tranches(langue: Langue) -> dict[str, list[str]]:
    """Pour chaque niveau, des mots répartis dans sa tranche de fréquence. Toujours les mêmes."""
    debut, tranches = 0, {}
    lemmes = list(_rangs(langue))
    # simplemma fabrique parfois une forme de base qui n'existe pas (« jamar ») : on ne garde
    # que celles qui apparaissent telles quelles dans la liste de fréquence.
    reels = set(top_n_list(langue, 30_000))
    for niveau, fin in MOTS_CONNUS.items():
        candidats = [m for m in lemmes[debut:fin] if m.isalpha() and len(m) > 2 and m in reels]
        pas = len(candidats) // MOTS_PAR_TRANCHE
        tranches[niveau] = [candidats[i * pas + pas // 2] for i in range(MOTS_PAR_TRANCHE)]
        debut = fin
    return tranches


def mots_du_test(langue: Langue) -> list[str]:
    tous = [m for mots_ in _tranches(langue).values() for m in mots_]
    return sorted(tous + MOTS_INVENTES[langue])


def niveau_estime(langue: Langue, connus: set[str]) -> str:
    """Dernière tranche acquise sans trou depuis A1, moins un niveau par mot inventé coché."""
    niveaux = list(MOTS_CONNUS)
    acquis = 0
    for mots_ in _tranches(langue).values():
        if len(connus & set(mots_)) < MOTS_PAR_TRANCHE - 1:
            break
        acquis += 1
    penalite = len(connus & set(MOTS_INVENTES[langue]))
    return niveaux[max(acquis - 1 - penalite, 0)]
