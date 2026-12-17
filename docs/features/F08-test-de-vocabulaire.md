# F08 : Test de vocabulaire intégré

**Statut :** validée
**Priorité :** P3
**Dépend de :** F01

## Objectif

L'utilisateur qui ignore son niveau l'obtient sans quitter l'extension. Les liens de F01 répondent déjà au besoin en attendant.

## Parcours utilisateur

1. Depuis les options, il lance le test d'une langue.
2. Il coche les mots qu'il connaît dans une courte liste.
3. L'extension propose un niveau, qu'il accepte ou garde le sien.

## Règles métier

- Le test compte 36 mots : 6 mots de chaque tranche de fréquence, de A1 à C1, et 6 mots inventés. Les tranches sont celles de la règle unique du mot connu (`docs/architecture.md`) : un mot de la tranche B1 est parmi les 1 000 à 2 000 mots les plus fréquents.
- Les mots réels sont choisis à la main : des noms, verbes et adjectifs courants, sans nom propre ni mot transparent pour un francophone. Les mots inventés n'existent pas dans la langue.
- Les mots sont présentés dans l'ordre alphabétique, pour ne pas trahir leur tranche.
- Les mots inventés repèrent les réponses trop optimistes. Si `f` est la part des mots inventés cochés et `r` la part des mots cochés dans une tranche, le score corrigé de la tranche vaut `(r - f) / (1 - f)`, et 0 si `f` vaut 1.
- Une tranche est réussie si son score corrigé atteint 0,5. Le niveau proposé est la dernière tranche réussie en partant de A1, sans trou. Si aucune tranche n'est réussie, le niveau proposé est A1 : le test ne descend pas plus bas.
- Le résultat est une estimation, présentée comme telle.
- Le calcul est fait par l'API, jamais par l'extension.

## Données touchées

Le test et l'estimation ne lisent ni n'écrivent rien en base. `niveaux` n'est écrit que si l'utilisateur accepte la proposition, par la route de F01 (`PUT /niveaux/{langue}`).

## Interface

- `GET /tests-vocabulaire/{langue}` renvoie `{"mots": [...]}` : les 36 mots, sans leur tranche.
- `POST /tests-vocabulaire/{langue}` reçoit `{"coches": [...]}` et renvoie `{"niveau": "B1", "inventes_coches": 0}`. N'écrit rien. Un mot qui ne fait pas partie du test donne 422. Une langue non gérée donne 422. Sans session : 401.
- Options : dans chaque langue, un bouton « Faire le test de vocabulaire ». Il affiche les mots à cocher, avec « Voir mon niveau » et « Annuler ». Le résultat dit « Niveau estimé : B1 », précise que c'est une estimation et signale les mots inventés cochés. Deux boutons : « Choisir B1 » enregistre le niveau, « Garder mon niveau » ferme le test sans rien changer.

## Critères d'acceptation

- [ ] CA1 : Étant donné uniquement les mots des tranches A1 à B1 cochés, alors le niveau proposé est B1.
- [ ] CA2 : Étant donné un niveau proposé et refusé, alors le niveau enregistré ne change pas.
- [ ] CA3 : Étant donné tous les mots cochés, mots inventés compris, alors le niveau proposé est A1.
- [ ] CA4 : Étant donné un niveau proposé et accepté, alors il est enregistré pour cette langue.
- [ ] CA5 : Étant donné la liste du test, alors chaque mot réel est bien dans sa tranche selon la règle unique, et chaque mot inventé est inconnu.

## Cas d'erreur

- Test abandonné (« Annuler » ou page fermée) : rien n'est enregistré.
- Mot inconnu du test envoyé à l'estimation : 422.
- Session expirée : les options demandent de se reconnecter.

## Hors périmètre

- Grammaire et compréhension orale.
- Un test différent à chaque passage.
- Garder l'historique des tests.

## Carte du code

| Fichier | Rôle |
|---|---|
| `api/app/estimation.py` | Les 36 mots du test (6 par tranche, 6 inventés) et le calcul du niveau proposé |
| `api/app/routes/tests_vocabulaire.py` | `GET` et `POST /tests-vocabulaire/{langue}` : la liste, puis l'estimation, sans rien écrire |
| `api/app/main.py` | Branche la route |
| `extension/fond/service-worker.js` | Actions `testVocabulaire` et `estimerNiveau` |
| `extension/options/options.js` | Bouton « Faire le test de vocabulaire », cases à cocher, proposition, « Choisir » ou « Garder mon niveau » |
| `extension/options/options.css` | Grille des mots, résultat, avertissement des mots inventés ; cinq niveaux sur une ligne |

**Tests :** `api/tests/test_f08_test_de_vocabulaire.py` (API), `api/tests/test_f08_options.py` (page des options dans Chromium)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : interface, règle de calcul et listes de mots fixées, fiche validée par délégation du propriétaire absent (« fais tout sans moi »), à relire.
- 2026-12-16 : codée. 14 tests d'API et 4 tests dans Chromium passent. À contrôler.
