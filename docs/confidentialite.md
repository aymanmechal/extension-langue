# Politique de confidentialité de Mot à mot

Brouillon écrit par l'agent le 2026-12-18 (PLAN, lot 5), à relire par le propriétaire. À publier quand l'API est en ligne (F14) et que la suppression de compte existe (F15). Les mentions entre crochets restent à compléter.

Dernière mise à jour : [date de publication]

Mot à mot est une extension Chrome pour apprendre l'anglais et l'espagnol en lisant des pages web. Cette page dit quelles données elle utilise, pourquoi, et comment les supprimer.

## Ce que nous gardons

Sur notre serveur, pour ton compte :

- ton adresse email et ton mot de passe, haché avec Argon2 (nous ne connaissons pas ton mot de passe) ;
- ton niveau en anglais et en espagnol ;
- les mots que tu enregistres, avec leur traduction et la phrase où tu les as lus ;
- l'adresse et le titre des pages où tu as cliqué sur « Apprendre cette page » ;
- tes révisions et tes parties de quiz (dates, réponses justes ou fausses, scores) ;
- si tu l'enregistres, ta clé Claude, chiffrée, et ton budget mensuel ;
- le nombre de tokens et le coût estimé de chaque appel à Claude fait pour toi.

Nous ne gardons pas ton historique de navigation.

Dans Chrome, l'extension garde ton jeton de session (`chrome.storage.local`). Les pages web ne peuvent pas le lire.

## Ce que l'extension lit dans les pages

L'extension lit le texte des pages en anglais ou en espagnol pour surligner tes mots. Pour cela, elle envoie à notre serveur la liste des mots de la page, sans l'adresse de la page. Le serveur répond lesquels sont dans ta liste, et ne garde rien.

## Ce qui part vers Claude (Anthropic)

Les traductions et les réécritures sont faites par Claude, l'IA d'Anthropic. Seulement quand tu le demandes, nous lui envoyons :

- le mot et sa phrase, quand tu double-cliques sur un mot ;
- le passage sélectionné, quand tu choisis « Traduire » ou « À mon niveau » sur une sélection ;
- le texte de l'article, quand tu cliques sur « Apprendre cette page » ou « À mon niveau ».

Ton email et ton identité ne sont jamais envoyés à Claude. Anthropic traite ces textes selon ses propres conditions : <https://www.anthropic.com/legal/privacy>.

Pour aller plus vite, une traduction d'un mot dans une phrase est gardée et peut servir à un autre utilisateur qui demande le même mot dans la même phrase. Cette copie ne contient rien qui te désigne.

## Prononciation

Le quiz utilise la synthèse vocale de Chrome. Selon la voix choisie par Chrome, le mot peut être envoyé à Google pour être prononcé.

## Où sont les données

- Serveur de l'API : Render, région Francfort (Allemagne).
- Base de données : Neon, région [à compléter].
- Connexions chiffrées (HTTPS).

Nous ne vendons aucune donnée, nous n'affichons aucune publicité, et nous n'utilisons aucun outil de mesure d'audience.

## Supprimer tes données

Dans les options de l'extension, « Supprimer mon compte » efface ton compte et toutes les données listées plus haut, définitivement. Désinstaller l'extension efface le jeton gardé dans Chrome, mais pas ton compte : supprime-le d'abord.

## Contact

[adresse de contact à compléter]
