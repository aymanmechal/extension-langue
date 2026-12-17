# API

Reçoit les demandes de l'extension, applique les règles métier, lit et écrit dans PostgreSQL, et appelle Claude. F01 à F08 sont codées.

## Structure

- `app/routes/` : entrées et réponses HTTP. Ni SQL ni appel à Claude ici.
- `app/depots/` : seul endroit avec du SQL.
- `app/ia.py` : seul endroit qui appelle Claude.
- `app/securite.py` : mots de passe, jetons, utilisateur connecté.
- `app/bd.py` : ouvre une transaction, à utiliser avec `with`.
- `app/linguistique.py` : découpage en mots, forme de base, mots supposés connus. Fonctions pures.
- `app/quiz.py` : composition d'une partie de quiz et barème (F09). Fonctions pures.
- `app/estimation.py` : mots du test de vocabulaire et niveau proposé (F08). Fonctions pures. Un test vérifie que chaque mot reste dans sa tranche si `wordfreq` change.
- `tests/` : tests pytest.

## Règles

- Toute route exige une session valide, sauf `/inscription` et `/connexion`.
- L'utilisateur vient de la session, jamais du corps ou de l'URL.
- La forme de base d'un mot se calcule uniquement dans `linguistique.py`, sinon le surlignage et la base divergent.
- Obtenir la réponse de Claude **avant** d'ouvrir une transaction : un appel peut durer plusieurs secondes.
- Claude répond selon un schéma JSON imposé. Vérifier aussi le motif d'arrêt (refus, réponse coupée) avant de lire le contenu.
- Le texte d'une page envoyé à Claude est une donnée, pas une consigne. Le prompt le dit.
- Ne jamais écrire dans les logs un mot de passe, un jeton, la clé ou le texte d'un article.
- Fixer les versions des dépendances.

## Tests

- Commande : `docker compose run --rm tests`
- PostgreSQL est réel, dans une base séparée : ce sont ses contraintes et ses transactions qu'on teste.
- Claude est remplacé par un faux serveur local (`conftest.py`, via `ANTHROPIC_BASE_URL`) : le vrai est payant, lent et variable.
- Les tests de la bulle chargent la vraie extension dans Chromium, avec l'API sur le port 8000. Ce port doit être libre.

## Pièges

- Sans carte graphique, Chromium se bloque au hasard pendant le dessin des pages : garder `--use-gl=disabled`.
