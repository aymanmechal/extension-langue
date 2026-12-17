# Publier Mot à mot plus tard

Plan seulement : rien n'est codé. Aujourd'hui, l'API et PostgreSQL tournent sur la machine de l'utilisateur, avec Docker Compose, et l'extension se charge en mode développeur.

## 1. Héberger l'API

Choix fait (voir `docs/journal.md`) : API sur **Render** (offre gratuite, fichier `render.yaml`), base sur **Neon** (PostgreSQL gratuit, sans date d'expiration). Cloudflare a été écarté : faire tourner un conteneur Python y coûte 5 $/mois, et Cloudflare n'héberge pas PostgreSQL.

1. Neon : créer un projet, coller le contenu de `db/init.sql` dans l'éditeur SQL et l'exécuter, puis copier l'adresse de connexion.
2. Render : New > Blueprint, choisir ce dépôt. Render lit `render.yaml` et demande `DATABASE_URL` (l'adresse Neon) et `ANTHROPIC_API_KEY`.
3. L'offre gratuite s'endort après 15 minutes sans visite : la première demande suivante prend environ une minute.

À faire plus tard :
- Mettre l'API et PostgreSQL chez un hébergeur, derrière **HTTPS** (certificat, par exemple Let's Encrypt). Le jeton de session ne doit jamais circuler en clair.
- Garder les secrets (`POSTGRES_PASSWORD`, `ANTHROPIC_API_KEY`) dans les variables de l'hébergeur, jamais dans le dépôt.
- Sauvegarder la base. Remplacer `db/init.sql` par un outil de migration : il y aura alors des données réelles à garder.
- Ajouter ce que la fiche F01 laisse hors périmètre : limitation des tentatives de connexion, mot de passe oublié, vérification de l'email.

## 2. Relier l'extension à l'API en ligne

- Remplacer `http://localhost:8000/*` dans `host_permissions` (`extension/manifest.json`) par l'adresse HTTPS de l'API, et l'adresse appelée par le service worker (`extension/fond/service-worker.js`).
- CORS : l'API n'autorise aujourd'hui aucune origine web. Le service worker passe par `host_permissions`, ce qui suffit. Si CORS devient nécessaire, n'autoriser que l'origine `chrome-extension://<identifiant de l'extension>`, jamais `*`.

## 3. Chrome Web Store

- Compte développeur Chrome Web Store (frais d'inscription unique).
- Paquet zip du dossier `extension/`, captures d'écran, description, icônes (déjà en 16, 32, 48 et 128 px).
- Justifier chaque permission : `storage`, l'accès à l'API, et le content script sur toutes les pages http et https (bulle et surlignage). Textes prêts : [chrome-web-store.md](chrome-web-store.md).

## 4. Politique de confidentialité

Obligatoire pour le Chrome Web Store, car l'extension lit les pages et envoie des données. Brouillon : [confidentialite.md](confidentialite.md).

- Données gardées : email, mot de passe haché, niveaux, mots enregistrés avec leur phrase, adresse et titre des pages apprises, historique des révisions. Pas l'historique de navigation.
- Données envoyées à Claude (Anthropic) : le mot et sa phrase, le texte d'un article pour « Apprendre cette page » et « À mon niveau ».
- Droit de suppression : supprimer un compte supprime ses données (`ON DELETE CASCADE`, voir [donnees.md](donnees.md)). Il faudra une route et un bouton pour le faire : fiche [F15](features/F15-supprimer-mon-compte.md).

## 5. Coûts Claude

- Avec Claude Haiku 5.5, un lecteur régulier coûte de l'ordre de 0,12 $ par mois. Calcul : [cle-api.md](cle-api.md).
- Fixer une limite de dépense dans la console Anthropic, et une limite d'appels par utilisateur dans l'API : fiche [F16](features/F16-limite-claude-par-jour.md).
- Si l'usage grandit : « Apporte ta clé », où chaque utilisateur paie son propre fournisseur ([cle-api.md](cle-api.md)).
