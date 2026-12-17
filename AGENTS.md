# Mot à mot

<!-- Notes pour les humains (les commentaires HTML ne sont pas envoyés à l'agent).
Ce fichier est une CARTE, pas un manuel : environ 100 lignes, 200 au maximum.
- N'écrire que ce que l'agent ne peut pas deviner en lisant le code.
- Des consignes vérifiables (« lancer npm test »), jamais vagues (« bien tester »).
- Le détail vit dans docs/ ; ici, seulement le chemin pour le trouver.
- Ajouter une ligne dans « Pièges connus » quand l'agent fait deux fois la même erreur.
- Une règle qui ne doit JAMAIS être enfreinte doit aussi être imposée par un outil (test, hook, CI). -->

Extension Chrome pour progresser en anglais ou en espagnol en lisant le web qu'on lit déjà. On double-clique sur un mot pour le traduire dans sa phrase, on l'enregistre, il est surligné partout, puis on le révise.
Stack : extension Manifest V3 en JavaScript sans compilation, API FastAPI, PostgreSQL, Claude (Opus 5.5 par défaut dans le code, Haiku 5.5 conseillé dans `.env` par `CLAUDE_MODELE`), Docker Compose.

## Lire le minimum : routage par tâche

La documentation est rangée pour que tu ne lises **que ce qui sert la tâche**. Ne parcours pas tout le dépôt.

| Tâche | Lire, dans cet ordre | Ne pas lire |
|---|---|---|
| Reprendre le travail | `docs/CURRENTS.md`, puis `docs/PLAN.md`, puis `docs/features.json` | les autres fiches |
| Vue d'ensemble des specs (périmètres, exigences transverses, traçabilité) | `docs/specifications.md` | les fiches, sauf celle de la tâche |
| Travailler sur la fonctionnalité Fxx | `docs/features/Fxx-*.md` (sa section « Carte du code » donne les fichiers exacts), puis le `AGENTS.md` du module concerné | les fiches des autres fonctionnalités |
| Comprendre où vit le code | `docs/architecture.md` | le code entier |
| Toucher au schéma de données | `docs/donnees.md` | |
| Pourquoi une décision passée, quels imprévus | `docs/journal.md` | |
| Question produit (pourquoi, pour qui, démo) | `docs/specifications.md`, puis `docs/projet.md` | |
| Clé Claude, modèle, coûts | `docs/cle-api.md` | |
| Mise en ligne, Chrome Web Store | `docs/publication.md` | |
| Préparer l'oral | `docs/oral/pitch.md`, `consigne.md` | |
| Exigences du cours, livrables, oral | `consigne.md` | |
| Nouvelle fonctionnalité | `docs/_modeles/feature.md`, `docs/specifications.md` (choisir son périmètre), puis `docs/architecture.md` | |
| Nouveau module ou dossier de code | `docs/_modeles/module.md` | |

Si une information manque dans ces documents, cherche-la avec une recherche ciblée (nom de fichier, symbole), puis **ajoute-la au bon document** pour la prochaine fois.

## Commandes

<!-- À vérifier dès que le squelette existe. Une commande fausse est pire que pas de commande. -->

Vérifiées le 2026-12-17 avec Docker Compose (253 tests passés), sauf le chargement dans Chrome sous Windows.

- Installer : copier `.env.example` en `.env`, remplir les valeurs, puis `docker compose build`
- Lancer en local : `docker compose up`, puis charger `extension/` dans `chrome://extensions` (mode développeur)
- Tous les tests : `docker compose run --rm tests`
- Un seul test : `docker compose run --rm tests pytest tests/test_xxx.py -k nom`
- Lint et format : `docker compose run --rm tests sh -c "ruff check . && ruff format --check ."`
- Depuis un dossier Windows monté dans WSL (`/mnt/...`), tous les fichiers paraissent exécutables : ajouter `--extend-ignore EXE002` à `ruff check`.

## Règles invariantes

Si une tâche semble contredire l'une de ces règles, s'arrêter et demander au propriétaire du projet.

- Aucun secret dans le dépôt. `.env.example` reste à jour.
- N'ajouter une dépendance que si elle apporte une valeur nette, et justifier l'ajout dans le commit.
- La clé Claude reste dans l'API. Elle n'apparaît jamais dans `extension/`, dans une réponse ou dans un log.
- Toute requête SQL sur des données personnelles filtre sur l'utilisateur de la session, jamais sur un identifiant envoyé par le client.
- Les valeurs SQL passent par des paramètres, jamais par concaténation.
- Aucun appel à Claude pendant une transaction ouverte.
- Le texte venu d'une page web ou de Claude n'est pas fiable : l'afficher avec `textContent`, jamais `innerHTML`.
- Une règle d'intégrité est portée par une contrainte PostgreSQL nommée, pas seulement par l'API.
- Les tests n'appellent jamais le vrai Claude : il est payant et variable.

## Méthode de travail

Développement piloté par les specs. Le propriétaire du projet pilote, l'agent exécute. **Une seule fonctionnalité à la fois.**

1. **Fiche** : toute fonctionnalité a sa fiche `docs/features/Fxx-nom.md` (modèle : `docs/_modeles/feature.md`), une ligne dans `docs/features.json` et une place dans son périmètre et la table de traçabilité de `docs/specifications.md`. On n'implémente qu'une fiche au statut « validée ».
2. **Tests d'abord** : écrits à partir des critères d'acceptation de la fiche, **avant** le code, puis validés par le propriétaire du projet.
3. **Code** : il satisfait la fiche et ses tests, rien de plus. Respecter les frontières décrites dans `docs/architecture.md`.
4. **Vérification** : relancer toute la suite de tests, puis vérifier le parcours de bout en bout comme un utilisateur.
5. **Mise à jour de la doc** (dans le même commit que le code) :
   - la section « Carte du code » de la fiche liste les fichiers créés ou modifiés, avec leur rôle en une ligne ;
   - `docs/architecture.md` si un module, une route ou un flux a changé ;
   - `docs/donnees.md` si le schéma a changé.
6. **Contrôle indépendant** : faire vérifier la fonctionnalité par le sous-agent `verificateur` (`.claude/agents/verificateur.md`), qui n'a pas écrit le code. Corriger jusqu'à son verdict « OK ». Si l'outil n'a pas de sous-agents, faire ce contrôle dans une session neuve.
7. **Clôture** : seulement après le « OK », passer `passes` à `true` dans `docs/features.json`. Dans ce fichier, **ne modifier que le champ `passes`**.

**Interdit :** modifier ou supprimer un test, ou un résultat attendu, pour faire passer du code. Si un test ou une fiche semble faux, s'arrêter et le signaler.

## Reprise du travail

- **Début de session** :
  - `git status` et `git log --oneline -15` ;
  - lire `docs/CURRENTS.md` et `docs/features.json` ;
  - lancer les tests pour détecter un état cassé **avant** de commencer autre chose.
- S'appuyer sur le dépôt, jamais sur l'historique des conversations.
- **Fin de session** : code propre et testé, `docs/CURRENTS.md` à jour, travail commité.
- Un imprévu ou une décision non visible dans le code va à la fin de `docs/journal.md` (date, décision, raison). `docs/CURRENTS.md` ne garde que l'état actuel, les prochaines étapes, la TODO, les validations et les bugs.

## Principes

- KISS, DRY et YAGNI avec discernement. Pas d'abstraction prématurée.
- Préférer des technologies stables et connues.
- Proposer une amélioration de la fiche quand elle apporte une vraie valeur, sans l'implémenter avant validation.
- Le propriétaire du projet valide la mise en page et le rendu visuel.

## Pièges connus

- Ne jamais lancer deux suites de tests en même temps sur la même base : elles se vident mutuellement leurs comptes.
- Dans WSL sur `/mnt/...`, `ruff check` signale EXE002 sur tous les fichiers : faux positif, voir « Commandes ».
- Après un changement de `db/init.sql`, recréer la base de test : `docker compose rm -sf db-tests`. Sinon, un conteneur `db-tests` déjà lancé garde l'ancien schéma (29 échecs F09 le 2026-12-17).

<!-- Une ligne par erreur commise deux fois, ou par particularité non évidente. -->

## Git

- Le propriétaire du projet crée les dépôts local et distant.
- Après chaque étape cohérente et vérifiée, un commit au message explicite, avec uniquement les modifications de la tâche. Pousser vers la branche suivie si elle existe.
- Si le push échoue, signaler la cause et ce qui reste à pousser. Ne jamais forcer un push.
