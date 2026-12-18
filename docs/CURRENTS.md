# État du projet

## État actuel

- **Mot à mot** : F01 à F13 codées, contrôlées OK par le vérificateur et closes dans [features.json](features.json). L'oral du 2026-12-17 est passé.
- Branche de travail : `main`. Dépôt renommé `aymanmechal/mot-a-mot` le 2026-12-18 (ancien nom : `extension-langue`).
- Dernière preuve : 374 tests verts et lint propre sur `61caeb7` (2026-12-17, 13 h 36). Tests **non relancés** depuis la refonte visuelle du tableau de bord (`d3a4f61`).
- Mise en ligne : API déployée sur Render (https://mot-a-mot-api.onrender.com), base sur Neon (Francfort), vérifiées le 2026-12-18. L'extension appelle toujours `localhost:8000` : c'est F14, à valider.
- Clé Claude essayée en vrai le 2026-12-17 (Opus 5.5, réponse 200). Parcours jamais essayé dans Chrome sous Windows.
- Poste du propriétaire (2026-12-18) : Docker Desktop 4.103 et WSL installés. **Docker ne démarre pas** : vérifié à 0 h 35, la virtualisation est toujours désactivée dans le BIOS (`VirtualizationFirmwareEnabled = False`, aucun hyperviseur). Il reste au propriétaire à activer « SVM Mode » dans le BIOS (processeur AMD Ryzen 5 5600X), redémarrer, puis ouvrir Docker Desktop une fois. `.env` existe dans `C:/Users/ayman/Desktop/Projets/AyTrad` (mot de passe de la base et `CLE_CHIFFREMENT` remplis, `ANTHROPIC_API_KEY` vide). Si `docker info` échoue, c'est que cette étape n'est pas faite : le signaler, ne pas contourner.
- Lint : `ruff check` et `ruff format --check` passent avec ruff 0.17.7 (même version que `requirements-dev.txt`) hors Docker, le 2026-12-18. Simple indication : la case du lot 0 attend la commande Docker.

Entrée des specs : [specifications.md](specifications.md). Règles et méthode : [AGENTS.md](../AGENTS.md).

## Prochaines étapes

Suivre [PLAN.md](PLAN.md), lot par lot. Lot 0 fait le 2026-12-18 (374 passés, 10 échecs attendus du lot 4). Lot 1 : vérification de l'historique faite, reste le remplacement de la clé par le propriétaire. Lot 2 : en attente du déploiement Neon et Render par le propriétaire ; fiche F14 (l'extension appelle l'API en ligne) écrite en brouillon, à valider. Lot 3 : récapitulatif prêt dans [a-relire.md](a-relire.md), le reste attend le propriétaire. Lot 4 : détail des deux points reconstruit à partir du code (rapports retrouvés depuis dans les fichiers de l'agent, ils confirment le détail) ; 10 tests de régression écrits et rouges comme prévu (`test_f13_revisions_simultanees.py`, `test_messages_422.py`), à valider avant le correctif. Lot 5 : fiches F15 (supprimer mon compte) et F16 (limite d'appels à Claude par jour) en brouillon, politique de confidentialité et textes du Store écrits, à relire.

## TODO

- [x] Propriétaire : créer une clé API Claude avec du crédit et une limite de dépense, la mettre dans `.env` ([cle-api.md](cle-api.md))
- [x] Relancer les tests après la refonte du tableau de bord et le menu commun (PLAN, lot 0) : 2026-12-18, 9 h 30, `24b8cd6`, 374 passés, 10 échecs attendus (tests du lot 4 à valider), lint et format propres. Docker tourne dans WSL Ubuntu-24.04 sur ce poste : `wsl.exe -d Ubuntu-24.04`, puis `docker compose run --rm tests` dans `/mnt/e/AYMAN/Mot à Mot`.
- [ ] Propriétaire : activer la virtualisation (« SVM Mode ») dans le BIOS, redémarrer, ouvrir Docker Desktop (PLAN, lot 0)
- [x] Propriétaire : remplacer la clé Claude, elle a circulé dans une conversation (PLAN, lot 1). Fait le 2026-12-18 : nouvelle clé essayée par l'API locale, Haiku répond. L'ancienne n'est ni dans le dépôt ni dans l'historique Git (vérifié le 2026-12-18).
- [x] Propriétaire : créer la base Neon et le service Render, puis donner l'adresse HTTPS (PLAN, lot 2). API en ligne : https://mot-a-mot-api.onrender.com (vérifiée le 2026-12-18 : compte, niveau, traduction réelle, tableau).
- [ ] Propriétaire : valider la fiche F14 et répondre à ses deux questions (PLAN, lot 2)
- [ ] Propriétaire : valider les tests de régression du lot 4 et les messages proposés (fiches F06, F09, F13, « Cas d'erreur ») ; ils restent rouges jusqu'au correctif (PLAN, lot 4)
- [ ] Propriétaire : valider les fiches F15 et F16 (valeur de la limite), relire [confidentialite.md](confidentialite.md) et [chrome-web-store.md](chrome-web-store.md) (PLAN, lot 5)
- [ ] Propriétaire : répondre au récapitulatif [a-relire.md](a-relire.md) : tests F06 à F09 validés par délégation, décisions « à relire », deux précisions de la fiche F09 (PLAN, lot 3)
- [ ] Propriétaire : renommer le dossier local `AyTrad` (bloqué le 2026-12-18, dossier ouvert dans Claake Code)

## VALIDATIONS

- [x] Fiches P1 validées par le propriétaire (2026-12-16)
- [x] Logo validé par le propriétaire (`extension/icones/logo.svg`)
- [ ] Tests validés **avant** l'implémentation : F01 à F05 validés par le propriétaire, F06 à F09 par délégation
- [ ] Mise en page du popup, des options et de la bulle, rendu de la DA et textes de marque, dans Chrome sous Windows
- [ ] Qualité des traductions sur un vrai article en anglais et un en espagnol
- [ ] Décisions prises par l'agent, marquées « à relire » dans [journal.md](journal.md) (récapitulées dans [a-relire.md](a-relire.md)) : Haiku 5.5 dans `.env.example`, limite F07 de 5 000 caractères, test F08 de 36 mots, correction du test de F07 (`f31a14c`)

## BUGS

Aucun bug connu.

## 2026-12-17, 13 h 36 : gel avant l'oral

- `main` = 61caeb7 : F01 à F13 closes, 374 tests verts, lint propre. Chaque fonctionnalité a reçu « OK » d'un vérificateur indépendant.
- Ajouts du jour : F10 CA11 (un mot de ma liste ne rappelle pas Claude), F12 (menu de sélection), F13 (mots acquis).
- Démo : base existante mise à jour par `db/maj/2026-12-17-claude.sql` puis `2026-12-17-acquis.sql` (compte et mots conservés).
- À faire après l'oral : changer la clé Claude ; faire confirmer par le propriétaire les tests F07 et F09 validés « par délégation » ; points non bloquants des rapports F12 et F13 (messages 422, course entre deux révisions simultanées).
