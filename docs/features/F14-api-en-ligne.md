# F14 : L'extension appelle l'API en ligne

**Statut :** brouillon (écrite par l'agent le 2026-12-18, à valider par le propriétaire)
**Priorité :** P2
**Périmètre :** Mise en ligne
**Dépend de :** F01, lot 2 de [PLAN.md](../PLAN.md) (API déployée sur Render)

## Objectif

Une fois l'API sur Render, l'extension doit l'appeler sans que l'utilisateur lance quoi que ce soit sur sa machine. Les tests et le développement local continuent d'appeler `http://localhost:8000`.

## Parcours utilisateur

1. Une personne installe l'extension depuis le Chrome Web Store. Elle crée un compte : l'extension parle à l'API en ligne, sans réglage.
2. Le développeur charge `extension/` en mode développeur. Sans réglage, l'extension parle à `localhost:8000`, comme aujourd'hui.
3. Dans les options, une section « Serveur » propose deux choix : « En ligne » et « Sur cet ordinateur ». Le développeur peut ainsi essayer l'API en ligne avec l'extension non empaquetée.
4. Changer de serveur déconnecte : le jeton d'un serveur ne vaut rien sur l'autre. L'écran de connexion revient.

## Règles métier

- Deux adresses seulement, écrites dans `extension/fond/service-worker.js` : `http://localhost:8000` et l'adresse HTTPS de Render (`https://mot-a-mot-api.onrender.com` si ce nom est libre, à confirmer après le déploiement). Pas de champ libre : une adresse saisie à la main pourrait envoyer le mot de passe ailleurs.
- Choix par défaut : « Sur cet ordinateur » si l'extension est chargée en mode développeur (`chrome.management.getSelf()`, `installType === "development"`), « En ligne » sinon. `getSelf` ne demande aucune permission en plus.
- Le choix fait dans les options est gardé dans `chrome.storage.local` (clé `serveur`), que les content scripts ne lisent pas.
- Le service worker reste le seul fichier qui appelle l'API et lit le jeton.
- L'offre gratuite de Render s'endort après 15 minutes : la première demande peut prendre une minute. Si l'API en ligne ne répond pas, le message le dit : « Le serveur ne répond pas. S'il était en veille, réessaie dans une minute. » Le message actuel (« Le serveur local ne répond pas… ») reste pour `localhost`.

## Données touchées

Aucune table. `chrome.storage.local` : nouvelle clé `serveur` (`"en_ligne"` ou `"local"`), absente tant que l'utilisateur n'a rien choisi.

## Interface

- `extension/manifest.json` : `host_permissions` contient les deux adresses, et rien d'autre.
- Options : section « Serveur », deux boutons radio, le choix actif coché.
- Aucune route d'API nouvelle. CORS reste fermé : le service worker passe par `host_permissions`.

## Critères d'acceptation

- [ ] CA1 : Étant donné l'extension chargée en mode développeur sans réglage, quand je me connecte, alors la demande part vers `http://localhost:8000` (toute la suite existante passe sans changement).
- [ ] CA2 : Étant donné le choix « En ligne » enregistré, quand je me connecte, alors la demande part vers l'adresse Render et aucune vers `localhost:8000`. Test : Playwright intercepte l'adresse Render et répond à sa place.
- [ ] CA3 : Étant donné une session ouverte, quand je change de serveur dans les options, alors le jeton est effacé et le popup affiche l'écran de connexion.
- [ ] CA4 : Étant donné le choix « En ligne » et une API qui ne répond pas, alors le popup affiche « Le serveur ne répond pas. S'il était en veille, réessaie dans une minute. »
- [ ] CA5 : `host_permissions` contient exactement les deux adresses, et `permissions` ne change pas (`storage` seul).
- [ ] CA6 : `extension/` ne contient toujours ni clé Claude ni secret.

## Cas d'erreur

- API en ligne endormie ou en panne : message de CA4, rien n'est perdu côté extension.
- Jeton refusé (401) après un changement de serveur : déjà géré, le jeton est effacé.

## Hors périmètre

- Choisir une autre adresse que les deux prévues.
- Garder une session par serveur.
- Publication sur le Chrome Web Store (lot 5 de [PLAN.md](../PLAN.md)).

## Questions pour le propriétaire

- Garder la section « Serveur » dans les options ? Sans elle, une extension non empaquetée appelle toujours `localhost`, et l'API en ligne ne s'essaie qu'avec la version du Store.
- Adresse Render définitive, connue après le déploiement.

## Carte du code

| Fichier | Rôle |
|---|---|
| | |

**Tests :** à écrire après validation, `api/tests/test_f14_serveur.py`.

## Journal

- 2026-12-18 : fiche écrite par l'agent (lot 2 du plan). Choix par défaut selon `installType` pour ne casser ni les tests ni le développement local, qui chargent l'extension non empaquetée.
