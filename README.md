# [Nom du projet]

Extension Chrome pour progresser en anglais ou en espagnol en lisant le web qu'on lit déjà.

- **Traduire :** un double-clic sur un mot donne sa traduction dans la phrase.
- **Enregistrer :** « Apprendre » ou « Je connais » range le mot dans sa liste.
- **Surligner :** les mots à apprendre ressortent sur toutes les pages, sous toutes leurs formes.
- **Apprendre cette page :** un clic ajoute jusqu'à 30 mots inconnus d'un article, tous ou aucun.
- **Réviser :** le popup propose les mots du jour dans leur phrase. La réponse fixe la prochaine révision, de 1 à 30 jours plus tard.
- **À mon niveau :** un article de 5 000 caractères au plus est réécrit avec des mots plus courants, avec la part de mots connus avant et après.
- **Test de vocabulaire :** dans les options, 35 mots à cocher donnent une estimation du niveau.

Chaque utilisateur a un compte et ne voit que ses mots.

## Prérequis

- Docker avec Docker Compose 2
- Chrome 123 ou plus récent
- Facultatif : une clé API Claude avec du crédit, pour les traductions ([console.anthropic.com](https://console.anthropic.com/))

## Configurer

```bash
cp .env.example .env
```

Puis remplir `.env`, qui n'est jamais commité :

| Variable | Valeur |
|---|---|
| `POSTGRES_PASSWORD` | Mot de passe de la base locale, au choix. Lettres et chiffres seulement |
| `ANTHROPIC_API_KEY` | Clé API Claude. Peut rester vide |

### Sans clé Claude

L'extension affiche « clé Claude manquante dans .env » à la place de la traduction. Les comptes, l'enregistrement, le surlignage, la révision et le test de vocabulaire fonctionnent : la bulle propose un champ pour écrire sa propre traduction, ou le bouton « Je connais ». « Apprendre cette page » et « À mon niveau » ont besoin de la clé.

Après avoir ajouté la clé, relancer `docker compose up -d`.

## Lancer

```bash
docker compose up -d --build
```

PostgreSQL crée son schéma au premier lancement, à partir de `db/init.sql`. L'API répond sur <http://localhost:8000>, et sa documentation est sur <http://localhost:8000/docs>.

- Arrêter en gardant les données : `docker compose down`
- Tout effacer, **données comprises** : `docker compose down -v`

### Mettre à jour une base créée avant le 17 décembre 2026

`db/init.sql` ne s'exécute qu'à la création de la base. Pour ajouter la table `revisions` sans perdre ses comptes ni ses mots :

```bash
docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-revisions.sql
docker compose up -d --build api
```

## Installer l'extension

1. Ouvrir `chrome://extensions` et activer le **mode développeur**.
2. Cliquer sur **Charger l'extension non empaquetée** et choisir le dossier `extension/`. Sous Windows avec WSL, il se trouve dans `\\wsl.localhost\`.
3. Recharger les onglets déjà ouverts.
4. Cliquer sur l'icône de l'extension, créer un compte et choisir son niveau, ou faire le test de vocabulaire.
5. Après une mise à jour du code, cliquer sur **Actualiser** dans `chrome://extensions`, puis recharger les onglets.

## Lancer les tests

```bash
docker compose run --rm tests
```

Les tests utilisent une base PostgreSQL jetable, un vrai Chromium et un faux Claude. Ils ne touchent pas aux données locales et ne coûtent rien.

Après un changement de `db/init.sql`, recréer la base de test avec `docker compose rm -sf db-tests`.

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
    pages |o--o{ mots_utilisateur : contient
    mots_utilisateur ||--o{ revisions : ""

    langues { text code PK }
    utilisateurs { bigint id PK
        text email UK
        text mot_de_passe_hash }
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
        text langue FK }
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

| Document | Contenu |
|---|---|
| [AGENTS.md](AGENTS.md) | Instructions et méthode suivies par les agents |
| [docs/CURRENTS.md](docs/CURRENTS.md) | État du projet, décisions et imprévus |
| [docs/features/](docs/features/) | Une spec par fonctionnalité, avec ses critères d'acceptation |
| [docs/features.json](docs/features.json) | Avancement |
| [docs/architecture.md](docs/architecture.md) | Modules, flux et choix techniques |
