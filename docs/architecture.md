# Architecture

<!-- Le plan du code : des chemins, des rôles et des frontières.
Mis à jour dans le même commit que tout changement de module, de route ou de flux. -->

Le plan du code tel qu'il est : F01 à F12 sont codées. Les specs sont dans [specifications.md](specifications.md), le schéma dans [donnees.md](donnees.md).

## Vue d'ensemble

```text
 Chrome (extension/, Manifest V3, sans compilation)                    Docker Compose
 ┌─────────────────────────────────────────────────┐                   ┌────────────────────────────────────┐
 │ page/  content script, dans chaque page web     │                   │ api  FastAPI, 127.0.0.1:8000       │
 │   bulle (F02, F03), surlignage (F04),           │                   │   routes/   validation, une route  │
 │   lecture de l'article (F05, F07),              │                   │             = un point d'entrée    │
 │   texte réécrit dans la page (F07),             │                   │                                    │
 │   menu de sélection (F12)                       │                   │                                    │
 │        │ chrome.runtime messages                │                   │   securite  Argon2, jeton, session │
 │        v                                        │  HTTP/JSON        │   linguistique, estimation         │
 │ fond/  service worker ── seul à lire le jeton ──┼─ Bearer jeton ───>│   depots/   seul dossier avec SQL  │──SQL──> db  PostgreSQL 17
 │        ^                et à appeler l'API      │                   │   bd        transactions           │         (schéma : db/init.sql)
 │        │ chrome.runtime messages                │                   │   ia        seul appel à Claude ───┼──HTTPS──> Claude (Anthropic)
 │ popup/   connexion, apprendre cette page (F05), │                   └────────────────────────────────────┘
 │          révision (F06), à mon niveau (F07)     │
 │ options/ niveaux (F01), test (F08)              │                   Tests : service tests (pytest, Playwright, Chromium)
 │ quiz/    page du quiz (F09)                     │                   + db-tests (PostgreSQL jetable) + faux Claude
 └─────────────────────────────────────────────────┘
```

Le service worker est le seul à parler à l'API et à lire le jeton de session. Une page web ne peut donc pas le voler. La clé Claude ne quitte jamais l'API.

### Flux en une ligne

