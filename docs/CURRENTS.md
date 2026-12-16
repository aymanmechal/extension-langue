# État du projet

F01 à F08 sont codées et closes, chacune après un contrôle indépendant OK. Il reste à les essayer dans Chrome sous Windows et avec une vraie clé Claude. Voir [AGENTS.md](../AGENTS.md), [projet](projet.md), [architecture](architecture.md) et [features.json](features.json).

## Reprise

- **Échéance : oral le jeudi 17 décembre 2026, entre 15 h et 17 h.** Plus de nouvelle fonctionnalité après jeudi midi.
- Prochaine étape : faire contrôler F05. Essayer F02 avec une vraie clé Claude.
- Preuves pour F01 et F02 (2026-12-16) : 188 tests passés (F01 à F05) et lint propre dans Docker. Contrôle indépendant : F01 OK et close ; F02 KO trois fois, puis OK et close ; F03 et F04 OK et closes ; F05 à contrôler. Un compte, son niveau et un mot enregistré survivent à `docker compose down` puis `up`. Jamais essayé dans Chrome sous Windows ni avec le vrai Claude.
- Environnement constaté le 2026-12-16 : WSL 2, Docker 28.2.2, Docker Compose 2.40.3. Dépôt Git local créé l'après-midi. Chrome est installé côté Windows.

### Décisions

- 2026-12-16 soir : Docker et WSL absents sur ce PC. Les tests ont tourné sur un PostgreSQL 17 portable (port 5433) et un venv Python 3.12 hors du dépôt : 247 passés. Un seul échec, propre à Chromium sous Windows : `test_f02_phrase.py`, cas svg, qui passe sous Docker. À relancer avec `docker compose run --rm tests` avant l'oral.
- 2026-12-16 soir : à la demande du propriétaire (« fais tout, ne me demande rien »), l'agent a validé les fiches et les tests de F06 à F08 par délégation. Le contrôle indépendant a donné : F05, F06 et F07 OK ; F08 KO puis OK après correction. Limite connue de F08 : « https » figure encore dans la tranche B2 anglaise.

- 2026-12-16 : sans clé Claude, les actions autres que la traduction d'un mot (« Apprendre cette page », « À mon niveau ») affichent « Claude indisponible : clé Claude manquante dans .env. ». Raison : « Traduction indisponible » ne correspondait pas à la réécriture. Prise par l'agent, à relire par le propriétaire.

- 2026-12-16 : F08, liste de mots fixe calculée par l'API à partir des mêmes fréquences que la règle du mot connu (5 mots par tranche, 3 mots inventés). Tranche acquise à 4 mots sur 5 ; chaque mot inventé coché retire un niveau. Le test vit dans la page des options. Raison : interface la plus simple, sans liste à maintenir. Prise par l'agent, à relire par le propriétaire.

- 2026-12-16 : F07, réécriture limitée à 5 000 caractères (refus clair au-delà, jamais de coupe), pourcentages comptés sur chaque occurrence de mot, vue de lecture dans un onglet de l'extension plutôt que dans la page. Raison : Chrome coupe une demande après 30 secondes ; un onglet séparé laisse la page d'origine intacte. Prise par l'agent, à relire par le propriétaire.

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
- [x] Nom du projet : AyTrad (nom du dépôt et du logo). Choix de l'agent, à relire par le propriétaire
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

- [ ] Propriétaire : valider le logo proposé (`extension/icones/aytrad.svg`) et le rendu de la DA dans Chrome

## BUGS

Aucun.
