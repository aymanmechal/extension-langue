# F13 : Mots acquis

**Statut :** validée (décision du propriétaire, 2026-12-17)
**Priorité :** P2
**Périmètre :** Apprentissage
**Dépend de :** F03, F04, F06, F09, F11

## Objectif

Demande du propriétaire, mot pour mot : « quand j'ai révisé et que "je savais" le mot, ou pendant un quiz si j'ai le bon mot, je veux qu'il soit retiré de la base et plus surligné. On considère que le mot est acquis, et je veux une stat genre le nombre de mots acquis grâce à Mot à mot. »

Un mot réussi une fois est **acquis** : il quitte « à apprendre », les révisions et le quiz, et il n'est plus surligné. Le tableau de bord compte les mots acquis grâce à Mot à mot. Cette règle remplace la répétition espacée de F06 pour les réussites.

## Parcours utilisateur

1. Dans le popup, l'utilisateur révise un mot et clique « Je savais ». Le mot est acquis : il n'est plus à réviser ni surligné.
2. Dans un quiz, il choisit la bonne réponse. À la fin de la partie, le mot est acquis.
3. Dans le tableau de bord, chaque langue affiche en tête « N mots acquis grâce à Mot à mot ». Le popup affiche une ligne courte avec le total, toutes langues confondues, dès qu'il y en a un.
4. S'il se trompe, rien ne change par rapport à F06 et F09 : le mot revient demain.
5. Il peut remettre un mot acquis « à apprendre » (tableau de bord ou bulle) : il redevient un mot à apprendre ordinaire et ne compte plus comme acquis.

## Règles métier

- Acquis = statut `connu` et `acquis_le` rempli (date et heure du passage). Le mot n'est pas supprimé physiquement : sinon la statistique serait impossible. L'historique des révisions est gardé.
- Une révision réussie (F06, « Je savais ») ou une bonne réponse au quiz (F09) rend le mot acquis, dans la même requête SQL que la révision, et dans la transaction existante de la révision ou de la partie (tout ou rien).
- Une révision ratée ou une mauvaise réponse : étape 0, le mot revient demain (inchangé).
- Un mot marqué « Je connais » par l'utilisateur lui-même n'est pas acquis : `acquis_le` reste NULL.
- Tout changement de statut par `PUT /mots` (bulle, tableau de bord) remet `acquis_le` à NULL dans la même requête. Remettre un mot acquis « à apprendre » le retire donc du compte.
- Statistique par langue : nombre de mots de l'utilisateur de la session avec `acquis_le` non NULL.

## Données touchées

- `mots_utilisateur` : nouvelle colonne `acquis_le timestamptz`, contrainte nommée `mots_utilisateur_acquis_si_connu` (`acquis_le` n'est rempli que si le statut est `connu`). Script : `db/maj/2026-12-17-acquis.sql`.
- Écritures dans `revisions` et `mots_utilisateur` : celles de F06 et F09, même transaction.

## Interface

- `POST /revisions` : réponse inchangée (`etape`, `prochaine_revision`). Après une réussite, `prochaine_revision` vaut `null` : le mot est acquis.
- `POST /quiz/{langue}/parties` : réponse inchangée.
- `GET /tableau` : chaque langue reçoit un champ `acquis` (entier).
- Tableau de bord : chiffre `acquis` en tête de chaque langue, libellé « Mots acquis grâce à Mot à mot ». Popup : ligne « N mots acquis grâce à Mot à mot », cachée à 0.

## Critères d'acceptation

- [ ] CA1 : Étant donné un mot à apprendre, quand je révise et je savais, alors il est `connu`, `acquis_le` est rempli, `prochaine_revision` est NULL, la réponse donne `prochaine_revision: null`, et il n'est plus proposé en révision.
- [ ] CA2 : Étant donné un mot à apprendre, quand je ne savais pas, alors il reste à apprendre, revient demain, et `acquis_le` reste NULL.
- [ ] CA3 : Étant donné une partie de quiz avec des bonnes et des mauvaises réponses, alors les mots bien répondus sont acquis et les autres restent à apprendre pour demain ; les mots acquis ne sortent plus dans le quiz.
- [ ] CA4 : Étant donné une erreur au milieu de la partie ou de la révision, alors aucun mot n'est acquis.
- [ ] CA5 : Étant donné un mot acquis, quand je le remets « à apprendre » par `PUT /mots`, alors `acquis_le` redevient NULL et il n'est plus compté.
- [ ] CA6 : Étant donné un mot marqué « connu » par l'utilisateur, alors il n'est pas compté comme acquis.
- [ ] CA7 : `GET /tableau` donne `acquis` par langue, sans rien compter d'un autre utilisateur.
- [ ] CA8 : PostgreSQL refuse un `acquis_le` rempli sur un mot à apprendre (`mots_utilisateur_acquis_si_connu`).
- [ ] CA9 : Un mot acquis n'est plus surligné (il n'est plus dans les mots à apprendre de la page).
- [ ] CA10 : Dans Chromium, après « Je savais », le popup affiche « 1 mot acquis grâce à Mot à mot », et le tableau de bord affiche 1 dans « Mots acquis grâce à Mot à mot ».

