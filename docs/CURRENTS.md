# État du projet

**Commencer par [note-pour-ayman.md](note-pour-ayman.md)** : reprise sur le nouveau PC, clé API, décisions de la nuit, liste avant l'oral.

Le produit s'appelle **Mot à mot** (avant : AyTrad). Toutes les fonctionnalités F01 à F08 sont codées. Jamais essayé dans Chrome sous Windows ni avec le vrai Claude. F01 (compte et niveau) est terminée. F02 (traduire un mot) est close, mais jamais essayée avec le vrai Claude. F03 (enregistrer un mot) est close. F04 (surligner) est close. F05 (apprendre cette page) et F06 (réviser) sont closes. F07 (à mon niveau) et F08 (test de vocabulaire) sont closes. Le test de F07 qui semblait faux est corrigé (voir Imprévus). Voir [AGENTS.md](../AGENTS.md), [projet](projet.md), [architecture](architecture.md) et [features.json](features.json).

## Reprise

- **Échéance : oral le jeudi 17 décembre 2026, entre 15 h et 17 h.** Plus de nouvelle fonctionnalité après jeudi midi.
- Prochaine étape : le propriétaire suit la section 1 de `note-pour-ayman.md` (nouveau PC, clé, essai dans Chrome), puis la liste « Avant l'oral ».
- Preuves pour F01 et F02 (2026-12-16) : 188 tests passés (F01 à F05) et lint propre dans Docker. Contrôle indépendant : F01 OK et close ; F02 KO trois fois, puis OK et close ; F03 et F04 OK et closes ; F05 à contrôler. Un compte, son niveau et un mot enregistré survivent à `docker compose down` puis `up`. Jamais essayé dans Chrome sous Windows ni avec le vrai Claude.
- Version finale de la nuit (2026-12-17, Windows sans Docker, PostgreSQL local) : 246 tests passés, seul échec le cas SVG connu de F02, lint propre.
- Preuves pour F07 et F08 (2026-12-16, Windows sans Docker, PostgreSQL local) : 245 tests passés, 2 échecs connus (cas SVG de F02, test de F07 qui semble faux), lint propre.
- Environnement constaté le 2026-12-16 : WSL 2, Docker 28.2.2, Docker Compose 2.40.3. Dépôt Git local créé l'après-midi. Chrome est installé côté Windows.

### Décisions

