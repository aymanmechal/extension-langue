# F11 : Tableau de bord

**Statut :** validée (décision du propriétaire, 2026-12-17)
**Priorité :** P2
**Périmètre :** Apprentissage
**Dépend de :** F01, F03, F06, F08, F09

## Objectif

Une page complète de l'extension réunit tout ce que l'utilisateur a appris : ses chiffres par langue, la liste de ses mots à trier, et des raccourcis vers la révision, le quiz, le test de vocabulaire et les réglages. Toute l'extension passe en thème sombre, choix du propriétaire.

## Parcours utilisateur

1. Dans le popup, l'utilisateur clique sur « Tableau de bord ». La page s'ouvre dans un nouvel onglet.
2. En haut, une vue d'ensemble par langue : niveau, mots à apprendre, mots connus, mots à réviser aujourd'hui, meilleur score au quiz, et la progression de la semaine (révisions faites et part de réussite).
3. Sous chaque langue : « Réviser » (ouvre le popup, où vit la révision) et « Jouer » (ouvre le quiz de cette langue).
4. « Mes mots » : une liste avec recherche, filtre par langue et par statut. Chaque mot montre sa traduction et sa phrase d'origine. Boutons « Je le connais », « À apprendre » et « Retirer ».
5. « Tests et niveau » : lien vers le test de vocabulaire et les niveaux (page des options). « Réglages » : lien vers les options.
6. Une carte « Budget Claude » s'affiche seulement si l'API la fournit.

## Règles métier

- Les chiffres viennent de l'API, filtrés sur l'utilisateur de la session.
- « À réviser aujourd'hui » : mots `a_apprendre` dont `prochaine_revision` est aujourd'hui ou passée, même règle que F06.
- Progression de la semaine : nombre de révisions des 7 derniers jours (révisions F06 et réponses au quiz F09), et pourcentage réussi, arrondi à l'entier. Sans révision : 0 et pas de pourcentage.
- Meilleur score : le plus haut score de quiz dans la langue, ou rien sans partie.
- Changer le statut d'un mot réutilise `PUT /mots` (F03) : passer à « connu » ou à « à apprendre » remet l'avancement à zéro. « À apprendre » exige une traduction : sans traduction, le bouton n'est pas proposé.
- Retirer un mot réutilise `DELETE /mots/{id}` (F03).
- La carte « Budget Claude » appelle `GET /claude/compte` (route d'une autre fonctionnalité) : affichée si la réponse est 200, cachée sinon (404 tant que la route n'existe pas).
- Thème sombre par défaut : `data-theme="dark"` sur toutes les pages de l'extension (popup, options, quiz, tableau de bord). La vue de lecture (F07) est refaite par une autre branche et n'est pas touchée ici. Les jetons sombres de `commun.css` viennent de la DA.
- Tout texte venu de l'API (mot, traduction, phrase) s'affiche avec `textContent`.

## Données touchées

- Lecture seule pour `GET /tableau` : `niveaux`, `mots_utilisateur`, `mots`, `parties`, `revisions`. Une requête par bloc (niveaux, mots, parties, révisions). Aucun changement de schéma.
- Écritures : celles de `PUT /mots` et `DELETE /mots/{id}`, déjà décrites en F03.

## Interface

`GET /tableau`, réponse 200 :

```json
{
  "langues": {
    "en": {"niveau": "B1", "a_apprendre": 12, "connus": 30, "a_reviser": 3,
           "meilleur_score": 70, "revisions_semaine": 20, "reussite_semaine": 75},
    "es": {"niveau": null, "a_apprendre": 0, "connus": 0, "a_reviser": 0,
           "meilleur_score": null, "revisions_semaine": 0, "reussite_semaine": null}
  }
}
```

Toutes les langues gérées sont présentes. Codes : 401 sans session.

Extension : bouton « Tableau de bord » dans le popup, qui ouvre `tableau/tableau.html` dans un onglet. Actions du service worker : `tableau`, `mots` (existante), `enregistrer` (existante), `supprimerMot`, `compteClaude`.

## Critères d'acceptation

- [ ] CA1 : Étant donné aucune session, quand je demande `GET /tableau`, alors j'ai 401.
- [ ] CA2 : Étant donné en anglais un niveau B1, 3 mots à apprendre dont 1 dû aujourd'hui, 2 mots connus, une partie à 70 et une à 40, et 4 révisions cette semaine dont 3 réussies, quand je demande le tableau, alors l'anglais vaut niveau B1, 3, 2, 1, 70, 4 et 75 %.
- [ ] CA3 : Étant donné un compte neuf, quand je demande le tableau, alors chaque langue est présente avec des zéros, sans niveau, sans meilleur score ni pourcentage.
- [ ] CA4 : Étant donné les mots d'un autre utilisateur, ses parties et ses révisions, quand je demande mon tableau, alors rien de lui n'est compté. Une révision de plus de 7 jours n'est pas comptée.
- [ ] CA5 : Étant donné un utilisateur connecté, quand il clique « Tableau de bord » dans le popup, alors la page s'ouvre dans un nouvel onglet avec ses chiffres justes.
- [ ] CA6 : Étant donné des mots en anglais et en espagnol, à apprendre et connus, quand je filtre par langue, par statut ou par recherche, alors seuls les mots correspondants restent, avec leur traduction et leur phrase.
- [ ] CA7 : Étant donné un mot à apprendre, quand je clique « Je le connais » puis « Retirer », alors son statut change puis il disparaît, dans la page et dans la base.
- [ ] CA8 : Étant donné une phrase qui contient du HTML, quand la liste s'affiche, alors ce HTML est affiché comme du texte.
- [ ] CA9 : Le popup, les options, le quiz et le tableau de bord sont en thème sombre (`data-theme="dark"`, fond `#1C1512`).
- [ ] CA10 : Étant donné que `GET /claude/compte` répond 404, quand le tableau s'affiche, alors la carte « Budget Claude » est cachée.

