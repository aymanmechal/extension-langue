# Démarrer le projet

<!-- Procédure suivie une seule fois, quand AGENTS.md contient encore des {{…}}.
Le propriétaire du projet parle de son idée, l'agent pose les questions puis remplit toute la doc. -->

N'écris **aucun code applicatif** pendant cette procédure : elle ne prépare que la méthode et la documentation.

## 1. Comprendre le projet

- Si un fichier de consigne, de sujet ou de notes existe dans le dossier, lis-le d'abord. Ne redemande pas ce qu'il dit déjà.
- Reformule le projet en 3 lignes : problème, utilisateur, solution.
- Pose ensuite les questions qui manquent, en une ou deux fois :
  1. Nom du projet (ou « à choisir plus tard » : garder `[Nom du projet]`).
  2. Contraintes imposées (cours, client, techno, délai, démo).
  3. Stack : imposée, préférée, ou « tu proposes » (alors proposer une stack simple et connue, avec une ligne de justification par choix).
  4. Données persistantes : oui ou non.
  5. Les fonctionnalités imaginées, même en vrac.
- Propose le découpage :
  - fonctionnalités `F01`, `F02`…, classées P1, P2 et P3, chacune avec une phrase de résultat visible et ses dépendances ;
  - modules de code (dossiers).
- **Attends la validation avant d'écrire.**

## 2. Remplir la documentation

Remplace **tous** les `{{…}}`. Un champ inconnu devient `À décider`, avec une ligne dans la TODO de `docs/CURRENTS.md`.

- **`AGENTS.md`** :
  - nom, pitch et règles invariantes propres au projet ;
  - commandes, marquées « à vérifier » tant que le code n'existe pas ;
  - moins de 120 lignes.
- **`docs/projet.md`** : problème, utilisateurs, périmètre P1/P2/P3, contraintes, critères de réussite, scénario de démo.
- **`docs/architecture.md`** : vue d'ensemble, stack justifiée, table des modules, arborescence prévue, table « Fonctionnalités → code », flux principaux.
- **`docs/donnees.md`** : tables, contraintes et leur raison, opérations transactionnelles. Sans données persistantes, supprimer ce fichier et sa ligne dans `AGENTS.md`.
- **`docs/features.json`** : une ligne par fonctionnalité, au format `{ "id": "F01-nom", "priority": "P1", "spec": "docs/features/F01-nom.md", "description": "…", "passes": false }`.
- **`docs/features/Fxx-nom.md`** : une fiche par fonctionnalité, à partir de `docs/_modeles/feature.md`.
  - Statut : **brouillon**.
  - Les fiches P1 sont détaillées : règles, critères d'acceptation testables, cas d'erreur.
  - Les fiches P2 et P3 peuvent rester courtes.
  - La « Carte du code » reste vide : elle se remplit pendant l'implémentation.
- **Chaque module prévu** :
  - `<dossier>/AGENTS.md`, à partir de `docs/_modeles/module.md` ;
  - `<dossier>/CLAUDE.md`, qui contient seulement `@AGENTS.md`.
- **`docs/CURRENTS.md`** : prochaine étape, TODO et validations réelles.

## 3. Vérifier puis rendre la main

- `docs/features.json` est un JSON valide, et chaque chemin `spec` existe.
- Aucun `{{` ne reste dans le projet, en dehors de `docs/_modeles/`.
- `AGENTS.md` fait moins de 120 lignes et chaque chemin qu'il cite existe.
- Termine par :
  - l'arborescence créée ;
  - les décisions laissées au propriétaire ;
  - la prochaine action : « relis et valide les fiches P1 ».
