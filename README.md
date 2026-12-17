# Mot à mot

**Lis en VO. Garde les mots.** Extension Chrome pour progresser en anglais ou en espagnol avec les articles que tu lis déjà.

## Pourquoi pas Google Traduction ?

Google Traduction traduit la page : tu lis en français, et tu n'apprends rien. Il oublie aussi tout ce que tu as cherché. Mot à mot laisse la page en VO et t'aide seulement sur le mot qui te bloque, puis le garde pour toi.

| | Google Traduction | Mot à mot |
|---|---|---|
| Ce que tu lis | La page en français | La page en VO, avec une aide mot par mot |
| Sens d'un mot | Liste de sens, ou phrase entière traduite | Le sens du mot **dans cette phrase** |
| Après la traduction | Rien n'est gardé | Le mot est gardé avec sa phrase |
| Sur les autres sites | Rien | Le mot est surligné partout, même conjugué ou au pluriel |
| Mémoriser | À faire seul | Révision au bon moment, dans la phrase où tu l'as lu |
| Article trop dur | Tout traduire | Le réécrire avec des mots que tu connais |
| Ton niveau | Inconnu | Les mots déjà connus à ton niveau ne sont pas proposés |

- **Traduire :** un double-clic sur un mot donne sa traduction dans la phrase.
- **Enregistrer :** « Apprendre » ou « Je connais » range le mot dans sa liste.
- **Surligner :** les mots à apprendre ressortent sur toutes les pages, sous toutes leurs formes.
- **Apprendre cette page :** un clic ajoute jusqu'à 30 mots inconnus d'un article, tous ou aucun.
- **Réviser :** les mots à apprendre reviennent après 1, 3, 7, 14 puis 30 jours ; un oubli les fait revenir le lendemain.
- **À mon niveau :** Claude réécrit l'article au niveau choisi, dans un onglet à part, avec la part de mots connus avant et après.
- **Test de vocabulaire :** dans les options, cocher les mots connus parmi 36 propose un niveau, qu'on accepte ou non.

Chaque utilisateur a un compte et ne voit que ses mots.

Spécifications complètes (périmètres, exigences, traçabilité vers les tests) : [docs/specifications.md](docs/specifications.md).

## Prérequis

