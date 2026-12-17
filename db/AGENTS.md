# Base de données

Schéma PostgreSQL et scripts de démonstration pour l'oral. Le détail de chaque table est dans `docs/donnees.md`. Les tables de F01, F03 et F05 existent.

## Structure

- `init.sql` : schéma complet et langues de départ. Pas de données de test ici.
- `maj/` : scripts datés qui mettent à jour une base existante sans l'effacer (depuis F09).
- `demo/` : scripts lancés avec `psql` pour montrer les refus de PostgreSQL et l'annulation d'une transaction.

## Règles

- Nommer chaque contrainte, par exemple `niveaux_niveau_valide` : ce nom apparaît dans l'erreur montrée à l'oral.
- Toute clé étrangère précise son `ON DELETE`.
- Indexer les clés étrangères que la clé primaire ne couvre pas, si une requête s'en sert.
- Changer le schéma met à jour `docs/donnees.md` dans le même commit.
- Les scripts de `demo/` utilisent des comptes fictifs et ne laissent rien en base.

## Tests

- Commande : `docker compose run --rm tests`
- Chaque contrainte importante a un test qui la viole en SQL direct, sans passer par l'API, et vérifie son nom.

## Pièges

- Après un changement d'`init.sql`, recréer la base de test : `docker compose rm -sf db-tests`. Sinon elle garde l'ancien schéma et les tests échouent.
