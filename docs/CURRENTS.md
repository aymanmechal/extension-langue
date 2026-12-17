# État du projet

## État actuel

- **Mot à mot** : F01 à F09 codées, contrôlées OK par le vérificateur et closes dans [features.json](features.json). F09 = quiz ludique.
- Branche retenue : `final` (travail de la nuit, correctifs F05 du matin, documentation, F09). Historique et raisons : [journal.md](journal.md).
- Preuve du 2026-12-17 à 12 h 50 : 287 tests passés dans Docker (`docker compose run --rm tests`), lint propre.
- Clé Claude essayée en vrai le 2026-12-17 (Opus 5.5, réponse 200). Parcours jamais essayé dans Chrome sous Windows.

Entrée des specs : [specifications.md](specifications.md). Règles et méthode : [AGENTS.md](../AGENTS.md).

## Prochaines étapes

- **Oral le jeudi 17 décembre 2026, de 15 h à 17 h.** Plus de nouvelle fonctionnalité après midi, sauf F09 si elle est contrôlée OK à temps.
- Essayer le parcours complet dans Chrome avec la vraie clé (README, « Installer l'extension »). Si la traduction échoue avec `BadRequestError` dans `docker compose logs api`, mettre `CLAUDE_MODELE=claude-opus-5-5` dans `.env`, puis `docker compose up -d`.
- Préparer la démo : [projet.md](projet.md) (section Démo) et [oral/pitch.md](oral/pitch.md).

## TODO

- [x] Propriétaire : créer une clé API Claude avec du crédit et une limite de dépense, la mettre dans `.env` ([cle-api.md](cle-api.md))
- [ ] Relancer les tests après la refonte du tableau de bord et le menu commun (non lancés, Docker absent) : `docker compose run --rm tests pytest tests/test_f11_tableau_page.py tests/test_f11_controle.py tests/test_f13_acquis_page.py tests/test_f09_quiz_page.py tests/test_f08_options.py tests/test_f10_options.py`, puis commiter
- [ ] Choisir et tester l'article de la démo : un article en anglais avec un mot à double sens (« bank », « fair », « match »)
- [ ] Faire des captures d'écran de secours : bulle, surlignage, révision, « À mon niveau », options
- [ ] Relire `docs/oral/pitch.md`
- [ ] Répéter les deux scripts SQL de la démo (README, « Montrer l'intégrité et les transactions »)
- [ ] Fusionner la branche retenue dans `main` si on veut montrer `main`
- [x] F09 : fiche, tests, code, contrôle, puis clôture
- [ ] F10 (branche `claude`) : cache, modèle rapide, clé perso chiffrée, budget estimé ; codée et verte (325 tests), contrôle indépendant à faire. Ajouter `CLAUDE_MODELE_MOT` et `CLE_CHIFFREMENT` au `.env`, puis lancer `db/maj/2026-12-17-claude.sql` sur la base existante
- [ ] Après l'oral : remplacer la clé Claude (elle a circulé dans une conversation)
- [ ] Propriétaire : relire deux précisions de la fiche F09 (bouton « Écouter » caché avant la réponse pour la question « mot », touches 1 à 4)

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire (2026-12-16)
- [x] Logo validé par le propriétaire (`extension/icones/logo.svg`)
- [ ] Tests validés **avant** l'implémentation : F01 à F05 validés par le propriétaire, F06 à F08 par délégation
- [ ] Mise en page du popup, des options et de la bulle, rendu de la DA et textes de marque, dans Chrome sous Windows
- [ ] Qualité des traductions sur un vrai article en anglais et un en espagnol
- [ ] Décisions prises par l'agent, marquées « à relire » dans [journal.md](journal.md) : Haiku 5.5 dans `.env.example`, limite F07 de 5 000 caractères, test F08 de 36 mots, correction du test de F07 (`f31a14c`)

## BUGS

Aucun bug connu.

## 2026-12-17, 13 h 36 : gel avant l'oral

- `main` = 61caeb7 : F01 à F13 closes, 374 tests verts, lint propre. Chaque fonctionnalité a reçu « OK » d'un vérificateur indépendant.
- Ajouts du jour : F10 CA11 (un mot de ma liste ne rappelle pas Claude), F12 (menu de sélection), F13 (mots acquis).
- Démo : base existante mise à jour par `db/maj/2026-12-17-claude.sql` puis `2026-12-17-acquis.sql` (compte et mots conservés).
- À faire après l'oral : changer la clé Claude ; faire confirmer par le propriétaire les tests F07 et F09 validés « par délégation » ; points non bloquants des rapports F12 et F13 (messages 422, course entre deux révisions simultanées).