| Action de l'utilisateur | Chemin | Écrit en base |
|---|---|---|
| S'inscrire, se connecter (F01) | popup → service worker → `POST /inscription`, `POST /connexion` | `utilisateurs`, `sessions` |
| Choisir son niveau (F01, F08) | options → service worker → `PUT /niveaux/{langue}` | `niveaux` |
| Double-cliquer sur un mot (F02) | page → service worker → `POST /traductions` → Claude | rien |
| « Apprendre » ou « Je connais » (F03) | bulle → service worker → `PUT /mots` | `mots`, `mots_utilisateur` |
| Ouvrir une page (F04) | page → service worker → `POST /analyses` | rien |
| « Apprendre cette page » (F05) | popup → page (texte) → service worker → `POST /pages` → Claude, puis transaction | `pages`, `mots`, `mots_utilisateur` |
| Réviser (F06) | popup → service worker → `GET /revisions`, `POST /revisions` | `revisions`, `mots_utilisateur` |
| « À mon niveau » (F07) | popup → service worker → `POST /reecritures` → Claude → content script : texte remplacé dans la page | `consommations_claude` (F10) |
| Menu de sélection (F12) | content script (`selection.js`) → service worker → `POST /reecritures` ou `POST /traductions/passage` → Claude → texte remplacé, ou traduction dans le menu | `consommations_claude` (F10) |
| Test de vocabulaire (F08) | options → service worker → `GET`, `POST /tests-vocabulaire/{langue}` | rien |
| Clé et budget Claude (F10) | options, popup → service worker → `GET /claude/compte`, `PUT /claude/budget`, `PUT`/`DELETE /claude/cle` | `comptes_claude` |
| Tout appel à Claude (F02, F05, F07, F10) | budget et clé lus avant l'appel, consommation notée après, chacun dans sa courte transaction | `consommations_claude`, `traductions_cache` (F02) |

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
api/app/main.py         application, branchement des routes, format des erreurs
api/app/routes/         une route HTTP = validation, puis appel au métier
api/app/linguistique.py découpage en mots, forme de base, mots supposés connus
api/app/estimation.py   mots du test de vocabulaire et niveau proposé (F08)
api/app/ia.py           seul fichier qui appelle Claude
api/app/depots/         seul dossier qui contient du SQL
api/tests/              tests pytest, un fichier par fonctionnalité et par sujet
api/conftest.py         faux Claude, API lancée, Chromium
api/app/bd.py           transactions PostgreSQL
api/app/securite.py     mots de passe, jetons, utilisateur connecté
extension/manifest.json permissions et points d'entrée
extension/fond/         service worker : appels à l'API, jeton
extension/page/         content script : bulle et surlignage
extension/popup/        connexion, « Apprendre cette page », révision
extension/options/      niveau par langue, test de vocabulaire, liens vers les tests
extension/quiz/         page du quiz (F09)
extension/tableau/      tableau de bord : chiffres par langue, mes mots, raccourcis (F11)
api/app/quiz.py         composition d'une partie et barème du quiz (F09)
db/maj/                 scripts pour mettre à jour une base existante
extension/langues.js    langues, niveaux et liens affichés
extension/commun.css    jetons de la DA et composants communs
extension/polices/, icones/  polices embarquées et logo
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
| F12-agir-sur-une-selection | `api/`, `extension/` | `POST /reecritures`, `POST /traductions/passage` |
| F08-test-de-vocabulaire | `api/`, `extension/` | `GET /tests-vocabulaire/{langue}`, `POST /tests-vocabulaire/{langue}` |
| F09-quiz | `db/`, `api/`, `extension/` | `GET /quiz/{langue}`, `POST /quiz/{langue}/parties` |
| F10-claude-cle-budget-vitesse | `db/`, `api/`, `extension/` | `GET /claude/compte`, `PUT /claude/budget`, `PUT /claude/cle`, `DELETE /claude/cle` ; 402 sur `/traductions`, `/pages`, `/reecritures` |
| F11-tableau-de-bord | `api/`, `extension/` | `GET /tableau` (et `GET /mots`, `PUT /mots`, `DELETE /mots/{id}` de F03) |
| F13-mots-acquis | `db/`, `api/`, `extension/` | `POST /revisions`, `POST /quiz/{langue}/parties` (acquisition), `GET /tableau` (`acquis`) |

## Flux principaux

### Traduire puis enregistrer un mot (F02, F03)

1. Le content script lit le mot double-cliqué et sa phrase, puis les envoie au service worker.
2. Le service worker appelle `POST /traductions` avec le jeton.
3. L'API calcule la forme de base. Si le mot est déjà dans la liste de l'utilisateur avec une traduction, elle renvoie cette traduction sans Claude (F10 CA11). Sinon, elle interroge Claude et renvoie la traduction. Depuis F10, elle la garde dans `traductions_cache` et note la consommation (voir « Vitesse, clé et budget Claude ») ; rien n'est écrit dans les mots de l'utilisateur.
4. Au clic sur « Apprendre », `PUT /mots` écrit le mot. Le content script relance le surlignage.

### Vitesse, clé et budget Claude (F10)

1. `POST /traductions` renvoie d'abord la traduction gardée par l'utilisateur, si le mot est dans sa liste (CA11), avant tout cache. Sinon, il cherche la traduction dans `traductions_cache` (même langue, forme de base et phrase) : trouvée, Claude n'est pas appelé.
2. Sinon, `api/app/compte_claude.py` lit dans une courte transaction le budget, la dépense du mois et la clé personnelle déchiffrée (`pgp_sym_decrypt`). Budget atteint : 402.
3. `ia.py` appelle Claude avec cette clé, ou celle du serveur, et le modèle `CLAUDE_MODELE_MOT` pour un mot. Il renvoie aussi les tokens consommés.
4. Après l'appel, une courte transaction note la consommation (`consommations_claude`), une autre garde la traduction en cache. `/pages` et `/reecritures` suivent les étapes 2 à 4.

