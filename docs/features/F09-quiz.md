# F09 : Quiz

**Statut :** validée (par délégation du propriétaire, 2026-12-17)
**Priorité :** P2
**Périmètre :** Apprentissage
**Dépend de :** F03, F06

## Objectif

L'utilisateur joue avec ses propres mots à apprendre : une partie courte, rapide et notée, qui compte aussi comme une révision. C'est la partie ludique demandée par le propriétaire (« des quiz avec les mots que je ne connais pas enregistrés »), plus riche qu'une simple carte : trois façons de retrouver un mot, dont l'écoute.

## Parcours utilisateur

1. Dans le popup, l'utilisateur clique sur « Jouer ». S'il a des mots à apprendre dans les deux langues, il choisit « Jouer en anglais » ou « Jouer en espagnol ».
2. Le quiz s'ouvre dans un onglet. Une barre montre l'avancement, avec le score et la série en cours.
3. Pour chaque question, il choisit une réponse parmi 4. Le retour est immédiat : le bon choix en vert, le mauvais en rouge, la bonne réponse écrite. Il passe à la suite avec « Suivant ».
4. À la fin, il voit son score, son meilleur score dans cette langue (« Nouveau record ! » s'il le bat) et la liste des mots ratés avec leur traduction. « Rejouer » lance une nouvelle partie.

## Règles métier

- Une partie se joue dans une langue, avec les mots `a_apprendre` de l'utilisateur dans cette langue.
- Il faut au moins 4 mots à apprendre aux traductions différentes, sinon : « Enregistre au moins 4 mots pour jouer. »
- Une partie compte jusqu'à 10 questions, un mot au plus une fois. Les mots dus en révision passent d'abord (les plus en retard d'abord), puis les autres au hasard. L'ordre des questions est mélangé.
- Trois types de questions, répartis à tour de rôle puis mélangés, donc les trois sont présents dans chaque partie :
  - `traduction` : le mot et sa phrase sont affichés, on choisit la traduction. Consigne « Quelle est la traduction ? » ;
  - `mot` : la traduction est affichée, on choisit le mot. Consigne « Quel est le mot ? » ;
  - `ecoute` : le mot est prononcé mais pas écrit, on choisit la traduction. Consigne « Écoute : quelle est la traduction ? ».
- Les 3 mauvais choix viennent des autres mots à apprendre de l'utilisateur dans la langue. Les 4 choix sont différents et mélangés.
- Prononciation : synthèse vocale du navigateur (`speechSynthesis`), voix `en-US` ou `es-ES`, sans bibliothèque. Un bouton « Écouter » est présent sur chaque question ; la question `ecoute` est prononcée dès qu'elle s'affiche. Sur une question `mot`, le bouton n'apparaît qu'après la réponse, sinon il la donnerait.
- Après la réponse, la page montre le mot, sa phrase et le bouton « Écouter », quel que soit le type. Les touches 1 à 4 choisissent une réponse.
- Barème : une bonne réponse vaut 10 points, plus 5 points par bonne réponse d'affilée déjà obtenue juste avant elle (la série), bonus plafonné à 20. Donc 10, 15, 20, 25, 30, 30… Une erreur rapporte 0 et remet la série à 0. Une question vaut donc 30 points au plus.
- Le score enregistré est calculé par l'API à partir des réponses, dans l'ordre reçu : le client ne peut pas envoyer un score inventé. L'extension calcule le même score pour l'afficher en direct, avec le barème envoyé par l'API.
- Fin de partie : l'API enregistre la partie et applique à chaque mot la règle de révision de F06 (bonne réponse = « Je savais », mauvaise = « Je ne savais pas »), avec le même code.
- « Nouveau record ! » : le score dépasse le meilleur score précédent dans cette langue (0 s'il n'y en a pas). Une première partie à 0 point n'est pas un record.

## Données touchées

- Lecture : `mots_utilisateur`, `mots`, `parties`.
- Écriture en fin de partie, **dans une seule transaction** : une ligne de `parties`, puis pour chaque réponse une ligne de `revisions` et la mise à jour de `etape` et `prochaine_revision` dans `mots_utilisateur`, soit jusqu'à 21 écritures. Une partie enregistrée dont la moitié des mots n'aurait pas avancé, ou l'inverse, mentirait à l'utilisateur sur ses révisions et son record : tout réussit ensemble ou rien n'est gardé.
- Nouvelle table `parties` : voir `docs/donnees.md`. Script pour une base existante : `db/maj/2026-12-17-parties.sql`.

## Interface

`GET /quiz/{langue}` construit une partie. Réponse 200 :

```json
{
  "questions": [
    {"mot_id": 1, "type": "traduction", "lemme": "walnut", "traduction": "noix",
     "phrase": "A walnut here.", "choix": ["noix", "lanterne", "bouilloire", "écureuil"],
     "reponse": "noix"}
  ],
  "bareme": {"bonne": 10, "serie": 5, "bonus_max": 20},
  "meilleur_score": 70
}
```

`reponse` fait partie de `choix` : c'est un jeu, la réponse est envoyée pour le retour immédiat. Pour `mot`, `choix` et `reponse` sont des mots ; sinon des traductions. `meilleur_score` vaut `null` sans partie jouée. Codes : 401 sans session, 422 langue inconnue, 409 « Enregistre au moins 4 mots pour jouer. ».

`POST /quiz/{langue}/parties` reçoit `{"reponses": [{"mot_id": 1, "reussie": true}, …]}`, de 1 à 10 réponses, dans l'ordre joué, sans mot en double. Réponse 201 : `{"score": 70, "meilleur_score": 70, "record": true}`. Codes : 401, 422 (liste vide, trop longue, mot en double, langue inconnue), 404 si un mot n'est pas un mot à apprendre de l'utilisateur dans cette langue (rien n'est écrit).

Extension : bouton « Jouer » dans le popup, sous la révision (deux boutons « Jouer en anglais » et « Jouer en espagnol » si l'utilisateur a des mots à apprendre dans les deux langues). Il ouvre `quiz/quiz.html?langue=xx` dans un onglet. Tout passe par le service worker (actions `quiz` et `finirQuiz`). Textes affichés avec `textContent`.

## Critères d'acceptation

- [ ] CA1 : Étant donné 12 mots à apprendre en anglais, quand je demande un quiz, alors j'ai 10 questions sur 10 mots différents, chacune avec 4 choix différents dont la bonne réponse, et les trois types sont présents.
- [ ] CA2 : Étant donné 12 mots dont 2 dus en révision et 10 prévus plus tard, quand je demande un quiz, alors les 2 mots dus en font partie.
- [ ] CA3 : Étant donné seulement 3 mots à apprendre (ou des mots seulement en espagnol), quand je demande un quiz en anglais, alors je reçois 409 et « Enregistre au moins 4 mots pour jouer. ».
- [ ] CA4 : Étant donné des mots d'un autre utilisateur ou marqués connus, alors ils n'apparaissent jamais, ni en question ni en mauvais choix.
- [ ] CA5 : Étant donné les réponses juste, juste, fausse, juste, quand je termine la partie, alors le score vaut 10 + 15 + 0 + 10 = 35, la partie est enregistrée, et chaque mot suit la règle de F06 (étape + 1 si juste, étape 0 et demain si faux), avec une ligne de `revisions` par réponse.
- [ ] CA6 : Étant donné un meilleur score de 35, quand je fais 70, alors « record » est vrai et le meilleur score devient 70 ; quand je fais ensuite 0, « record » est faux et le meilleur score reste 70. Le meilleur score est propre à la langue, et une série de 10 bonnes réponses vaut 250 (bonus plafonné).
- [ ] CA7 : Étant donné une erreur provoquée après l'écriture de la partie, alors ni la partie, ni l'historique des révisions, ni les étapes ne changent.
- [ ] CA8 : Étant donné le mot d'un autre utilisateur (ou d'une autre langue) dans les réponses, alors je reçois 404 et rien n'est écrit.
- [ ] CA9 : En SQL direct, PostgreSQL refuse un score négatif ou supérieur à 30 × nb_questions (`parties_score_ck`), un nombre de questions hors de 1 à 10 (`parties_nb_questions_ck`) et une partie d'un utilisateur inexistant (`parties_utilisateur_fk`).
- [ ] CA10 : Dans Chromium, depuis le popup, « Jouer » ouvre le quiz ; en répondant juste à tout, l'écran final montre le score, « Nouveau record ! », et la base contient la partie.
- [ ] CA11 : Dans Chromium, une mauvaise réponse montre la bonne réponse, remet la série à zéro, et le mot raté apparaît à la fin. Le texte des mots n'est jamais interprété comme du HTML.

## Cas d'erreur

- Moins de 4 mots : la page du quiz affiche le message et rien d'autre.
- Le serveur ne répond pas en fin de partie : la page affiche l'erreur et un bouton « Réessayer » qui renvoie les mêmes réponses.
- Un mot retiré pendant la partie : 404 à la fin, la partie n'est pas enregistrée, la page affiche le message.
- Réponses invalides (aucune, plus de 10, un mot deux fois, corps absent) : 422 « Il faut de 1 à 10 réponses, chaque mot une seule fois. » ; `reussie` manquante ou non booléenne : « La réponse doit valoir vrai ou faux. ». La page ne propose pas « Réessayer » sur un 422, car renvoyer les mêmes réponses redonnerait la même erreur. Avant : « La demande est invalide. » seulement, et « Réessayer » en boucle. Tests : `api/tests/test_messages_422.py`.

## Hors périmètre

- Prononciation enregistrée par un humain, reconnaissance de la voix de l'utilisateur.
- Classement entre utilisateurs, minuteur.
- Questions sur les mots connus.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `db/init.sql` | table `parties`, contraintes `parties_score_ck`, `parties_nb_questions_ck`, `parties_utilisateur_fk`, index `parties_utilisateur_langue_idx` |
| `db/maj/2026-12-17-parties.sql` | ajoute `parties` à une base existante, sans effacer les données |
| `api/app/quiz.py` | fonctions pures : choix des mots, types, mauvais choix, barème et score |
| `api/app/depots/quiz.py` | SQL : mots à apprendre d'une langue, vérification des mots, meilleur score, écriture de la partie |
| `api/app/routes/quiz.py` | `GET /quiz/{langue}` et `POST /quiz/{langue}/parties` (une transaction, réutilise `depots/revisions.noter`) |
| `api/app/main.py` | branche la route |
| `extension/fond/service-worker.js` | actions `mots`, `quiz` et `finirQuiz` |
| `extension/popup/popup.html`, `popup.js`, `popup.css` | bouton « Jouer », ou un bouton par langue, qui ouvre le quiz dans un onglet |
| `extension/quiz/quiz.html`, `quiz.js`, `quiz.css` | page du quiz : questions, retour immédiat, série, barre, écran final |
| `extension/langues.js` | voix de synthèse par langue (`voix`) |
| `db/demo/contraintes.sql` | démo 7 : PostgreSQL refuse une partie au score impossible |

**Tests :** `api/tests/test_f09_quiz.py` (API et base), `api/tests/test_f09_quiz_page.py` (popup et page du quiz dans Chromium)

## Journal

- 2026-12-17 : fiche créée et validée par délégation du propriétaire (oral le jour même), à relire.
- 2026-12-17 : décision : le score est recalculé par l'API à partir des réponses ordonnées au lieu d'être reçu du client. Une seule source du barème (l'API), pas de triche possible, et `parties_score_ck` reste une garde de dernier niveau.
- 2026-12-17 : décision : plafond de `parties_score_ck` à 30 × nb_questions (30 = maximum d'une question), plus simple en SQL que le maximum exact d'une série complète, et toujours vrai.
- 2026-12-17 : décision : 409 quand il manque des mots, comme une demande impossible dans l'état actuel du compte.
- 2026-12-17 : décision : le popup sait dans quelles langues il y a des mots par `GET /mots?langue=` (F03), sans nouvelle route.
- 2026-12-17 : test corrigé avec l'accord du parent (délégation du propriétaire) : dans `question` de `api/tests/test_f09_quiz_page.py`, Playwright appelait avec `null` l'expression `"speechSynthesis.speak = (u) => {…}"`, car elle vaut une fonction. Diff exact : `"speechSynthesis.speak = (u) => { window.dits = [...(window.dits ?? []), u.text]; }"` devient `"() => { speechSynthesis.speak = (u) => { window.dits = [...(window.dits ?? []), u.text]; }; }"`. Même faux `speak`, aucune assertion ni valeur attendue changée.
- 2026-12-17 : codée, à contrôler. Le bouton « Écouter » n'apparaît qu'après la réponse sur une question `mot` (sinon il donnerait la réponse).
- 2026-12-17 : décision du propriétaire (F13, 13 h 18) : une bonne réponse rend le mot acquis (`connu`, `acquis_le`), il ne se rejoue plus. Adapté dans un commit séparé « décision du propriétaire » : `test_ca5_…` attend `prochaine_revision` nulle pour les bonnes réponses ; `test_ca6_record_puis_pas_record` joue chaque partie sur des mots encore à apprendre (les mots réussis à la première partie donneraient 404), mêmes scores attendus ; `test_ca6_le_meilleur_score_est_propre_a_la_langue` enregistre un 5e mot espagnol, car `perro`, acquis, ne laisse que 3 mots pour la partie suivante. Voir [F13](F13-mots-acquis.md).
- 2026-12-18 : point non bloquant des contrôles F12 et F13 (« messages des erreurs 422 ») ajouté aux cas d'erreur. Rapports du vérificateur introuvables sur ce poste ; détail reconstruit par lecture du code (lot 4 du PLAN). Tests de régression écrits, rouges, à valider avant le correctif (messages `reponses`, `mot_id` et `reussie` dans `MESSAGES` de `main.py`, pas de « Réessayer » sur un 422 dans `quiz.js`).