## Cas d'erreur

- API éteinte : message « Le serveur local ne répond pas… » et bouton « Réessayer ».
- Session expirée : message qui invite à se connecter dans le popup.
- Mot déjà retiré ailleurs (404) : il disparaît de la liste.

## Hors périmètre

- Graphiques et historique jour par jour.
- Révision directement dans la page : elle reste dans le popup.
- Le contenu de la carte « Budget Claude » au-delà de l'affichage des champs reçus.
- Thème clair au choix : le sombre est imposé.

## Carte du code

| Fichier | Rôle |
|---|---|
| `api/app/routes/tableau.py` | `GET /tableau` : chiffres par langue, pourcentage de réussite de la semaine |
| `api/app/depots/tableau.py` | SQL en lecture seule, une requête par bloc, filtrée sur l'utilisateur |
| `api/app/main.py` | enregistre la route |
| `extension/tableau/tableau.html` | page : sommaire latéral, résumé du jour, vue d'ensemble, mes mots, niveaux, emplacement « Budget Claude » |
| `extension/tableau/tableau.js` | chargement par le service worker, cartes par langue (répartition, jauge de la semaine), filtres avec compteurs, tri, « Afficher plus », sommaire qui suit la section visible, changement de statut, retrait, carte budget |
| `extension/tableau/tableau.css` | mise en page, avec les jetons de `commun.css` |
| `extension/commun.css` | barre commune `.barre` et menu `.pages` (tableau de bord, quiz, options) |
| `extension/quiz/quiz.html`, `options/options.html` | même menu en haut de page |
| `extension/fond/service-worker.js` | actions `tableau`, `supprimerMot`, `compteClaude` |
| `extension/popup/popup.html`, `popup.js` | bouton « Tableau de bord », qui ouvre la page dans un onglet |
| `extension/popup/popup.html`, `options/options.html`, `quiz/quiz.html` | `data-theme="dark"` |
| `extension/page/bulle.js` | bulle en sombre : `color-scheme: dark` sur l'hôte |

**Tests :** `api/tests/test_f11_tableau.py`, `api/tests/test_f11_tableau_page.py`, `api/tests/test_f11_controle.py` (régression trouvée à l'essai réel)

## Journal

- 2026-12-17 : thème sombre imposé par le propriétaire sur toutes les pages de l'extension.
- 2026-12-17 : statistiques en lecture seule, calculées par une requête par bloc, sans nouvelle table.
- 2026-12-17, 13 h 15 : essai réel du propriétaire, « aucun mot » alors que 10 mots étaient enregistrés (l'API lancée n'avait pas encore `/tableau`). La page attendait les chiffres pour charger les mots : les trois blocs se chargent maintenant indépendamment. Test de régression commité avant le correctif.
- 2026-12-17 : décision du propriétaire (F13) : `GET /tableau` reçoit un champ `acquis` par langue. Dans un commit séparé « décision du propriétaire », `test_ca2_…` et `test_ca3_…` de `test_f11_tableau.py` attendent `"acquis": 0` dans la réponse comparée en entier. Voir [F13](F13-mots-acquis.md).
- 2026-12-17, 13 h 25 : à la fusion avec F10, `test_ca10_budget_cache_si_la_route_repond_404` échouait : la route existe désormais et la carte affichait « 0.00 $ dépensés sur 0.00 $ » sans budget fixé. Correctif dans le code, test inchangé : la carte est cachée sans réponse ou sans budget, comme la barre du popup (`budget.js`).
- 2026-12-17, après-midi : refonte visuelle demandée par le propriétaire, sans changer le comportement ni les données. Menu commun (Tableau de bord, Quiz, Test de vocabulaire, Réglages) sur le tableau de bord, le quiz et les options ; sommaire latéral ; résumé du jour avec « Réviser maintenant » ; cartes par langue avec barre de répartition et jauge de réussite ; tri, compteurs dans les filtres et « Afficher plus » par 40 mots. Les filtres restent des menus déroulants et les liens « Test de vocabulaire » et « Réglages » restent uniques, comme les tests l'exigent. Pas de tri « récent » : `GET /mots` ne renvoie pas de date. Rendu vérifié dans Chrome avec des données factices ; tests non relancés (Docker absent sur ce poste).
