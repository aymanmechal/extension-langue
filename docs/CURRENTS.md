# État du projet

Rien n'est encore utilisable. F01 (compte et niveau) est terminée. F02 (traduire un mot) est close, mais jamais essayée avec le vrai Claude. F03 (enregistrer un mot) est close. F04 (surligner) est close. F05 (apprendre cette page) est codée et corrigée après un premier contrôle KO, à recontrôler. F06 à F08 n'ont ni tests ni code. Voir [AGENTS.md](../AGENTS.md), [projet](projet.md), [architecture](architecture.md) et [features.json](features.json).

## Reprise

- **Échéance : oral le jeudi 17 décembre 2026, entre 15 h et 17 h.** Plus de nouvelle fonctionnalité après jeudi midi.
- Prochaine étape : faire recontrôler F05. Essayer F02 avec une vraie clé Claude.
- 2026-12-17 : 194 tests passés (dont 6 nouveaux dans `test_f05_controle.py`). Lint lancé depuis `/mnt/e` : seule la règle `EXE002` échoue, car WSL montre les fichiers Windows comme exécutables ; `ruff check --extend-ignore EXE002 .` et `ruff format --check .` sont propres.
- Preuves pour F01 et F02 (2026-12-16) : 188 tests passés (F01 à F05) et lint propre dans Docker. Contrôle indépendant : F01 OK et close ; F02 KO trois fois, puis OK et close ; F03 et F04 OK et closes ; F05 à contrôler. Un compte, son niveau et un mot enregistré survivent à `docker compose down` puis `up`. Jamais essayé dans Chrome sous Windows ni avec le vrai Claude.
- Environnement constaté le 2026-12-16 : WSL 2, Docker 28.2.2, Docker Compose 2.40.3. Dépôt Git local créé l'après-midi. Chrome est installé côté Windows.

### Décisions

- 2026-12-16 : clé Claude facultative, à la demande du propriétaire. La contrainte « pas de mot à apprendre sans traduction » reste : sans clé, l'utilisateur écrit la sienne. F06 n'appellera pas Claude, donc marchera aussi sans clé.
- 2026-12-16 : F01 et F02 closes sans preuve Git que leurs tests sont restés intacts. Accepté par le propriétaire.
- 2026-12-16 : anglais et espagnol dès la P1, pour des lecteurs francophones. Choix du propriétaire.
- 2026-12-16 : niveau déclaré de A1 à C1, avec des liens vers des tests. Le test intégré passe en P3 (F08), faute de temps.
- 2026-12-16 : API en Python et extension sans compilation. Les outils linguistiques existent en Python, et rien n'est à compiler.
- 2026-12-16 : Claude Opus 5.5 pour traduire et réécrire. Choix du propriétaire, pour la qualité.
- 2026-12-16 : comptes avec mot de passe, pour montrer l'isolation des données à l'oral.
- 2026-12-16 : F05 est limitée à 30 mots par clic, pour garder un appel à Claude court et une quantité de mots apprenable.
- 2026-12-16 : le test du Cervantes n'est pas proposé, son site ne répondait pas lors de la vérification.

### Imprévus

- 2026-12-17 : premier contrôle de F05 KO, avec 188 tests verts. Quatre défauts non couverts : mots d'un compte visibles par le suivant dans le popup, `article` caché lu, mots rares hors des 30 000 classés triés dans l'ordre du texte, mot coupé par une balise non surligné. Corrigés avec des tests ajoutés, sans toucher aux tests validés. La fiche précise désormais « `article` visible ».
- 2026-12-16 : un test ajouté par l'agent échoue, `test_une_image_ou_un_bouton_separe_les_mots` (cas SVG). Son attente est fausse : sans espace autour de l'icône, Chromium sélectionne « bankopens ». Le propriétaire a accepté d'ajouter une espace après l'icône.
- 2026-12-16 : la fiche F03 ajoute `statut` à `POST /traductions`, mais `test_ca1_claude_recoit_le_mot_et_sa_phrase` (F02) exige exactement quatre champs. Le propriétaire accepte d'ajouter `"statut": None` à ce résultat attendu, avec F03.
- 2026-12-16 : l'image `python:3.12-slim` n'a pas `libatomic1`, exigée par Playwright. Ajoutée dans `api/Dockerfile`.
- 2026-12-16 : Docker Compose et Git toujours absents à 13 h. Les tests de F02 ont été écrits avant la clôture de F01, pour ne pas perdre l'après-midi.
- 2026-12-16 : le projet démarre la veille de l'oral. La P1 est réduite à ce que l'oral exige. F06 et F07 passent en P2.

## TODO

- [x] Propriétaire : installer Docker Compose et donner accès à Docker à son compte
- [x] Propriétaire : créer le dépôt Git local
- [x] Propriétaire : créer le dépôt Git distant
- [ ] Propriétaire : créer une clé API Claude avec du crédit et la mettre dans `.env`
- [x] Propriétaire : relire et valider les fiches P1 dans `docs/features/`
- [ ] Propriétaire : choisir le nom du projet (remplacer `[Nom du projet]`)
- [x] Lancer les conteneurs pour la première fois, puis corriger la section « Commandes » d'`AGENTS.md`
- [x] Créer `.gitignore` (avec `.env`) et `.env.example` avant le premier commit de code
- [ ] Décider de la longueur maximale d'un article pour F07
- [ ] Décider de l'interface de F08
- [x] Écrire le `README.md` demandé par la consigne
- [ ] Choisir et tester l'article de la démo

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire du projet (2026-12-16)
- [ ] Tests P1 validés **avant** l'implémentation : F01 à F05 validés
- [ ] F01 et F02 : mise en page du popup, des options et de la bulle validée par le propriétaire, dans Chrome sous Windows
- [ ] Essai du parcours P1 dans Chrome sous Windows
- [ ] Qualité des traductions vérifiée sur un vrai article en anglais et un en espagnol

## BUGS

Aucun.
