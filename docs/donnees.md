# Données

<!-- Le schéma et la raison de chaque contrainte. -->

Le schéma est dans `db/init.sql`, exécuté par PostgreSQL à la création du volume. Huit tables : `langues`, `utilisateurs`, `sessions`, `niveaux`, `mots`, `pages`, `mots_utilisateur` et `revisions`. Toutes les contraintes sont nommées, pour que PostgreSQL indique laquelle refuse une écriture. Le même schéma en diagramme Mermaid est dans le [README](../README.md#schéma-relationnel).

## Schéma relationnel

Clé primaire notée `PK`, clé étrangère par `FK -> table`.

```text
langues            (code PK, nom)
utilisateurs       (id PK, email UNIQUE, mot_de_passe_hash, cree_le)
sessions           (jeton_hash PK, utilisateur_id FK -> utilisateurs, expire_le)
niveaux            (utilisateur_id PK FK -> utilisateurs, langue PK FK -> langues, niveau)
mots               (id PK, langue FK -> langues, lemme)                  UNIQUE (langue, lemme)
pages              (id PK, utilisateur_id FK -> utilisateurs, url, titre,
                    langue FK -> langues, apprise_le)                    UNIQUE (utilisateur_id, url), UNIQUE (id, utilisateur_id)
mots_utilisateur   (utilisateur_id PK FK -> utilisateurs, mot_id PK FK -> mots,
                    page_id, statut, traduction, phrase, etape, prochaine_revision)
                    FK (page_id, utilisateur_id) -> pages (id, utilisateur_id)
revisions          (id PK, utilisateur_id, mot_id, reussie, faite_le)
                    FK (utilisateur_id, mot_id) -> mots_utilisateur
traductions_cache  (langue PK FK -> langues, lemme PK, phrase PK, traduction, nature, cree_le)   (F10, rien de personnel)
consommations_claude (id PK, utilisateur_id FK -> utilisateurs, modele, tokens_entree, tokens_sortie, cout_usd, cree_le)   (F10)
comptes_claude     (utilisateur_id PK FK -> utilisateurs, budget_usd, cle_chiffree, fin_cle)   (F10)
```

Cardinalités :

```text
utilisateurs 1--n sessions
utilisateurs 1--n niveaux          n--1 langues
utilisateurs 1--n pages            n--1 langues
utilisateurs 1--n mots_utilisateur n--1 mots n--1 langues
pages        1--n mots_utilisateur   (page_id facultatif)
mots_utilisateur 1--n revisions    (F06)
utilisateurs 1--n parties          n--1 langues (F09)
```

`mots` est partagé entre les utilisateurs et ne contient rien de personnel. Tout ce qui est personnel est rattaché à `utilisateurs`, et les clés étrangères composites (`mots_utilisateur_page_fk`, `revisions_mot_utilisateur_fk`) empêchent de mélanger les données de deux comptes, même directement en SQL.

## Schéma

### langues

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `code` | text | clé primaire | `en` et `es` au départ. Une langue s'ajoute par une ligne, sans changer le schéma |
| `nom` | text | non nul | Affichage |

### utilisateurs

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée | |
| `email` | text | non nul, unique, en minuscules (`CHECK`) | Deux casses du même email ne créent pas deux comptes |
| `mot_de_passe_hash` | text | non nul | Hachage Argon2, jamais le mot de passe |
| `cree_le` | timestamptz | non nul, maintenant par défaut | |

### sessions

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `jeton_hash` | bytea | clé primaire | SHA-256 du jeton : une fuite de la base ne permet pas de se connecter |
| `utilisateur_id` | bigint | non nul, FK | |
| `expire_le` | timestamptz | non nul | Session de 30 jours |

### niveaux

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `utilisateur_id` | bigint | clé primaire avec `langue`, FK | Un seul niveau par langue |
| `langue` | text | clé primaire avec `utilisateur_id`, FK | |
| `niveau` | text | non nul, `CHECK` A1, A2, B1, B2 ou C1 | |

### mots

Partagés entre les utilisateurs : ils ne contiennent rien de personnel.

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée | |
| `langue` | text | non nul, FK, unique avec `lemme` | « chat » peut exister dans deux langues |
| `lemme` | text | non nul, `CHECK` non vide et en minuscules, unique avec `langue` | « run » et « running » sont le même mot |

### pages

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée, unique avec `utilisateur_id` | Cette paire est la cible de la FK composite |
| `utilisateur_id` | bigint | non nul, FK, unique avec `url` | Une page apprise deux fois reste une seule ligne |
| `url` | text | non nul | Sans la partie après `#` |
| `titre` | text | non nul | |
| `langue` | text | non nul, FK | |
| `apprise_le` | timestamptz | non nul, maintenant par défaut | |

### mots_utilisateur

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `utilisateur_id` | bigint | clé primaire avec `mot_id`, FK | Un mot n'est enregistré qu'une fois par personne |
| `mot_id` | bigint | clé primaire avec `utilisateur_id`, FK | |
| `page_id` | bigint | nul autorisé, FK composite (`page_id`, `utilisateur_id`) | Impossible de rattacher son mot à la page d'un autre |
| `statut` | text | non nul, `CHECK` `a_apprendre` ou `connu` | |
| `traduction` | text | obligatoire si `a_apprendre` (`CHECK`) | Un mot sans traduction ne peut pas être révisé |
| `phrase` | text | nul autorisé | Le contexte d'origine, montré en révision |
| `etape` | smallint | non nul, 0 par défaut, `CHECK` 0 à 5 | Avancement dans la révision |
| `prochaine_revision` | date | remplie si et seulement si `a_apprendre` (`CHECK`) | Un mot connu ne se révise pas |
| `acquis_le` | timestamptz | nul autorisé, rempli seulement si `connu` (`mots_utilisateur_acquis_si_connu`) | F13 : date où une révision ou une réponse au quiz a réussi. Remis à NULL par tout changement de statut de `PUT /mots`. Compte les mots acquis grâce à Mot à mot |

### revisions (F06)

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée | |
| `utilisateur_id`, `mot_id` | bigint | non nuls, FK composite `revisions_mot_utilisateur_fk` vers `mots_utilisateur` | On ne révise qu'un mot qu'on a enregistré |
| `reussie` | boolean | non nul | |
| `faite_le` | timestamptz | non nul, maintenant par défaut | |

### parties (F09)

Une partie de quiz terminée. Le meilleur score se calcule avec `max(score)`, sans colonne à tenir à jour.

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée | |
| `utilisateur_id` | bigint | non nul, FK `parties_utilisateur_fk`, `ON DELETE CASCADE` | Les parties suivent le compte |
| `langue` | text | non nul, FK `parties_langue_fk` | Le record est propre à chaque langue |
| `nb_questions` | smallint | non nul, `parties_nb_questions_ck` 1 à 10 | Une partie compte 10 questions au plus |
| `score` | integer | non nul, `parties_score_ck` de 0 à 30 × `nb_questions` | Une question rapporte 30 points au plus (10 plus un bonus de série plafonné à 20) |
| `jouee_le` | timestamptz | non nul, maintenant par défaut | |

Index `parties_utilisateur_langue_idx (utilisateur_id, langue)` : lecture du meilleur score.

### traductions_cache (F10)

Traduction d'un mot déjà obtenue de Claude, servie sans nouvel appel. Partagée entre utilisateurs : aucune colonne personnelle.

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `langue`, `lemme`, `phrase` | text | clé primaire `traductions_cache_pk`, FK `traductions_cache_langue_fk` | Le sens dépend de la phrase : même mot, autre phrase, autre traduction |
| `traduction` | text | non nul, `traductions_cache_traduction_non_vide` | |
| `nature` | text | non nul | |
| `cree_le` | timestamptz | maintenant par défaut | |

### consommations_claude (F10)

Une ligne par appel réussi à Claude, écrite après l'appel dans sa propre transaction. Base de l'estimation du budget : ce n'est pas le solde Anthropic.

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `id` | bigint | clé primaire, générée | |
| `utilisateur_id` | bigint | non nul, FK `consommations_claude_utilisateur_fk`, `ON DELETE CASCADE` | La dépense suit le compte |
| `modele` | text | non nul | Le prix dépend du modèle |
| `tokens_entree`, `tokens_sortie` | integer | `consommations_claude_tokens_positifs` ≥ 0 | |
| `cout_usd` | numeric(14, 8) | `consommations_claude_cout_positif` ≥ 0 | Coût estimé avec les prix de `docs/cle-api.md` |
| `cree_le` | timestamptz | maintenant par défaut | Dépense du mois civil |

Index `consommations_claude_utilisateur_date_idx (utilisateur_id, cree_le)` : dépense du mois.

### comptes_claude (F10)

Clé personnelle et budget mensuel. La clé est chiffrée par `pgp_sym_encrypt` (extension `pgcrypto`) avec `CLE_CHIFFREMENT` du `.env`, passé en paramètre SQL.

| Colonne | Type | Contraintes | Pourquoi |
|---|---|---|---|
| `utilisateur_id` | bigint | clé primaire `comptes_claude_pk`, FK `comptes_claude_utilisateur_fk`, `ON DELETE CASCADE` | Une ligne par compte |
| `budget_usd` | numeric(10, 2) | `comptes_claude_budget_positif` : plus de 0 et 10 000 au plus | Nul : pas de budget. L'API exige au moins 0,01 $, sinon l'arrondi à 2 décimales donnerait 0 |
| `cle_chiffree` | bytea | `comptes_claude_cle_complete` avec `fin_cle` | Jamais déchiffrée hors de l'appel à Claude, jamais renvoyée |
| `fin_cle` | text | `comptes_claude_fin_cle_4` : 4 caractères | Seule partie affichée : « se termine par …abcd » |

## Contraintes qui portent une règle

Les clés primaires (`*_pk`) et les clés étrangères simples (`*_fk`) suivent le même nommage. Les règles métier :

| Contrainte | Règle | Montrée par `db/demo/contraintes.sql` |
|---|---|---|
| `utilisateurs_email_unique` | Un compte par email | 1 |
| `utilisateurs_email_minuscules` | Email stocké en minuscules | |
| `niveaux_pk` | Un seul niveau par utilisateur et par langue | |
| `niveaux_niveau_valide` | Niveau A1, A2, B1, B2 ou C1 | 2 |
| `mots_langue_lemme_unique` | Un mot n'existe qu'une fois par langue | 3 |
| `mots_lemme_valide` | Forme de base non vide, en minuscules | |
| `pages_utilisateur_url_unique` | Une page apprise deux fois reste une seule ligne | |
| `mots_utilisateur_pk` | Un mot n'est enregistré qu'une fois par personne | |
| `mots_utilisateur_statut_valide` | Statut `a_apprendre` ou `connu` | |
| `mots_utilisateur_etape_valide` | Étape de révision de 0 à 5 | |
| `mots_utilisateur_traduction_si_a_apprendre` | Pas de mot à apprendre sans traduction | 4 |
| `mots_utilisateur_revision_si_a_apprendre` | Date de révision si et seulement si le mot est à apprendre | 5 |
| `mots_utilisateur_page_fk` | Son mot ne se rattache qu'à sa propre page | 6 |
| `mots_utilisateur_acquis_si_connu` | Un mot acquis est forcément connu (F13) | |
| `revisions_mot_utilisateur_fk` | On ne révise qu'un mot qu'on a enregistré | |
| `parties_score_ck` | Score de 0 à 30 × nombre de questions | 7 |
| `parties_nb_questions_ck` | De 1 à 10 questions par partie | |
| `comptes_claude_budget_positif` | Budget mensuel de plus de 0 à 10 000 $ (F10) | |
| `comptes_claude_cle_complete` | Clé chiffrée et fin de clé présentes ensemble (F10) | |
| `consommations_claude_tokens_positifs`, `consommations_claude_cout_positif` | Pas de consommation négative (F10) | |

## Relations

- `sessions`, `niveaux`, `pages` et `mots_utilisateur` → `utilisateurs`, `ON DELETE CASCADE` : supprimer un compte supprime ses données.
- `mots_utilisateur.mot_id` → `mots.id`, `ON DELETE RESTRICT` : un mot utilisé ne disparaît pas.
- `mots_utilisateur (page_id, utilisateur_id)` → `pages (id, utilisateur_id)`, `ON DELETE SET NULL (page_id)` : oublier une page garde les mots.
- `revisions` → `mots_utilisateur`, `ON DELETE CASCADE` : l'historique n'a pas de sens sans le mot.
- Toute colonne `langue` → `langues.code`, `ON DELETE RESTRICT`.

## Lectures agrégées

- Tableau de bord (F11) : `GET /tableau` lit `niveaux`, `mots_utilisateur` et `mots`, `parties`, `revisions` (7 derniers jours), une requête par bloc, toutes filtrées sur l'utilisateur de la session. Aucune écriture, aucun changement de schéma.
- Mots acquis (F13) : `count(*) FILTER (WHERE acquis_le IS NOT NULL)` par langue, dans la requête des mots du tableau de bord.

## Opérations transactionnelles

| Opération | Écritures | Pourquoi ensemble |
|---|---|---|
| Inscription (F01) | `utilisateurs`, `sessions` | Pas de compte créé avec une réponse en erreur |
| Enregistrer un mot (F03) | `mots`, `mots_utilisateur` | Pas de mot orphelin |
| Apprendre cette page (F05) | `pages`, `mots`, `mots_utilisateur`, jusqu'à 61 lignes | Une page « apprise » avec la moitié de ses mots serait fausse, sans que l'utilisateur le sache |
| Réviser (F06) | `revisions`, `mots_utilisateur` | L'historique et la prochaine date doivent raconter la même chose. Depuis F13, une réussite rend le mot acquis (`connu`, `acquis_le`) dans le même `UPDATE` |
| Finir un quiz (F09) | `parties`, puis `revisions` et `mots_utilisateur` pour chaque réponse, jusqu'à 21 écritures | Une partie enregistrée dont une partie des mots n'aurait pas avancé mentirait sur les révisions et le record. Test : `test_ca7_…` dans `api/tests/test_f09_quiz.py` |

Fichiers : inscription dans `api/app/routes/comptes.py`, enregistrement d'un mot dans `api/app/routes/mots.py`, page dans `api/app/routes/pages.py`, révision dans `api/app/routes/revisions.py` (SQL dans `api/app/depots/revisions.py`).

## Migrations

- Emplacement : `db/init.sql`, exécuté par PostgreSQL à la création du volume.
- Pas d'outil de migration : aucune donnée réelle n'existe et le projet dure un jour.
- Après un changement de schéma, recréer la base avec `docker compose down -v`, **ce qui efface les données locales**.
- Pour garder une base existante, lancer le script daté de `db/maj/`, par exemple `docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-parties.sql` (F09).
- F13 : `db/maj/2026-12-17-acquis.sql` ajoute `acquis_le` et `mots_utilisateur_acquis_si_connu`.
