# Architecture

<!-- Le plan du code : des chemins, des rôles et des frontières.
Mis à jour dans le même commit que tout changement de module, de route ou de flux. -->

Ce document décrit la structure **prévue**. F01 à F08 sont codées.

## Vue d'ensemble

```text
[Page web + content script] --messages--> [Service worker] --HTTP/JSON--> [API FastAPI] --SQL--> [PostgreSQL]
[Popup, options]            --messages-->        |                              |
                                                                                \--HTTPS--> [Claude]
```

Le service worker est le seul à parler à l'API et à lire le jeton de session. Une page web ne peut donc pas le voler.

## Stack

| Couche | Choix | Pourquoi |
|---|---|---|
| Extension | Chrome Manifest V3, JavaScript sans compilation | Se charge telle quelle, rien à installer |
| Surlignage | API CSS Custom Highlight | Colore le texte sans modifier la page, donc sans la casser |
| API | Python, FastAPI | Validation des entrées intégrée, et bibliothèques linguistiques disponibles |
| Accès aux données | psycopg, SQL écrit à la main | Chaque requête et chaque transaction est visible et explicable à l'oral |
| Base | PostgreSQL | Imposée. Version 15 au moins, pour `ON DELETE SET NULL (colonne)` |
| Forme de base d'un mot | `simplemma` | Gère l'anglais et l'espagnol sans modèle à télécharger |
| Fréquence des mots | `wordfreq` | Donne les mots les plus courants dans les deux langues |
| Mots de passe | `argon2-cffi` | Argon2 est lent et coûteux à attaquer, contrairement à un hachage rapide |
| IA | Claude avec le SDK `anthropic` : Opus 5.5 par défaut, modèle réglable par `CLAUDE_MODELE` (Haiku 5.5 dans `.env.example`) | Traduit selon la phrase et réécrit un texte, ce qu'un dictionnaire ne fait pas. Haiku coûte environ 40 fois moins qu'Opus 5.5 |
| Tests | pytest et vrai PostgreSQL, Playwright pour le parcours complet | Les contraintes et les transactions ne se testent pas avec une base simulée |
| Lancement | Docker Compose | Imposé |

## Modules

| Dossier | Rôle | Dépend de | Ne doit jamais |
|---|---|---|---|
| `extension/` | Bulle, surlignage, popup, options | `api/` par HTTP | Contenir la clé Claude ; utiliser `innerHTML` avec du texte reçu |
| `api/` | Règles métier, sécurité, SQL, appels à Claude | `db/`, Claude | Appeler Claude pendant une transaction |
| `db/` | Schéma et scripts de démonstration SQL | | Contenir de vraies données |

## Arborescence

```text
docker-compose.yml      services db, api, db-tests (base jetable) et tests
.env.example            variables à remplir, sans secret
api/app/routes/         une route HTTP = validation, puis appel au métier
api/app/linguistique.py découpage en mots, forme de base, mots supposés connus
api/app/estimation.py   mots du test de vocabulaire et niveau proposé (F08)
api/app/ia.py           seul fichier qui appelle Claude
api/app/depots/         seul dossier qui contient du SQL
api/tests/              tests pytest
api/app/bd.py           transactions PostgreSQL
api/app/securite.py     mots de passe, jetons, utilisateur connecté
extension/manifest.json permissions et points d'entrée
extension/fond/         service worker : appels à l'API, jeton
extension/page/         content script : bulle et surlignage
extension/popup/        connexion, « Apprendre cette page », révision
extension/options/      niveau par langue, test de vocabulaire, liens vers les tests
extension/lecture/      vue de lecture d'un article réécrit (F07)
extension/quiz/         page du quiz (F09)
api/app/quiz.py         composition d'une partie et barème du quiz (F09)
db/maj/                 scripts pour mettre à jour une base existante
extension/langues.js    langues, niveaux et liens affichés
db/init.sql             schéma complet
db/demo/                violations de contraintes et échec de transaction
```

## Fonctionnalités → code

| Fonctionnalité | Modules touchés | Point d'entrée |
|---|---|---|
| F01-compte-et-niveau | `db/`, `api/`, `extension/` | `POST /inscription`, `POST /connexion`, `PUT /niveaux/{langue}` |
| F02-traduire-un-mot | `api/`, `extension/` | `POST /traductions` |
| F03-enregistrer-un-mot | `db/`, `api/`, `extension/` | `PUT /mots` |
| F04-surligner | `api/`, `extension/` | `POST /analyses` |
| F05-apprendre-cette-page | `db/`, `api/`, `extension/` | `POST /pages` |
| F06-reviser | `db/`, `api/`, `extension/` | `GET /revisions`, `POST /revisions` |
| F07-a-mon-niveau | `api/`, `extension/` | `POST /reecritures` |
| F08-test-de-vocabulaire | `api/`, `extension/` | `GET /tests-vocabulaire/{langue}`, `POST /tests-vocabulaire/{langue}` |
| F09-quiz | `db/`, `api/`, `extension/` | `GET /quiz/{langue}`, `POST /quiz/{langue}/parties` |

## Flux principaux

### Traduire puis enregistrer un mot (F02, F03)

1. Le content script lit le mot double-cliqué et sa phrase, puis les envoie au service worker.
2. Le service worker appelle `POST /traductions` avec le jeton.
3. L'API calcule la forme de base, interroge Claude et renvoie la traduction. Rien n'est écrit en base.
4. Au clic sur « Apprendre », `PUT /mots` écrit le mot. Le content script relance le surlignage.

### Apprendre cette page (F05)

