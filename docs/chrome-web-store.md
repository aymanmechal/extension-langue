# Fiche du Chrome Web Store

Brouillon écrit par l'agent le 2026-12-18 (PLAN, lot 5), à relire par le propriétaire. Procédure : [publication.md](publication.md), section 3. La politique de confidentialité est dans [confidentialite.md](confidentialite.md) ; le Store demande son adresse publique.

## Description courte (132 caractères au plus)

Double-clique sur un mot anglais ou espagnol : son sens dans la phrase. Garde-le, il est surligné partout et tu le révises.

(Reprise de la description du manifeste, 123 caractères.)

## Description longue

Lis en VO. Garde les mots.

Tu lis des articles en anglais ou en espagnol, et tu bloques sur un mot. Google Traduction te donne une liste de sens, ou traduit toute la page : tu lis en français et tu oublies le mot. Mot à mot laisse la page en VO et t'aide seulement sur le mot qui bloque.

- Double-clic sur un mot : son sens dans la phrase, par l'IA Claude.
- « Apprendre » : le mot est gardé avec sa phrase.
- Sur tous les sites, tes mots à apprendre sont surlignés, même conjugués ou au pluriel.
- « Apprendre cette page » : jusqu'à 30 mots inconnus de l'article, d'un clic.
- « À mon niveau » : l'article, ou le passage sélectionné, réécrit avec des mots que tu connais.
- Révisions du jour et quiz avec tes propres mots. Un mot réussi est acquis.
- Niveau de A1 à C1 par langue, avec un test de vocabulaire intégré.
- Tableau de bord : tes chiffres par langue et ta liste de mots.

Un compte est nécessaire pour retrouver tes mots partout. Tes données ne sont ni vendues ni utilisées pour de la publicité.

## Objectif unique (« single purpose »)

Aider un lecteur francophone à apprendre le vocabulaire anglais et espagnol des pages web qu'il lit : traduire un mot dans sa phrase, le garder, le surligner et le réviser.

## Justification des permissions

| Permission | Justification à coller dans le Store |
|---|---|
| `storage` | Garder le jeton de session de l'utilisateur, et le serveur choisi (F14). Les pages web n'y ont pas accès. |
| Accès à l'API (`host_permissions` : adresse HTTPS de l'API Mot à mot) | Le service worker appelle notre API pour traduire, enregistrer les mots, réviser et jouer. C'est le seul serveur contacté. |
| Content script sur `http://*/*` et `https://*/*` | Le double-clic, la bulle de traduction et le surlignage des mots doivent marcher sur n'importe quel article. Le script ne fait rien tant que la page n'est ni en anglais ni en espagnol. |
| `web_accessible_resources` (polices) | La bulle affichée dans la page utilise les polices de l'extension. |

`localhost:8000` sert au développement (F14). Si le Store le conteste, le retirer du `manifest.json` du paquet envoyé.

## Pratiques relatives aux données (formulaire du Store)

| Catégorie du Store | Collectée ? | Détail |
|---|---|---|
| Informations permettant d'identifier l'utilisateur | Oui | Adresse email du compte |
| Informations d'authentification | Oui | Mot de passe (haché), jeton de session |
| Contenu des sites web | Oui | Mots et phrases enregistrés ; texte envoyé à Claude à la demande ; adresse et titre des pages apprises |
| Historique Web | Non | Seules les pages où l'utilisateur clique « Apprendre cette page » sont gardées |
| Activité de l'utilisateur | Oui | Révisions et parties de quiz |
| Données de santé, financières, localisation, communications personnelles | Non | |

À cocher : les données ne sont pas vendues, ne servent pas à autre chose que l'objectif unique, et ne servent pas à évaluer une solvabilité.

## Code distant

Non. Tout le JavaScript est dans le paquet. L'extension n'exécute aucun code venu du serveur ; le texte reçu s'affiche avec `textContent`.

## Reste au propriétaire

- Compte développeur Chrome Web Store (frais d'inscription unique).
- Captures d'écran 1280 × 800 : bulle sur un article, surlignage, popup avec révision, quiz, tableau de bord.
- Zip du dossier `extension/`, une fois F14 faite (adresse de l'API en ligne).
