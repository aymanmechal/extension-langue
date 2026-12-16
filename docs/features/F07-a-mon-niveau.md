# F07 : Lire un article à mon niveau

**Statut :** validée
**Priorité :** P2
**Dépend de :** F01, F03

## Objectif

L'utilisateur peut lire un article trop dur : il est réécrit dans la même langue avec des mots qu'il connaît, sans en changer le sens.

## Parcours utilisateur

1. Sur un article trop difficile, il clique sur « À mon niveau ».
2. Une vue de lecture affiche la version réécrite, avec le pourcentage de mots connus avant et après.
3. Il revient à l'article d'origine quand il veut.

## Règles métier

- La réécriture reste dans la langue de l'article et garde les faits, les noms et les chiffres.
- Claude reçoit le texte, le niveau et la liste des mots inconnus à remplacer. Les mots à apprendre sont gardés : les revoir aide à les retenir.
- Le pourcentage est calculé par l'API avec la règle unique du mot connu, jamais par Claude.
- La vue indique que le texte est réécrit par une IA et peut contenir des erreurs.
- Le texte complet ne part vers Claude que sur ce clic.

## Données touchées

Lecture seule. La réécriture n'est pas conservée.

## Interface

`POST /reecritures` reçoit `langue`, `titre` et `texte`, et renvoie `paragraphes`, `connus_avant` et `connus_apres`.

- Longueur maximale : 5 000 caractères. Au-delà, 422 avec un message qui le dit ; rien n'est envoyé à Claude. Raison : Chrome coupe une demande après 30 secondes, et réécrire un texte plus long prend plus de temps.
- Pourcentages : part des mots du texte (chaque occurrence compte) qui sont connus selon la règle unique, arrondie à l'entier. Un texte sans mot donne 422.
- Claude reçoit `niveau`, `texte` et `mots_inconnus` (formes de base, ni connues, ni à apprendre), et répond `{"paragraphes": [...]}`. Le titre ne part pas.
- Extension : bouton « À mon niveau » dans le popup. La réécriture s'ouvre dans un nouvel onglet de l'extension (`lecture/lecture.html`), avec le titre, les deux pourcentages, l'avertissement IA et un bouton « Revenir à l'article » qui ferme cet onglet. La page d'origine n'est jamais modifiée.

## Critères d'acceptation

- [x] CA1 : Étant donné un article, alors Claude reçoit le niveau et les mots inconnus, sans les mots à apprendre.
- [x] CA2 : Étant donné une réponse de Claude fixe, alors les deux pourcentages correspondent au calcul de l'API.
- [x] CA3 : Étant donné une réécriture affichée, quand je la ferme, alors la page d'origine est intacte.
- [x] CA4 : Étant donné une réponse de Claude coupée ou refusée, alors je reçois 502 et aucun texte partiel n'est affiché.

## Cas d'erreur

- Article trop long (plus de 5 000 caractères) : l'utilisateur est prévenu, et le texte n'est jamais coupé en silence.
- Niveau non choisi : 409, et le popup mène aux options.

## Hors périmètre

- Garder les images et la mise en page.
- Conserver ou partager les articles réécrits.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/routes/reecritures.py` | `POST /reecritures` : longueur, niveau, mots inconnus, pourcentages |
| `api/app/linguistique.py` | `part_connue` : pourcentage de mots connus d'un texte |
| `api/app/ia.py` | `reecrire` : demande à Claude, réponse `{"paragraphes": [...]}` |
| `api/app/main.py` | branche la route |
| `extension/fond/service-worker.js` | action `aMonNiveau` : lit la page, appelle l'API, ouvre la vue de lecture |
| `extension/popup/popup.html`, `popup.js` | bouton « À mon niveau » et messages d'erreur |
| `extension/lecture/lecture.html`, `lecture.js` | vue de lecture : titre, pourcentages, avertissement IA, retour |

**Tests :** `api/tests/test_f07_a_mon_niveau.py` (API), `api/tests/test_f07_lecture.py` (popup et vue de lecture dans Chromium)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : longueur maximale et interface choisies, fiche validée par délégation du propriétaire absent, à relire.
- 2026-12-16 : codée, à contrôler. Deux erreurs de mes tests navigateur corrigées avant tout contrôle : un pourcentage attendu mal calculé (88 au lieu de 90) et une attente de fermeture d'onglet qui manquait l'évènement.