1. Le popup demande le texte de l'article au content script, puis le service worker appelle `POST /pages`.
2. L'API découpe le texte, retire les mots connus ou déjà enregistrés et garde les 30 plus fréquents : par rang, puis par fréquence `wordfreq` pour les mots au-delà des 30 000 classés.
3. Elle demande les traductions à Claude en un appel, **avant** d'ouvrir la transaction.
4. Dans une seule transaction, elle écrit la page, les mots et leurs liens avec l'utilisateur.
5. Une erreur annule tout.

### Réviser (F06)

1. Le popup demande `GET /revisions` : les mots `a_apprendre` dont la date est passée.
2. Chaque réponse appelle `POST /revisions`. Dans une transaction, l'API écrit la ligne de `revisions`, puis l'étape et la prochaine date (1, 3, 7, 14 ou 30 jours ; le lendemain après un échec).

### À mon niveau (F07)

1. Le popup demande au service worker de lire l'article de l'onglet actif, puis d'appeler `POST /reecritures`.
2. L'API refuse un texte de plus de 5 000 caractères, sans appeler Claude. Elle lit le niveau et les statuts, sans rien écrire.
3. Claude reçoit le niveau, le texte et les mots inconnus (ni connus, ni à apprendre). Le titre ne part pas.
4. L'API calcule elle-même les deux pourcentages avec la règle unique (`linguistique.part_connue`).
5. Le service worker range la réponse dans `chrome.storage.session` et ouvre `lecture/lecture.html` à côté de l'article. La page d'origine n'est jamais modifiée.

### Test de vocabulaire (F08)

1. Dans les options, « Faire le test de vocabulaire » demande `GET /tests-vocabulaire/{langue}` : 36 mots dans l'ordre alphabétique.
2. « Voir mon niveau » envoie les mots cochés à `POST /tests-vocabulaire/{langue}`. L'API calcule le niveau proposé et n'écrit rien.
3. « Choisir » enregistre ce niveau par le `PUT /niveaux/{langue}` de F01. « Garder mon niveau » ou « Annuler » ne change rien.

### Quiz (F09)

1. Le popup lit `GET /mots?langue=` pour chaque langue et affiche « Jouer », ou un bouton par langue. Le quiz s'ouvre dans `quiz/quiz.html?langue=xx`.
2. `GET /quiz/{langue}` lit les mots à apprendre et le meilleur score, sans rien écrire. `app/quiz.py` choisit jusqu'à 10 mots (dus d'abord), les types et les mauvais choix. La bonne réponse part avec la question : c'est un jeu.
3. La page joue la partie et prononce les mots avec `speechSynthesis`, sans appel réseau.
4. À la fin, `POST /quiz/{langue}/parties` reçoit les réponses dans l'ordre. L'API recalcule le score, puis, dans une transaction, écrit la partie et applique à chaque mot la règle de F06 (`depots/revisions.noter`). Une erreur annule tout.

## Mot connu : la règle unique

F05, F07 et F08 utilisent la même fonction. Un mot est **connu** si :

- son statut est `connu` ; ou
- il n'a pas de statut et sa forme de base fait partie des mots les plus fréquents pour le niveau choisi.

Un mot `a_apprendre` n'est jamais connu, même s'il est fréquent.

| Niveau | A1 | A2 | B1 | B2 | C1 |
|---|---|---|---|---|---|
| Mots supposés connus | 500 | 1 000 | 2 000 | 4 000 | 8 000 |

Ces seuils sont un point de départ réglable, pas une norme officielle.

## Limites connues

- `simplemma` ignore le contexte : « left » peut être rattaché au mauvais mot.
- La fréquence d'un mot n'indique qu'approximativement s'il est connu.
- Les expressions (« give up ») sont traitées mot par mot. La traduction tient quand même compte de la phrase.

## Conventions

- Noms de routes, de tables et de code en français sans accents.
- Erreurs au format `{"detail": "message lisible"}` avec le bon code HTTP. Jamais de détail interne ou de SQL.
- Codes communs : 401 sans session valide, 422 entrée invalide, 502 réponse de Claude inutilisable, 503 Claude injoignable.
- Configuration par variables d'environnement seulement.
- L'API et PostgreSQL n'écoutent que sur la machine locale. Aucune origine web n'est autorisée par CORS.

## Direction artistique

L'extension suit la DA « Ay » d'Ayman (dossier `ma-da`, hors dépôt).

- `extension/commun.css` : jetons de la section 12 de `DA.md` copiés tels quels (clair, sombre par `prefers-color-scheme`, `prefers-reduced-motion`), polices et composants communs (boutons, champs). `popup/popup.css` et `options/options.css` n'utilisent que ces jetons.
- `extension/polices/` : Bricolage Grotesque (titres) et Instrument Sans (texte) en woff2, avec leurs licences OFL. Aucune police ni icône chargée depuis un CDN.
- La bulle vit dans un Shadow DOM : ses styles sont dans `STYLE_BULLE` (`page/bulle.js`), avec les mêmes valeurs via `light-dark()`. Ses polices sont déclarées dans `page/surlignage.css` sous des noms propres à l'extension (`Mot-a-mot …`), chargées par `chrome-extension://__MSG_@@extension_id__/` et ouvertes aux pages par `web_accessible_resources`.
- Le surlignage utilise le corail doux `#FFD2BF` sous l'encre `#2B1B14`, fixes pour rester lisibles sur tout site.
- `extension/icones/` : logo (le A commun et une bulle de dialogue corail au cœur), SVG sources clair et sombre, PNG 16, 32, 48 et 128 px branchés dans `manifest.json`.