- Docker avec Docker Compose 2
- Chrome 123 ou plus récent
- Facultatif : une clé API Claude avec du crédit, pour les traductions ([console.anthropic.com](https://console.anthropic.com/)). Pas d'abonnement : l'API se paie à l'usage, et avec Claude Haiku 5.5 un lecteur régulier coûte de l'ordre de quelques centimes par mois (calcul dans [docs/cle-api.md](docs/cle-api.md))

## Configurer

```bash
cp .env.example .env
```

Puis remplir `.env`, qui n'est jamais commité :

| Variable | Valeur |
|---|---|
| `POSTGRES_PASSWORD` | Mot de passe de la base locale, au choix. Lettres et chiffres seulement |
| `ANTHROPIC_API_KEY` | Clé API Claude. Peut rester vide |
| `CLAUDE_MODELE` | `claude-haiku-5-5` dans `.env.example`, le moins cher. Vide : `claude-opus-5-5`, environ 40 fois plus cher |

### Sans clé Claude

L'extension affiche « clé Claude manquante dans .env » à la place de la traduction. Les comptes, l'enregistrement et le surlignage fonctionnent : la bulle propose un champ pour écrire sa propre traduction, ou le bouton « Je connais ». « Apprendre cette page » et « À mon niveau » ont besoin de la clé. La révision et le test de vocabulaire n'en ont pas besoin.

Après avoir ajouté la clé, relancer `docker compose up -d`.

## Lancer

```bash
docker compose build
docker compose up -d
```

PostgreSQL crée son schéma au premier lancement, à partir de `db/init.sql`. L'API répond sur <http://localhost:8000>, et sa documentation est sur <http://localhost:8000/docs>.

- Arrêter en gardant les données : `docker compose down`
- Tout effacer, **données comprises** : `docker compose down -v`

## Installer l'extension

1. Ouvrir `chrome://extensions` et activer le **mode développeur**.
2. Cliquer sur **Charger l'extension non empaquetée** et choisir le dossier `extension/` du dépôt. Si le dépôt est cloné dans WSL, ce dossier se trouve sous `\\wsl.localhost\`.
3. Recharger les onglets déjà ouverts.
4. Cliquer sur l'icône de l'extension, créer un compte et choisir son niveau.

## Lancer les tests

```bash
docker compose run --rm tests
```

Les tests utilisent une base PostgreSQL jetable, un vrai Chromium et un faux Claude. Ils ne touchent pas aux données locales et ne coûtent rien.

Après un changement de `db/init.sql`, recréer la base de test avec `docker compose rm -sf db-tests`.

Lint et format :

```bash
docker compose run --rm tests sh -c "ruff check . && ruff format --check ."
```

Depuis un dossier Windows monté dans WSL (`/mnt/...`), ajouter `--extend-ignore EXE002` à `ruff check` : tous les fichiers y paraissent exécutables.

## Montrer l'intégrité et les transactions

Ces scripts parlent directement à PostgreSQL, sans passer par l'API, et ne laissent rien en base.

```bash
# Six violations refusées, avec le nom de la contrainte
docker compose exec -T db psql -U app < db/demo/contraintes.sql

# « Apprendre cette page » échoue au 12e mot : rien n'est conservé
docker compose exec -T db psql -U app < db/demo/echec_12e_mot.sql
```

## Architecture

```text
Page web --messages--> Service worker --HTTP--> API FastAPI --SQL--> PostgreSQL
Popup    --messages-->                              \--HTTPS--> Claude
```

Le service worker est le seul à lire le jeton de session et à appeler l'API. La clé Claude reste dans l'API.

## Schéma relationnel

```mermaid
erDiagram
    langues ||--o{ niveaux : ""
    langues ||--o{ mots : ""
    langues ||--o{ pages : ""
    utilisateurs ||--o{ sessions : ouvre
    utilisateurs ||--o{ niveaux : choisit
    utilisateurs ||--o{ pages : apprend
    utilisateurs ||--o{ mots_utilisateur : enregistre
    mots ||--o{ mots_utilisateur : ""
    mots_utilisateur ||--o{ revisions : ""
    pages |o--o{ mots_utilisateur : contient

    langues { text code PK
        text nom }
    utilisateurs { bigint id PK
        text email UK
        text mot_de_passe_hash
        timestamptz cree_le }
    sessions { bytea jeton_hash PK
        bigint utilisateur_id FK
        timestamptz expire_le }
    niveaux { bigint utilisateur_id PK, FK
        text langue PK, FK
        text niveau }
    mots { bigint id PK
        text langue FK
        text lemme }
    pages { bigint id PK
        bigint utilisateur_id FK
        text url
        text titre
        text langue FK
        timestamptz apprise_le }
    mots_utilisateur { bigint utilisateur_id PK, FK
        bigint mot_id PK, FK
        bigint page_id FK
        text statut
        text traduction
        text phrase
        smallint etape
        date prochaine_revision }
    revisions { bigint id PK
        bigint utilisateur_id FK
        bigint mot_id FK
        boolean reussie
        timestamptz faite_le }
```

La raison de chaque contrainte est dans [docs/donnees.md](docs/donnees.md).

## Documents de travail

La méthode suivie avec les agents (specs d'abord, tests écrits avant le code, contrôle indépendant) est décrite dans [AGENTS.md](AGENTS.md).

| Document | Contenu |
|---|---|
| [docs/specifications.md](docs/specifications.md) | Entrée des specs : vision, périmètres, exigences transverses, traçabilité fonctionnalité → fiche → tests |
| [docs/features/](docs/features/) | Une fiche par fonctionnalité, avec ses critères d'acceptation et sa carte du code |
| [docs/features.json](docs/features.json) | Avancement : une fonctionnalité passe à `true` après le contrôle indépendant |
| [AGENTS.md](AGENTS.md) | Instructions des agents : règles invariantes, méthode, commandes (et un `AGENTS.md` par module) |
| [.claude/agents/verificateur.md](.claude/agents/verificateur.md) | Sous-agent de contrôle indépendant |
| [docs/CURRENTS.md](docs/CURRENTS.md) | État actuel, prochaines étapes, TODO, validations, bugs |
| [docs/journal.md](docs/journal.md) | Décisions et imprévus, datés |
| [docs/architecture.md](docs/architecture.md) | Modules, flux et choix techniques |
| [docs/donnees.md](docs/donnees.md) | Schéma relationnel et raison de chaque contrainte |
| [docs/projet.md](docs/projet.md), [docs/pitch-oral.md](docs/pitch-oral.md) | Produit, démo, questions de l'oral |
| [docs/cle-api.md](docs/cle-api.md) | Clé Claude, modèles, coûts |
| [docs/publication.md](docs/publication.md) | Plan pour publier plus tard |
| [consigne.md](consigne.md) | Consigne du cours |