## Cas d'erreur

- Réviser ou jouer un mot déjà acquis : 404, comme un mot connu (F06, F09).
- Deux révisions simultanées du même mot (popup et quiz ouverts en même temps) : la première compte, la seconde reçoit 404 comme pour un mot déjà acquis. Avant le correctif : deux réussites écrivaient deux lignes de `revisions` et avançaient l'étape de 2 ; une réussite puis un échec violaient `mots_utilisateur_revision_si_a_apprendre` et donnaient 500. Cause : dans `revisions.noter`, l'INSERT passe avant le verrou de l'UPDATE, et l'UPDATE ne vérifie pas le statut. Tests : `api/tests/test_f13_revisions_simultanees.py`.

## Hors périmètre

- Répétition espacée pour les réussites (supprimée par la décision du propriétaire).
- Historique daté des acquisitions (graphique).

## Carte du code

| Fichier | Rôle |
|---|---|
| `db/init.sql` | colonne `acquis_le`, contrainte `mots_utilisateur_acquis_si_connu` |
| `db/maj/2026-12-17-acquis.sql` | même changement pour une base existante |
| `api/app/depots/revisions.py` | `noter` : réussie, le mot devient acquis ; ratée, étape 0 et retour demain (un seul `UPDATE`) |
| `api/app/routes/revisions.py` | `prochaine_revision` peut valoir `null` (mot acquis) |
| `api/app/routes/quiz.py` | docstring : une bonne réponse rend le mot acquis (même `noter`, même transaction) |
| `api/app/depots/mots.py` | `enregistrer` remet `acquis_le` à NULL à chaque changement de statut |
| `api/app/depots/tableau.py`, `api/app/routes/tableau.py` | compte et renvoie `acquis` par langue |
| `extension/tableau/tableau.js`, `tableau.css` | chiffre « Mots acquis grâce à Mot à mot » en tête de chaque langue, sur toute la largeur |
| `extension/popup/popup.html`, `popup.js` | ligne `#acquis` : total des mots acquis, cachée à 0, rechargée après « Je savais » |

**Tests :** `api/tests/test_f13_acquis.py` (API et base), `api/tests/test_f13_acquis_page.py` (popup et tableau de bord dans Chromium)

## Journal

- 2026-12-17 : fiche créée et validée (décision du propriétaire, 13 h 18).
- 2026-12-17 : décision du propriétaire : un mot réussi une fois (révision ou quiz) est acquis, ce qui remplace la répétition espacée de F06 pour les réussites. Tests adaptés dans un commit séparé « décision du propriétaire », seulement sur les assertions devenues fausses : `test_f06_reviser.py::test_ca2_je_savais_avance_d_une_etape`, `test_f09_quiz.py::test_ca5_…` et `test_ca6_record_puis_pas_record` (les mots réussis à la première partie ne peuvent plus être rejoués), `test_f11_tableau.py::test_ca2_…` et `test_ca3_…` (nouveau champ `acquis` dans les réponses comparées en entier).
- 2026-12-17 : codée, à contrôler. Suite : 354 passés, 1 échec hors F13 (`test_f11_tableau_page.py::test_ca10_budget_cache_si_la_route_repond_404` attend un 404 de `GET /claude/compte`, route ajoutée par F10 sur cette branche) ; lint OK. Le test `test_f09_quiz.py::test_ca6_le_meilleur_score_est_propre_a_la_langue` a aussi été adapté (commit « décision du propriétaire » séparé) ; deux fichiers de tests reformatés par `ruff format`, sans changement d'assertion.
- 2026-12-18 : point non bloquant du contrôle (« course entre deux révisions simultanées ») ajouté aux cas d'erreur. Rapports du vérificateur introuvables sur ce poste ; détail reconstruit par lecture du code (lot 4 du PLAN). Tests de régression écrits, rouges, à valider avant le correctif : faire l'UPDATE d'abord, avec `AND statut = 'a_apprendre'`, puis l'INSERT.
