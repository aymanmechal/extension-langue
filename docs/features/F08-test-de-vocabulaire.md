# F08 : Test de vocabulaire intégré

**Statut :** validée
**Priorité :** P3
**Dépend de :** F01

## Objectif

L'utilisateur qui ignore son niveau l'obtient sans quitter l'extension. Les liens de F01 répondent déjà au besoin en attendant.

## Parcours utilisateur

1. Depuis les options, il lance le test d'une langue.
2. Il coche les mots qu'il connaît dans une courte liste.
3. L'extension propose un niveau, qu'il accepte ou change.

## Règles métier

- Les mots viennent de chaque tranche de fréquence, de A1 à C1.
- Quelques mots inventés repèrent les réponses trop optimistes.
- Le résultat est une estimation, présentée comme telle.

## Données touchées

`niveaux`, seulement si l'utilisateur accepte la proposition.

## Interface

- `GET /tests-vocabulaire/{langue}` renvoie `{"mots": [...]}` : 5 mots par tranche de fréquence (A1 : rangs 0 à 499, A2 : 500 à 999, B1 : 1 000 à 1 999, B2 : 2 000 à 3 999, C1 : 4 000 à 7 999, les seuils de la règle du mot connu), plus 3 mots inventés, triés par ordre alphabétique. La liste est fixe : la même à chaque fois.
- `POST /tests-vocabulaire/{langue}` reçoit `{"connus": [...]}` et renvoie `{"niveau": ...}`. Rien n'est écrit : accepter passe par `PUT /niveaux/{langue}` (F01).
- Calcul : une tranche est acquise si au moins 4 de ses 5 mots sont cochés. Le niveau est la dernière tranche acquise sans trou depuis A1, ou A1 si aucune. Chaque mot inventé coché retire un niveau, sans descendre sous A1. Un mot hors du test est ignoré.
- Options : sous chaque langue, un bouton « Faire le test », une case par mot, « Voir mon niveau », puis « Niveau estimé : B1 », avec « Choisir ce niveau » et « Garder mon niveau ».

## Critères d'acceptation

- [x] CA1 : Étant donné uniquement les mots des tranches A1 à B1 cochés, alors le niveau proposé est B1.
- [x] CA2 : Étant donné un niveau proposé et refusé, alors le niveau enregistré ne change pas.

## Cas d'erreur

- Test abandonné : rien n'est enregistré.

## Hors périmètre

- Grammaire et compréhension orale.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/linguistique.py` | `mots_du_test` et `niveau_estime` : mots par tranche, mots inventés, calcul du niveau |
| `api/app/routes/tests_vocabulaire.py` | `GET` et `POST /tests-vocabulaire/{langue}`, sans écriture |
| `api/app/main.py` | branche la route |
| `extension/fond/service-worker.js` | actions `testVocabulaire` et `estimerNiveau` |
| `extension/options/options.js` | test sous chaque langue, proposition acceptée ou refusée |

**Tests :** `api/tests/test_f08_test_de_vocabulaire.py` (API), `api/tests/test_f08_options.py` (options dans Chromium), `api/tests/test_f08_regressions.py` (défauts du contrôle)

**Limite connue :** les mots sont tirés des listes de fréquence sans tri manuel, d'où quelques noms propres (« beatles », « canadá ») et des graphies sans accent (« tambien »). Seules les formes de base présentes telles quelles dans la liste de fréquence sont gardées.

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : interface choisie, la plus simple : liste fixe calculée par l'API à partir des fréquences déjà utilisées. Fiche validée par délégation du propriétaire absent, à relire.
- 2026-12-16 : codée, à contrôler.
- 2026-12-16 : contrôle KO, des formes de base inventées par simplemma (« jamar », « vivar ») empêchaient d'atteindre B1 en espagnol. Corrigé : seuls les mots présents dans la liste de fréquence sont gardés. Test de régression ajouté.
