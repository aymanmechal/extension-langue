# F04 : Surligner mes mots partout

**Statut :** validée
**Priorité :** P1
**Dépend de :** F03

## Objectif

L'utilisateur recroise ses mots à apprendre dans ce qu'il lit. Les revoir dans de nouveaux contextes l'aide à les retenir.

## Parcours utilisateur

1. Il ouvre une page en anglais ou en espagnol.
2. Ses mots à apprendre y sont surlignés, sous toutes leurs formes.
3. Il enregistre un nouveau mot : toutes ses occurrences se surlignent aussitôt.

## Règles métier

- Seuls les mots `a_apprendre` de la langue de la page sont surlignés.
- Le content script envoie à l'API les formes uniques présentes dans la page, sans phrase ni adresse. Claude n'est pas appelé.
- L'API rapproche les formes et les mots avec la même fonction qu'à l'enregistrement.
- Le DOM de la page n'est pas modifié.
- Sont ignorés : champs de saisie, zones modifiables, scripts, styles et blocs de code.
- Le texte ajouté après le chargement est traité, en regroupant les changements pour ne pas ralentir la page.
- Au plus 5 000 formes par demande. Le reste part dans une autre demande.

## Données touchées

Lecture seule de `mots` et `mots_utilisateur`.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `POST /analyses` | `langue`, `formes` (1 à 5 000) | 200, `a_apprendre` : les formes à surligner | 401, 422 |

## Critères d'acceptation

- [x] CA1 : Étant donné `run` à apprendre, quand j'analyse `run`, `Running` et `cat`, alors je reçois `run` et `Running`.
- [x] CA2 : Étant donné un mot marqué connu, alors il n'est pas renvoyé.
- [x] CA3 : Étant donné un mot de l'utilisateur A, quand B analyse la même page, alors il n'est pas renvoyé à B.
- [x] CA4 : Étant donné un mot espagnol enregistré, quand j'analyse la même forme en anglais, alors il n'est pas renvoyé.
- [x] CA5 : Étant donné une page contenant `running`, quand j'enregistre `run` depuis la bulle, alors `running` est surligné sans recharger.
- [x] CA6 : Étant donné une page surlignée, alors le HTML de son `body` est identique à celui d'avant, bulle mise à part.
- [x] CA7 : Étant donné un paragraphe ajouté après le chargement, alors ses mots à apprendre sont surlignés.
- [x] CA8 : Étant donné 5 001 formes dans une demande, alors je reçois 422.

## Cas d'erreur

- API éteinte ou utilisateur non connecté : la page reste normale, sans message.
- Page dans une autre langue : aucune demande n'est envoyée.

## Hors périmètre

- Surligner les mots inconnus jamais enregistrés.
- Désactiver l'extension site par site.
- Cadres intégrés (`iframe`).

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/routes/analyses.py` | `POST /analyses` |
| `api/app/depots/mots.py` | Lit les mots à apprendre |
| `api/app/main.py` | Déclare la route, message du champ `formes` |
| `extension/manifest.json` | Déclare le script et le style du surlignage |
| `extension/fond/service-worker.js` | Action `analyser` |
| `extension/page/surlignage.js` | Lecture du texte, demandes groupées, surlignage |
| `extension/page/surlignage.css` | Couleurs |
| `extension/page/bulle.js` | Relance le surlignage après un enregistrement |

**Tests :** `api/tests/test_f04_surligner.py`, `api/tests/test_f04_regressions.py` (défauts trouvés au contrôle)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : fiche validée par le propriétaire.
- 2026-12-16 : tests validés par le propriétaire, avant le code.
- 2026-12-16 : après un échec (API éteinte, non connecté), l'extension ne redemande rien jusqu'au rechargement de la page ou à l'enregistrement d'un mot, pour ne pas appeler l'API sans arrêt.
- 2026-12-16 : limite connue, un mot enregistré dans un onglet n'est surligné dans les autres qu'après rechargement.
- 2026-12-16 : contrôle indépendant « KO », corrigé avec des tests : une page entièrement modifiable était lue, un échec en retard annulait un surlignage valide, une forme vide donnait 500. Les grandes pages animées sont aussi relues moins souvent.
- 2026-12-16 : limite connue, un script du site peut lire la liste des mots surlignés dans sa page. Cela vient de l'API CSS Custom Highlight.
- 2026-12-16 : second contrôle indépendant « OK ». Fonctionnalité close. Sur une page animée de 30 000 éléments, un nouveau mot peut mettre quelques secondes à être surligné.
