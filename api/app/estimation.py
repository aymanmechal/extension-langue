"""Test de vocabulaire (F08) : les mots proposés et l'estimation du niveau. Fonctions pures."""

import unicodedata

from app.linguistique import MOTS_CONNUS, Langue

# Choisis à la main dans chaque tranche de la règle unique du mot connu : des mots courants,
# sans nom propre ni mot transparent pour un francophone. Un test vérifie chaque tranche.
MOTS_REELS: dict[Langue, dict[str, list[str]]] = {
    "en": {
        "A1": ["health", "morning", "child", "price", "believe", "ready"],
        "A2": ["deep", "pain", "tomorrow", "river", "listen", "hurt"],
        "B1": ["lovely", "quiet", "struggle", "mouth", "bottle", "wear"],
        "B2": ["freeze", "cheat", "couch", "earn", "loud", "wrap"],
        "C1": ["spoon", "glance", "blanket", "refund", "thrill", "drift"],
    },
    "es": {
        "A1": ["feliz", "libro", "calle", "noche", "querer", "fuerte"],
        "A2": ["hambre", "vecino", "perro", "ayudar", "izquierda", "lengua"],
        "B1": ["crecer", "playa", "diente", "echar", "cárcel", "azúcar"],
        "B2": ["nube", "silla", "bebida", "borde", "huelga", "cobrar"],
        "C1": ["lápiz", "tregua", "gota", "olla", "soltar", "molestia"],
    },
}

# N'existent pas : les cocher montre qu'on coche plus que ce qu'on connaît.
MOTS_INVENTES: dict[Langue, list[str]] = {
    "en": ["brinkle", "dorvish", "plimsate", "gorrow", "tarnify", "framble"],
    "es": ["trolecer", "bancurio", "desfimar", "plosado", "carmendo", "vustable"],
}

SEUIL = 0.5  # Score corrigé à atteindre pour réussir une tranche.


def _sans_accent(mot: str) -> str:
    decompose = unicodedata.normalize("NFD", mot)
    return "".join(c for c in decompose if not unicodedata.combining(c))


def mots_du_test(langue: Langue) -> list[str]:
    """Dans l'ordre alphabétique, qui ne trahit pas les tranches."""
    tous = [m for tranche in MOTS_REELS[langue].values() for m in tranche] + MOTS_INVENTES[langue]
    return sorted(tous, key=_sans_accent)


def estimer(langue: Langue, coches: set[str]) -> tuple[str, int]:
    """Niveau proposé et nombre de mots inventés cochés. Voir la fiche F08 pour la règle."""
    inventes = len(coches & set(MOTS_INVENTES[langue]))
    f = inventes / len(MOTS_INVENTES[langue])
    niveau = "A1"  # Le test ne descend pas plus bas.
    for tranche in MOTS_CONNUS:
        mots = MOTS_REELS[langue][tranche]
        r = len(coches & set(mots)) / len(mots)
        score = (r - f) / (1 - f) if f < 1 else 0
        if score < SEUIL:
            break
        niveau = tranche
    return niveau, inventes
