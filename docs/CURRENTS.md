# État du projet

## État actuel

- **Mot à mot** : F01 à F08 codées, contrôlées OK par le vérificateur et closes dans [features.json](features.json).
- Branche retenue : `final` (travail de la nuit et correctifs F05 du matin, commit `427acef`). Historique et raisons : [journal.md](journal.md).
- Preuve du 2026-12-17 : 253 tests passés dans Docker (`docker compose run --rm tests`).
- F09 (quiz ludique) est en cours sur une autre branche, par un autre agent.
- Jamais essayé dans Chrome sous Windows ni avec une vraie clé Claude.

Entrée des specs : [specifications.md](specifications.md). Règles et méthode : [AGENTS.md](../AGENTS.md).

## Prochaines étapes

- **Oral le jeudi 17 décembre 2026, de 15 h à 17 h.** Plus de nouvelle fonctionnalité après midi, sauf F09 si elle est contrôlée OK à temps.
- Essayer le parcours complet dans Chrome avec la vraie clé (README, « Installer l'extension »). Si la traduction échoue avec `BadRequestError` dans `docker compose logs api`, mettre `CLAUDE_MODELE=claude-opus-5-5` dans `.env`, puis `docker compose up -d`.
- Préparer la démo : [projet.md](projet.md) (section Démo) et [pitch-oral.md](pitch-oral.md).

## TODO

- [ ] Propriétaire : créer une clé API Claude avec du crédit et une limite de dépense, la mettre dans `.env` ([cle-api.md](cle-api.md))
- [ ] Choisir et tester l'article de la démo : un article en anglais avec un mot à double sens (« bank », « fair », « match »)
- [ ] Faire des captures d'écran de secours : bulle, surlignage, révision, « À mon niveau », options
- [ ] Relire `docs/pitch-oral.md`
- [ ] Répéter les deux scripts SQL de la démo (README, « Montrer l'intégrité et les transactions »)
- [ ] Fusionner la branche retenue dans `main` si on veut montrer `main`
- [ ] F09 : fiche, tests, code, contrôle, puis clôture (autre agent)

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire (2026-12-16)
- [x] Logo validé par le propriétaire (`extension/icones/logo.svg`)
- [ ] Tests validés **avant** l'implémentation : F01 à F05 validés par le propriétaire, F06 à F08 par délégation
- [ ] Mise en page du popup, des options et de la bulle, rendu de la DA et textes de marque, dans Chrome sous Windows
- [ ] Qualité des traductions sur un vrai article en anglais et un en espagnol
- [ ] Décisions prises par l'agent, marquées « à relire » dans [journal.md](journal.md) : Haiku 5.5 dans `.env.example`, limite F07 de 5 000 caractères, test F08 de 36 mots, correction du test de F07 (`f31a14c`)

## BUGS

Aucun bug connu.
