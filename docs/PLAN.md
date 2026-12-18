# Plan

Suite du travail après l'oral du 2026-12-17. L'état du moment est dans [CURRENTS.md](CURRENTS.md), les règles dans [AGENTS.md](../AGENTS.md).

Mode d'emploi :
- Faire les lots dans l'ordre. Reprendre au premier lot qui a une case non cochée.
- Cocher chaque case dès qu'elle est faite et vérifiée. À la fin de chaque lot : mettre à jour `CURRENTS.md`, commiter, pousser.
- Une case **[propriétaire]** ne peut pas être faite par l'agent (compte externe, secret, jugement visuel). La signaler dans `CURRENTS.md` et passer à la case suivante sans attendre.
- Un lot qui change un comportement demande une fiche validée avant le code (méthode de `AGENTS.md`).

## Lot 0 : repartir d'un état vérifié

Les tests n'ont pas été relancés depuis la refonte visuelle du tableau de bord (`d3a4f61`). Dernière preuve : 374 tests verts sur `61caeb7`.

Fait le 2026-12-18 à 9 h 30 sur `24b8cd6`, avec Docker installé dans WSL (Ubuntu-24.04) : 374 passés, 10 échecs attendus (lot 4), lint propre. Avant cela, bloqué : Docker Desktop ne démarre pas, car la virtualisation est désactivée dans le BIOS (`VirtualizationFirmwareEnabled = False`). Étape du propriétaire, décrite dans `CURRENTS.md`.

- [x] Lancer toute la suite : `docker compose run --rm tests`. Si Docker manque sur le poste, l'installer ou le signaler ; ne pas contourner.
- [x] Lancer le lint et le format (commande dans `AGENTS.md`).
- [x] Corriger ce qui est rouge, sans toucher aux tests validés. Rien à corriger : les 10 rouges sont les tests du lot 4, pas encore validés.
- [x] Noter dans `CURRENTS.md` le nombre de tests passés, le commit et la date.

## Lot 1 : sécurité de la clé Claude

- [x] **[propriétaire]** Remplacer la clé Claude dans la console Anthropic (l'ancienne a circulé dans une conversation) et mettre la nouvelle dans `.env`.
- [x] Vérifier que l'ancienne clé n'est dans aucun fichier suivi ni dans l'historique Git : `git log -p -S "sk-ant-" --all`. Fait le 2026-12-18 sur toutes les branches, distantes comprises : seuls apparaissent le préfixe `sk-ant-` (validation, texte d'aide) et la fausse clé des tests ; aucune chaîne `sk-ant-` suivie de 30 caractères ou plus. `.env` est ignoré par Git.

## Lot 2 : mise en ligne de l'API

Procédure : [publication.md](publication.md), section 1. Décision et limites : fin de [journal.md](journal.md).

- [x] **[propriétaire]** Neon : créer le projet, exécuter `db/init.sql` dans l'éditeur SQL, copier l'adresse de connexion.
- [x] **[propriétaire]** Render : New > Blueprint sur le dépôt `aymanmechal/mot-a-mot`, renseigner `DATABASE_URL` et `ANTHROPIC_API_KEY`. Donner à l'agent l'adresse HTTPS obtenue.
- [x] Vérifier que l'API en ligne répond (`/docs`) et qu'un compte se crée. Fait le 2026-12-18 sur https://mot-a-mot-api.onrender.com : `/docs` 200, inscription 201, connexion 200, niveau 200, traduction de « bank » par le vrai Claude 200 (« rive, berge »), `/tableau` 200. Compte d'essai `verif-agent-35a710@example.com` laissé dans Neon (à supprimer avec F15 ou dans l'éditeur SQL).
- [ ] Faire pointer l'extension vers l'adresse Render (`extension/fond/service-worker.js`, `host_permissions` de `extension/manifest.json`) sans casser les tests ni le développement local, qui appellent `localhost:8000`. Écrire d'abord la fiche et la faire valider. Fiche écrite le 2026-12-18, au statut brouillon : [F14-api-en-ligne.md](features/F14-api-en-ligne.md). Reste sa validation (deux questions à la fin de la fiche), puis tests, code et contrôle.
- [ ] Mettre à jour `README.md`, `docs/architecture.md` et `docs/publication.md`.

## Lot 3 : validations en attente

Liste complète : section VALIDATIONS de `CURRENTS.md`. L'agent prépare, le propriétaire tranche.

- [x] Préparer pour le propriétaire un récapitulatif court des tests F06 à F09 validés « par délégation » et des décisions marquées « à relire » dans `journal.md` (Haiku 5.5 dans `.env.example`, limite F07 de 5 000 caractères, test F08 de 36 mots, correction du test F07 `f31a14c`). Fait le 2026-12-18 : [a-relire.md](a-relire.md).
- [ ] **[propriétaire]** Confirmer ou corriger ces points, et les deux précisions de la fiche F09 (bouton « Écouter » caché avant la réponse, touches 1 à 4).
- [ ] **[propriétaire]** Essayer le parcours complet dans Chrome sous Windows : rendu du popup, des options, de la bulle, du tableau de bord et du quiz.
- [ ] **[propriétaire]** Juger la qualité des traductions sur un vrai article en anglais et un en espagnol.
- [ ] Reporter chaque retour dans `CURRENTS.md` (BUGS ou VALIDATIONS).

## Lot 4 : points non bloquants des contrôles F12 et F13

Source : rapports du vérificateur, résumés dans `CURRENTS.md` (gel avant l'oral).

- [x] Retrouver le détail des deux points (messages des erreurs 422, course entre deux révisions simultanées) et l'ajouter à la fiche concernée. Fait le 2026-12-18 : rapports introuvables sur ce poste, détail reconstruit à partir du code, dans les cas d'erreur de F06, F09 et F13.
- [ ] Pour chacun : test de régression d'abord, puis correctif, puis contrôle par le `verificateur`. Tests écrits le 2026-12-18 (`test_f13_revisions_simultanees.py`, `test_messages_422.py`), rouges comme prévu (essai hors Docker, Postgres local), à valider par le propriétaire avant le correctif.

## Lot 5 : prêt pour le Chrome Web Store

Procédure : [publication.md](publication.md), sections 3 à 5. Chaque point de code demande sa fiche.

- [ ] Suppression de compte : une route et un bouton dans les options (droit de suppression). Fiche brouillon : [F15-supprimer-mon-compte.md](features/F15-supprimer-mon-compte.md), à valider.
- [ ] Limite d'appels à Claude par utilisateur dans l'API. Fiche brouillon : [F16-limite-claude-par-jour.md](features/F16-limite-claude-par-jour.md), à valider (valeur de la limite).
- [x] Rédiger la politique de confidentialité à partir de `publication.md`, section 4. Brouillon : [confidentialite.md](confidentialite.md), à relire ; région Neon et contact à compléter.
- [x] Rédiger la justification de chaque permission et la description de la fiche du Store : [chrome-web-store.md](chrome-web-store.md), à relire.
- [ ] **[propriétaire]** Créer le compte développeur, faire les captures d'écran, envoyer le zip de `extension/`.

## Lot 6 : plus tard

À ne pas commencer sans demande du propriétaire.

- Limitation des tentatives de connexion, mot de passe oublié, vérification de l'email (hors périmètre de F01).
- Outil de migration à la place de `db/init.sql`, sauvegardes de la base.
- « Apporte ta clé » avec choix du fournisseur ([cle-api.md](cle-api.md)).
- Supprimer les anciennes branches `claakecode/rlm-*` une fois le propriétaire d'accord.
