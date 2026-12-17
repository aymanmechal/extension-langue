# Extension

Interface dans Chrome. Elle lit la page et les clics de l'utilisateur, et affiche ce que renvoie l'API. Aucune règle métier ici. F01 à F08 sont codées.

## Structure

- `fond/` : service worker. Seul à appeler l'API et à lire le jeton.
- `page/` : content script, avec la bulle, le surlignage et la réécriture dans la page (F07, `reecriture.js`). Pas d'appel réseau.
- `popup/` : connexion, « Apprendre cette page », révision.
- `options/` : niveau par langue, test de vocabulaire (F08) et liens vers les tests.
- `quiz/` : page du quiz (F09), ouverte depuis le popup.

## Règles

- JavaScript sans compilation ni dépendance, en modules quand Chrome le permet.
- Le texte venu de la page ou de l'API s'affiche avec `textContent`.
- La bulle vit dans un Shadow DOM, pour que les styles du site et les nôtres ne se mélangent pas.
- Le surlignage passe par l'API CSS Custom Highlight et ne modifie pas le DOM de la page. Seul « À mon niveau » (F07) change le texte de la page, à la demande, et le rend à l'identique.
- `chrome.storage.local` est limité aux contextes de l'extension (`setAccessLevel`), car il contient le jeton.
- Demander le moins de permissions possible et justifier chacune.
- Ne rien lire dans les champs de saisie ni dans les zones modifiables.
- Tout élément se manie au clavier, et la bulle se ferme avec Échap.

## Tests

- Commande : `docker compose run --rm tests`
- Playwright charge la vraie extension sur une page locale fixe. L'API et PostgreSQL sont réels, Claude est simulé.
- Un essai à la main dans Chrome sous Windows reste nécessaire avant l'oral.

## Pièges

- Les styles d'un site s'appliquent à l'élément hôte de la bulle et l'emportent sur `:host` : garder les `!important`.
- Après un rechargement de l'extension, les pages déjà ouvertes doivent être rechargées aussi.
- Dans `options.js`, l'écouteur `change` ne réagit qu'aux boutons radio : les cases du test ne doivent pas changer le niveau.
- Ignorer les événements dont `isTrusted` est faux avant tout appel à l'API : une page web peut simuler un clic.
