"""Estimation du niveau par un test de vocabulaire. Fonctions pures, sans appel à Claude.

Les mots de chaque tranche suivent les tranches de MOTS_CONNUS (linguistique.py) : un test
vérifie que chacun est à sa place. Les mots proches du français sont évités, car ils se devinent.
"""

from app.linguistique import MOTS_CONNUS, Langue

NIVEAUX = list(MOTS_CONNUS)  # A1 à C1, du plus facile au plus difficile.

MOTS: dict[Langue, dict[str, list[str]]] = {
    "en": {
        "A1": ["friend", "mother", "money", "street", "watch", "short"],
        "A2": ["spend", "truth", "floor", "river", "agree", "clean"],
        "B1": ["proud", "advice", "shape", "carry", "useful", "treat"],
        "B2": ["beneath", "fence", "nerve", "leather", "fever", "midnight"],
        "C1": ["greedy", "crawl", "sober", "frost", "spear", "peanut"],
    },
    "es": {
        "A1": ["hombre", "lugar", "amigo", "camino", "llegar", "palabra"],
        "A2": ["aprender", "escuchar", "domingo", "lunes", "lejos", "carne"],
        "B1": ["pierna", "menudo", "mirada", "primavera", "estrella", "preguntar"],
        "B2": ["soledad", "pedazo", "ladrón", "borde", "cuidar", "buque"],
        "C1": ["chaqueta", "hongo", "fingir", "envolver", "abono", "donar"],
    },
}

# Absents du dictionnaire : les cocher révèle des réponses trop optimistes.
INVENTES: dict[Langue, list[str]] = {
    "en": ["plimbet", "framsel", "drolpish", "sturnick", "gloffen"],
    "es": ["trulecer", "pandiro", "esmolfa", "garbuja", "lindrazo"],
}

SEUIL = 0.5  # Part de mots connus, après correction, pour valider une tranche.


def liste(langue: Langue) -> list[str]:
    """Tous les mots du test, dans l'ordre alphabétique : les tranches sont mêlées."""
    mots = [mot for tranche in MOTS[langue].values() for mot in tranche]
    return sorted(mots + INVENTES[langue])


def estimer(langue: Langue, connus: set[str]) -> tuple[str, int]:
    """Niveau proposé et nombre de mots inventés cochés."""
    inventes = len(connus & set(INVENTES[langue]))
    part_inventee = inventes / len(INVENTES[langue])
    niveau = NIVEAUX[0]
    for candidat in NIVEAUX:
        mots = MOTS[langue][candidat]
        part = sum(mot in connus for mot in mots) / len(mots)
        # Correction des réponses au hasard : celui qui coche tout n'obtient rien.
        corrigee = 0 if part_inventee == 1 else max(0, (part - part_inventee) / (1 - part_inventee))
        if corrigee < SEUIL:
            break  # Une tranche manquée arrête la suite : un trou n'est pas compensé.
        niveau = candidat
    return niveau, inventes
