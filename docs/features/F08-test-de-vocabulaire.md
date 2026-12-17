# F08 : Test de vocabulaire intégré

**Statut :** validée (par délégation du propriétaire, 2026-12-17)
**Priorité :** P3
**Dépend de :** F01

## Objectif

L'utilisateur qui ignore son niveau l'obtient sans quitter l'extension. Les liens de F01 répondent déjà au besoin en attendant.

## Parcours utilisateur

1. Depuis les options, il lance le test d'une langue.
2. Il coche les mots qu'il connaît dans une liste de 35 mots, puis clique sur « Voir mon niveau ».
3. L'extension propose un niveau, présenté comme une estimation. Il clique sur « Choisir ce niveau » ou « Garder mon niveau ».

## Règles métier

- 6 mots par tranche de fréquence, de A1 à C1, avec les tranches de la règle unique du mot connu (`docs/architecture.md`). Les mots proches du français sont évités, car ils se devinent.
- 5 mots inventés repèrent les réponses trop optimistes. La part de mots inventés cochés `f` corrige la part de mots connus de chaque tranche `p` : `(p - f) / (1 - f)`, au moins 0.
- Le niveau proposé est la dernière tranche d'une suite sans trou depuis A1 où au moins la moitié des mots sont connus, après correction. Si A1 n'atteint pas la moitié, A1 est proposé.
- La liste est fixe et dans l'ordre alphabétique, ce qui mêle les tranches. Elle vit dans l'API, seule à connaître la tranche de chaque mot.
- Le résultat est une estimation, présentée comme telle. Claude n'est pas appelé.

## Données touchées

`niveaux`, seulement si l'utilisateur accepte la proposition, par la route existante `PUT /niveaux/{langue}`. Le test lui-même n'écrit rien.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `GET /tests-vocabulaire/{langue}` | aucune | 200, `mots` : 35 mots dans l'ordre alphabétique | 401, 422 |
| `POST /tests-vocabulaire/{langue}` | `connus` : mots cochés | 200, `niveau`, `mots_inventes` (nombre de mots inventés cochés) | 401, 422 mot absent du test |

Options : un bouton « Faire le test » par langue, une liste de cases à cocher, « Voir mon niveau » et « Annuler ».

## Critères d'acceptation

- [ ] CA1 : Étant donné uniquement les mots des tranches A1 à B1 cochés, alors le niveau proposé est B1.
- [ ] CA2 : Étant donné un niveau proposé et refusé, alors le niveau enregistré ne change pas.
- [ ] CA3 : Étant donné un niveau proposé et accepté, alors il est enregistré et affiché comme niveau choisi.
- [ ] CA4 : Étant donné tous les mots cochés, y compris les mots inventés, alors le niveau proposé est A1 et le résultat signale les mots inventés.
- [ ] CA5 : Étant donné chaque mot réel du test, alors sa forme de base appartient à sa tranche de fréquence. Chaque mot inventé est absent de `wordfreq`.
- [ ] CA6 : Étant donné un test abandonné, alors rien n'est enregistré.

## Cas d'erreur

- Test abandonné : rien n'est enregistré.

## Hors périmètre

- Grammaire et compréhension orale.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/estimation.py` | 30 mots réels et 5 mots inventés par langue, calcul du niveau proposé |
| `api/app/routes/tests_vocabulaire.py` | `GET` et `POST /tests-vocabulaire/{langue}`, sans écriture |
| `api/app/main.py` | Déclare la route, message du champ `connus` |
| `extension/fond/service-worker.js` | Actions `testVocabulaire` et `proposerNiveau` |
| `extension/options/options.js`, `options.css` | Bouton du test, cases à cocher, proposition acceptée ou refusée |
| `docs/architecture.md` | Flux du test |
| `README.md` | Test de vocabulaire et mise à jour d'une base existante |

**Tests :** `api/tests/test_f08_test_de_vocabulaire.py` (API, liste des mots et options dans le navigateur)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-17 : le propriétaire, absent, a demandé de finir le projet : interface décidée et fiche validée par délégation, à relire. Choix : liste fixe de 35 mots, correction par les mots inventés, suite de tranches sans trou. Ajouts : CA3 à CA6.
- 2026-12-17 : tests écrits avant le code, puis code.
- 2026-12-17 : contrôle KO, des mots se devinaient depuis le français (amigo, aprender, lunes, soledad, money, river…). Remplacés par des mots de la même tranche, sans parenté visible.