### Surligner (F04)

1. Le content script lit le texte de la page et envoie ses formes, par paquets de 5 000 au plus, au service worker, qui appelle `POST /analyses`.
2. L'API ramène chaque forme à sa forme de base et renvoie celles qui correspondent à un mot `a_apprendre` de l'utilisateur. Rien n'est écrit.
3. Le content script les colore avec l'API CSS Custom Highlight, sans modifier la page.

### Apprendre cette page (F05)

1. Le popup demande le texte de l'article au content script, puis le service worker appelle `POST /pages`.
2. L'API découpe le texte, retire les mots connus ou déjà enregistrés et garde les 30 plus fréquents : par rang, puis par fréquence `wordfreq` pour les mots au-delà des 30 000 classés.
3. Elle demande les traductions à Claude en un appel, **avant** d'ouvrir la transaction.
4. Dans une seule transaction, elle écrit la page, les mots et leurs liens avec l'utilisateur.
5. Une erreur annule tout.

### Réviser (F06)

1. Le popup demande `GET /revisions` : les mots `a_apprendre` dont la date est passée.
2. Chaque réponse appelle `POST /revisions`. Dans une transaction, l'API écrit la ligne de `revisions`, puis le nouvel état du mot : après « Je savais », le mot est acquis (F13 : `connu`, `acquis_le` rempli, plus de date) ; après un échec, étape 0 et retour le lendemain.

### À mon niveau (F07)

1. Le popup demande au service worker de lire l'article de l'onglet actif, puis d'appeler `POST /reecritures`.
2. L'API refuse un texte de plus de 5 000 caractères, sans appeler Claude. Elle lit le niveau et les statuts, sans rien écrire.
3. Claude reçoit le niveau, le texte et les mots inconnus (ni connus, ni à apprendre). Le titre ne part pas.
4. L'API calcule elle-même les deux pourcentages avec la règle unique (`linguistique.part_connue`).
5. Le service worker envoie la réponse au content script de l'onglet (`afficherReecriture`). `page/reecriture.js` met le paragraphe *i* dans le premier nœud de texte du bloc *i* lu par `article.js`, vide les autres nœuds du bloc, et garde leurs valeurs d'origine. Les éléments ne changent pas. Un bandeau fixe (Shadow DOM) affiche les deux pourcentages et « Revenir au texte original », qui remet chaque nœud à sa valeur.
6. Le texte réécrit est fait de nœuds de texte ordinaires : la bulle (F02, F03) et le surlignage (F04) s'y appliquent sans code propre à F07.

### Agir sur une sélection (F12)

1. Une sélection d'au moins deux mots, faite à la souris, ouvre un menu (Shadow DOM) sous la sélection. Un seul mot reste la bulle du double-clic (F02).
2. « À mon niveau » lit les blocs touchés par la sélection (`blocsDe`, à partir du bloc qui contient toute la sélection), vérifie les 5 000 caractères, puis passe par `POST /reecritures` et `afficherReecriture` de F07 : bandeau, retour au texte original, bulle et surlignage.
3. « Traduire » envoie le texte sélectionné (500 caractères au plus) à `POST /traductions/passage`, qui ne lit ni n'écrit rien en base. La traduction s'affiche dans le menu, avec `textContent`.

### Test de vocabulaire (F08)

1. Dans les options, « Faire le test de vocabulaire » demande `GET /tests-vocabulaire/{langue}` : 36 mots dans l'ordre alphabétique.
2. « Voir mon niveau » envoie les mots cochés à `POST /tests-vocabulaire/{langue}`. L'API calcule le niveau proposé et n'écrit rien.
3. « Choisir » enregistre ce niveau par le `PUT /niveaux/{langue}` de F01. « Garder mon niveau » ou « Annuler » ne change rien.

