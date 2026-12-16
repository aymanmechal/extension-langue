# Consigne du prof

Source : Notion « Extension Chrome/Firefox et BDD - v2 » (Geoffroy Ladrat).

## Le sujet

- Développer une **extension Chrome ou Firefox** qu'on aurait envie d'utiliser au quotidien. Sujet libre.
- Le projet doit **justifier une base de données relationnelle**.
- L'extension passe par **une API** pour lire et écrire dans **PostgreSQL**. Langage et outils libres.
- Le tout se lance avec **Docker Compose**.

## Intégrité

- Définir les contraintes et les clés étrangères adaptées.
- Essayer d'enfreindre une règle **directement en SQL**, sans passer par l'API, puis montrer que PostgreSQL refuse et quelle contrainte est en cause.

## Transactions

- Une fonctionnalité fait **plusieurs écritures dans une même transaction**.
- Expliquer pourquoi elles doivent toutes réussir ensemble.
- Provoquer une erreur après la première écriture, puis vérifier que **rien n'a été conservé**. Exemple du prof : « le 12ᵉ onglet échoue ».

## IA et tests

- L'IA est encouragée, mais chacun doit maîtriser tout le périmètre et l'architecture.
- Il faut une vraie méthode de travail avec les agents (SDD par exemple). Les specs et les tâches sont consignées dans le dépôt, pour qu'un binôme ou un nouvel agent puisse reprendre le travail sans relire les conversations.
- Les **tests automatisés sont écrits à partir des specs, avant de déléguer le développement**.
- On relance les tests après chaque modification, et on **n'autorise jamais l'agent à modifier le résultat attendu** pour faire passer son code.

## Organisation

- Seul ou en binôme : 3,5 jours de développement, puis une demi-journée de finitions et d'oral.
- Oral le jeudi de 15 h à 17 h.
- Des **événements aléatoires** peuvent survenir et obliger à revoir les priorités.
- Le travail se fait dans un **projet Claude Code vanilla**.

## Livrables (dépôt Git)

- [ ] Code source de l'extension et de l'API
- [ ] Tests automatisés
- [ ] `docker-compose.yml` et scripts d'initialisation de la base
- [ ] Schéma relationnel de la base
- [ ] README : configuration, lancement, installation de l'extension, lancement des tests, exemple de configuration sans secrets (`.env.example`)
- [ ] Documents de travail avec les agents : specs, instructions, tâches

## Oral

- Démonstration complète à partir d'une action utilisateur, puis présentation de l'architecture et du modèle relationnel.
- Montrer la **persistance**, la **sécurité** et l'**intégrité** des données.
- Présenter rapidement les tests, la méthode de travail avec l'IA et la façon dont les imprévus ont été gérés.
- **Chacun doit pouvoir expliquer et justifier tous ses choix.**
