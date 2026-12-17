# À relire par le propriétaire

Préparé par l'agent le 2026-12-18 (PLAN, lot 3). Pour chaque point : réponds « oui » ou corrige. Une réponse « non » demande une fiche ou un test modifié par une décision du propriétaire, dans un commit séparé.

## 1. Tests validés par délégation (F06 à F09)

Ces tests ont été validés par un agent pendant ton absence, avant le code. Ils passent tous.

| Fiche | Ce que les tests exigent | Fichiers |
|---|---|---|
| F06 Réviser | Seuls les mots dus sont proposés, le plus en retard d'abord, les deux langues mêlées. « Je ne savais pas » : étape 0, retour le lendemain. Une erreur après l'historique annule tout. Le mot d'un autre compte donne 404. « Je savais » rend le mot acquis depuis F13. | `test_f06_reviser.py`, `test_f06_popup.py` |
| F07 À mon niveau | Claude reçoit le niveau et les mots inconnus, jamais les mots à apprendre. Les pourcentages viennent de l'API. Réponse coupée ou refusée : 502, la page ne change pas. La réécriture remplace le texte dans la page, avec un bandeau pour revenir à l'original. | `test_f07_a_mon_niveau.py`, `test_f07_dans_la_page.py` |
| F08 Test de vocabulaire | 36 mots (voir point 2.3). Niveau proposé, enregistré seulement au clic sur « Choisir ». Tout coché, mots inventés compris : A1. | `test_f08_test_de_vocabulaire.py`, `test_f08_options.py` |
| F09 Quiz | 10 questions, 4 choix, trois types (traduction, mot, écoute). Les mots dus passent en premier. Moins de 4 mots : 409. Barème 10, 15, 20, 25 puis 30 points (série). Record par langue. Une erreur annule toute la partie. | `test_f09_quiz.py`, `test_f09_quiz_page.py` |

Un seul test de F09 a été retouché après coup, avec l'accord de l'agent parent : la façon d'installer un faux `speechSynthesis.speak` dans Playwright. Aucune assertion n'a changé (détail dans le journal de [F09](features/F09-quiz.md)).

## 2. Décisions prises par l'agent

1. **Haiku 5.5 dans `.env.example`** (`CLAUDE_MODELE=claude-haiku-5-5`). Environ 40 fois moins cher qu'Opus 5.5. Le code garde Opus 5.5 par défaut, car le test F02 `test_ca1_claude_recoit_le_mot_et_sa_phrase` l'exige. Haiku n'a jamais été essayé avec une vraie clé. `render.yaml` utilise aussi Haiku. *Si tu préfères Opus partout : vider `CLAUDE_MODELE` dans `.env` et `render.yaml`.*
2. **F07 : 5 000 caractères au plus.** Au-delà, refus clair (422), sans couper le texte et sans appeler Claude. Raison : Chrome coupe une demande après 30 secondes. Depuis F12, on peut réécrire une partie de l'article en la sélectionnant. *Autre choix possible : une limite plus haute, au risque de dépasser les 30 secondes.*
3. **F08 : test de 36 mots** dans les options : 6 mots par tranche (A1 à C1) et 6 mots inventés, dans l'ordre alphabétique. Une tranche est réussie à 50 %, après correction par les mots inventés cochés. *À vérifier : que les listes de mots te semblent justes (dans `api/app/estimation.py`).*
4. **Correction d'un test F07 (`f31a14c`).** Le test attendait « 88 % », or le texte affiché contient deux fois « b » (la balise `<b>` montrée en clair), mot connu : le bon résultat est 90 %. Il attendait aussi la fermeture d'un onglet après qu'elle avait eu lieu. Ce test a ensuite été retiré par ta décision du 2026-12-17 (réécriture dans la page) ; ses vérifications vivent dans `test_f07_dans_la_page.py`. *Il reste seulement à confirmer que la correction était juste.*

## 3. Deux précisions de la fiche F09

1. Sur une question « mot » (on lit la traduction, on choisit le mot), le bouton « Écouter » est caché avant la réponse, sinon il donnerait la réponse. Il apparaît après.
2. Les touches 1 à 4 du clavier choisissent une réponse.

## 4. Autres décisions marquées « à relire » dans le journal

- DA « Ay » appliquée partout : surlignage corail doux au lieu du jaune, bulle en verre dépoli, bouton « Apprendre » en corail.
- Textes de positionnement face à Google Traduction (slogan, manifeste, écran de connexion, options, README, pitch).
- F06 : les deux langues sont mêlées dans les révisions ; un mot pas encore dû peut être révisé.