### Quiz (F09)

1. Le popup lit `GET /mots?langue=` pour chaque langue et affiche « Jouer », ou un bouton par langue. Le quiz s'ouvre dans `quiz/quiz.html?langue=xx`.
2. `GET /quiz/{langue}` lit les mots à apprendre et le meilleur score, sans rien écrire. `app/quiz.py` choisit jusqu'à 10 mots (dus d'abord), les types et les mauvais choix. La bonne réponse part avec la question : c'est un jeu.
3. La page joue la partie et prononce les mots avec `speechSynthesis`, sans appel réseau.
4. À la fin, `POST /quiz/{langue}/parties` reçoit les réponses dans l'ordre. L'API recalcule le score, puis, dans une transaction, écrit la partie et applique à chaque mot la règle de F06 (`depots/revisions.noter`). Une erreur annule tout.

### Tableau de bord (F11)

1. Le bouton « Tableau de bord » du popup ouvre `tableau/tableau.html` dans un onglet.
2. `GET /tableau` renvoie les chiffres de chaque langue, en lecture seule : une requête par bloc (niveaux, mots, parties, révisions des 7 derniers jours), filtrée sur l'utilisateur de la session (`depots/tableau.py`).
3. « Mes mots » lit `GET /mots?langue=` pour chaque langue, puis filtre dans la page. « Je le connais » et « À apprendre » passent par `PUT /mots`, « Retirer » par `DELETE /mots/{id}` (F03).
4. « Réviser » ouvre le popup (`chrome.action.openPopup`) ; « Jouer » ouvre le quiz de la langue.
5. La carte « Budget Claude » lit `GET /claude/compte` et ne s'affiche que si la route répond 200.

### Mots acquis (F13)

1. Une révision réussie ou une bonne réponse au quiz passe par `depots/revisions.noter` : dans la transaction de la révision ou de la partie, le mot devient `connu` avec `acquis_le`. Il sort des révisions, du quiz et du surlignage (le surlignage ne montre que les mots `a_apprendre`).
2. `PUT /mots` remet `acquis_le` à NULL à chaque changement de statut : un mot marqué connu à la main n'est pas acquis, un mot remis à apprendre ne l'est plus.
3. `GET /tableau` compte `acquis` par langue ; le tableau de bord l'affiche en tête de chaque langue, le popup affiche le total s'il n'est pas nul (action `tableau` du service worker).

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

- Thème sombre imposé (F11) : `data-theme="dark"` sur les pages popup, options, quiz et tableau de bord ; la bulle force `color-scheme: dark`.
- `extension/commun.css` : jetons de la section 12 de `DA.md` copiés tels quels (clair, sombre par `prefers-color-scheme`, `prefers-reduced-motion`), polices et composants communs (boutons, champs). `popup/popup.css` et `options/options.css` n'utilisent que ces jetons.
- `extension/polices/` : Bricolage Grotesque (titres) et Instrument Sans (texte) en woff2, avec leurs licences OFL. Aucune police ni icône chargée depuis un CDN.
- La bulle vit dans un Shadow DOM : ses styles sont dans `STYLE_BULLE` (`page/bulle.js`), avec les mêmes valeurs via `light-dark()`. Ses polices sont déclarées dans `page/surlignage.css` sous des noms propres à l'extension (`Mot-a-mot …`), chargées par `chrome-extension://__MSG_@@extension_id__/` et ouvertes aux pages par `web_accessible_resources`.
- Le surlignage utilise le corail doux `#FFD2BF` sous l'encre `#2B1B14`, fixes pour rester lisibles sur tout site.
- `extension/icones/` : logo (le A commun et une bulle de dialogue corail au cœur), SVG sources clair et sombre, PNG 16, 32, 48 et 128 px branchés dans `manifest.json`.