- 2026-12-17 : nom **Mot à mot**, demandé par le propriétaire. Logo gardé (A commun et bulle corail), validé par le propriétaire. Icônes renommées `extension/icones/logo-*`.
- 2026-12-17 : positionnement face à Google Traduction : slogan « Lis en VO. Garde les mots. », description du manifeste, phrase sur l'écran de connexion, section « Comment ça marche » dans les options, tableau dans le README, `docs/pitch-oral.md`. Raison : le propriétaire attend la question « ça sert à quoi, alors que Google Traduction existe ? ». Textes écrits par l'agent, à relire.
- 2026-12-17 : le propriétaire héberge la clé API (pas de clé par utilisateur pour l'instant). Modèle réglable par `CLAUDE_MODELE` ; `.env.example` conseille `claude-haiku-5-5`, environ 40 fois moins cher qu'Opus 5.5. Le code garde Opus 5.5 par défaut, car `test_ca1_claude_recoit_le_mot_et_sa_phrase` (F02) l'exige. Haiku 5.5 jamais essayé avec une vraie clé. Prise par l'agent, à relire.
- 2026-12-17 : « Apporte ta clé » (choix du fournisseur par l'utilisateur, F09) reporté après l'oral. Rien n'est codé.

- 2026-12-16 : F07, réécriture limitée à 5 000 caractères (refus clair au-delà, jamais de coupe), pourcentages comptés sur chaque occurrence de mot, vue de lecture dans un onglet de l'extension plutôt que dans la page. Raison : Chrome coupe une demande après 30 secondes ; un onglet séparé laisse la page d'origine intacte. Prise par l'agent, à relire par le propriétaire.
- 2026-12-16 : F08, test de 36 mots dans les options : 6 mots choisis à la main par tranche de la règle unique (A1 à C1) et 6 mots inventés, dans l'ordre alphabétique. Score de chaque tranche corrigé par les mots inventés cochés ; une tranche est réussie à 50 %. Le niveau proposé n'est enregistré qu'au clic sur « Choisir ». Raison : le test reprend la règle unique du mot connu, donc le niveau proposé correspond à ce que le surlignage suppose connu. Prise par l'agent, à relire par le propriétaire.
- 2026-12-16 : nom « AyTrad » mis dans le README, `AGENTS.md`, `docs/projet.md`, le manifeste et le popup, d'après le nom du dépôt et le logo proposé. Prise par l'agent, à confirmer par le propriétaire.
- 2026-12-16 : le détecteur du skill impeccable signale la police Instrument Sans et le fond crème. Gardés : tous deux sont imposés par la DA « Ay » (`ma-da/DA.md`).

- 2026-12-16 : F06, fiche validée et interface du popup choisie (compteur, bouton « Réviser », carte, « Voir la réponse »). `GET /revisions` mélange les deux langues, les plus en retard d'abord ; un mot pas encore dû peut être révisé. Après « Je ne savais pas », l'étape 0 revient le lendemain (intervalles 1, 1, 3, 7, 14, 30 jours pour les étapes 0 à 5). Raison : fiche suivie au plus simple. Prise par l'agent, à relire par le propriétaire.
- 2026-12-16 : sans Docker, chaque agent lance les tests sur sa propre base `*_test` du PostgreSQL local : deux suites sur la même base se vident mutuellement leurs comptes. Prise par l'agent, à relire par le propriétaire.

- 2026-12-16 : clé Claude facultative, à la demande du propriétaire. La contrainte « pas de mot à apprendre sans traduction » reste : sans clé, l'utilisateur écrit la sienne. F06 n'appellera pas Claude, donc marchera aussi sans clé.
- 2026-12-16 : F01 et F02 closes sans preuve Git que leurs tests sont restés intacts. Accepté par le propriétaire.
- 2026-12-16 : anglais et espagnol dès la P1, pour des lecteurs francophones. Choix du propriétaire.
- 2026-12-16 : niveau déclaré de A1 à C1, avec des liens vers des tests. Le test intégré passe en P3 (F08), faute de temps.
- 2026-12-16 : API en Python et extension sans compilation. Les outils linguistiques existent en Python, et rien n'est à compiler.
- 2026-12-16 : Claude Opus 5.5 pour traduire et réécrire. Choix du propriétaire, pour la qualité.
- 2026-12-16 : comptes avec mot de passe, pour montrer l'isolation des données à l'oral.
- 2026-12-16 : F05 est limitée à 30 mots par clic, pour garder un appel à Claude court et une quantité de mots apprenable.
- 2026-12-16 : le test du Cervantes n'est pas proposé, son site ne répondait pas lors de la vérification.

- 2026-12-16 : DA « Ay » appliquée à toute l'interface (popup, options, bulle, surlignage, révision, « À mon niveau »). Le surlignage passe du jaune au corail doux de la DA. Le bouton principal de la bulle (« Apprendre ») est en corail. La bulle utilise le verre dépoli, autorisé par la DA pour une bulle. Raison : demande du propriétaire d'appliquer sa DA. Prise par l'agent, à relire par le propriétaire.
- 2026-12-16 : logo AyTrad **proposé**, pas adopté : le A commun et une bulle de dialogue corail au cœur (traduire dans la phrase). Fichiers dans `extension/icones/`. La DA exige qu'Ayman valide l'élément corail. Prise par l'agent, à relire par le propriétaire.

### Imprévus

- 2026-12-17 : premier contrôle de F05 KO, avec 188 tests verts. Quatre défauts non couverts : mots d'un compte visibles par le suivant dans le popup, `article` caché lu, mots rares hors des 30 000 classés triés dans l'ordre du texte, mot coupé par une balise non surligné. Corrigés avec des tests ajoutés, sans toucher aux tests validés. La fiche précise désormais « `article` visible ».

- 2026-12-17 : contrôle indépendant de F07 et F08 (session neuve, les sous-agents bloquaient ou manquaient de quota) : OK pour les deux. Remarques corrigées : tri alphabétique du test espagnol sans les accents (`estimation.py`), message « clé manquante » qui ne parle plus de traduction pour « Apprendre cette page » et « À mon niveau » (`main.py`). Non corrigé : pour un 409, le popup renvoie aux options par le bouton « Régler mes niveaux » déjà présent, pas automatiquement. Le propriétaire doit confirmer son accord pour la correction du test de F07.

- 2026-12-17 : contrôle indépendant de F05 et F06 : OK pour les deux. Remarques mineures corrigées dans `popup.js` : le compteur de révisions se met à jour après « Apprendre cette page », une erreur de `GET /revisions` s'affiche, et un mot retiré entre-temps (404) ne bloque plus la carte. Précision dans `docs/donnees.md`.

- 2026-12-16 : `test_la_reecriture_s_ouvre_puis_se_ferme_sans_toucher_l_article` (F07) semble faux, donc non modifié. Il attend « 88 % » alors que « b » de la balise `<b>` affichée en clair compte comme un mot connu (90 %), et il attend la fermeture de l'onglet après qu'elle a eu lieu. Avec « 90 % » et `expect_event("close")` autour du clic, il passe (essai sur une copie). Corrigé le 2026-12-17, après la demande du propriétaire de finir l'extension (prise par l'agent pour un accord, à confirmer). Détail dans la fiche F07.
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
- [x] Propriétaire : nom choisi, « Mot à mot »
- [x] Lancer les conteneurs pour la première fois, puis corriger la section « Commandes » d'`AGENTS.md`
- [x] Créer `.gitignore` (avec `.env`) et `.env.example` avant le premier commit de code
- [x] Décider de la longueur maximale d'un article pour F07 (5 000 caractères, à relire)
- [x] Décider de l'interface de F08 (à relire)
- [x] Corriger le test de F07 qui semblait faux (à confirmer par le propriétaire)
- [x] Écrire le `README.md` demandé par la consigne
- [ ] Choisir et tester l'article de la démo

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire du projet (2026-12-16)
- [ ] Tests P1 validés **avant** l'implémentation : F01 à F05 validés
- [ ] F01 et F02 : mise en page du popup, des options et de la bulle validée par le propriétaire, dans Chrome sous Windows
- [ ] Essai du parcours P1 dans Chrome sous Windows
- [ ] Qualité des traductions vérifiée sur un vrai article en anglais et un en espagnol

- [x] Propriétaire : logo validé (`extension/icones/logo.svg`)
- [ ] Propriétaire : valider le rendu de la DA et les textes de marque dans Chrome

## BUGS

Aucun.
