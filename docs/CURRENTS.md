# État du projet

## État actuel

- **Mot à mot** : F01 à F13 codées, contrôlées OK par le vérificateur et closes dans [features.json](features.json). L'oral du 2026-12-17 est passé.
- Branche de travail : `main` (`7ac7a01` le 2026-12-18). Dépôt renommé `aymanmechal/mot-a-mot` le 2026-12-18 (ancien nom : `extension-langue`).
- Dernière preuve : 374 tests verts et lint propre sur `61caeb7` (2026-12-17, 13 h 36). Tests **non relancés** depuis la refonte visuelle du tableau de bord (`d3a4f61`).
- Mise en ligne : `render.yaml` écrit (API sur Render, base sur Neon), rien n'est encore déployé. L'extension appelle toujours `localhost:8000`.
- Clé Claude essayée en vrai le 2026-12-17 (Opus 5.5, réponse 200). Parcours jamais essayé dans Chrome sous Windows.
- Poste du propriétaire (2026-12-18) : Docker Desktop 4.103 et WSL 3.0.5 installés, jamais démarrés. Il reste au propriétaire à activer la virtualisation dans le BIOS (« SVM Mode », processeur AMD), redémarrer, puis ouvrir Docker Desktop une fois. `.env` créé (mot de passe de la base et `CLE_CHIFFREMENT` générés, `ANTHROPIC_API_KEY` vide). Si `docker info` échoue, c'est que cette étape n'est pas faite : le signaler, ne pas contourner.

Entrée des specs : [specifications.md](specifications.md). Règles et méthode : [AGENTS.md](../AGENTS.md).

## Prochaines étapes

Suivre [PLAN.md](PLAN.md), lot par lot. Prochain lot : **lot 0** (relancer toute la suite de tests).

## TODO

- [x] Propriétaire : créer une clé API Claude avec du crédit et une limite de dépense, la mettre dans `.env` ([cle-api.md](cle-api.md))
- [ ] Relancer les tests après la refonte du tableau de bord et le menu commun (PLAN, lot 0)
- [ ] Propriétaire : remplacer la clé Claude, elle a circulé dans une conversation (PLAN, lot 1)
- [ ] Propriétaire : relire deux précisions de la fiche F09 (bouton « Écouter » caché avant la réponse pour la question « mot », touches 1 à 4) (PLAN, lot 3)
- [ ] Propriétaire : renommer le dossier local `AyTrad` (bloqué le 2026-12-18, dossier ouvert dans Claake Code)

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire (2026-12-16)
- [x] Logo validé par le propriétaire (`extension/icones/logo.svg`)
- [ ] Tests validés **avant** l'implémentation : F01 à F05 validés par le propriétaire, F06 à F09 par délégation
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
