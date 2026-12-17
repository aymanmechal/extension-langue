# La clé API Claude

Ce qu'il faut savoir pour payer l'IA de Mot à mot. La clé est facultative : sans elle, tout marche sauf la traduction automatique, « Apprendre cette page » et « À mon niveau » (voir le README, « Sans clé Claude »).

## Où la mettre

- Créer la clé et acheter du crédit sur <https://console.anthropic.com>.
- La copier dans `.env` (`ANTHROPIC_API_KEY=...`), jamais dans le dépôt ni dans `extension/`. Puis `docker compose up -d`.
- Le modèle se règle par `CLAUDE_MODELE` dans `.env` : `claude-haiku-5-5` dans `.env.example`. Ligne vide : `claude-opus-5-5`, le défaut du code.
- La traduction d'un mot a son propre réglage, `CLAUDE_MODELE_MOT` (F10), `claude-haiku-5-5` dans `.env.example` : mesuré à 1,5 s contre 3,5 s pour Opus.
- Chaque utilisateur peut aussi enregistrer sa propre clé dans les options (F10), chiffrée en base avec `CLE_CHIFFREMENT`, et se fixer un budget mensuel estimé.

## Ce qu'on achète

- Une IA comme Claude se paie au **token**. Un token est un morceau de mot : environ 4 lettres en anglais, donc un mot fait 1 à 2 tokens.
- On paie ce qu'on **envoie** (le mot, la phrase, la consigne) et ce que l'IA **répond** (la traduction). La réponse coûte plus cher.
- Les prix sont donnés **par million de tokens** (MTok). Il n'y a **pas d'abonnement** : on achète du crédit (par exemple 5 $) sur <https://console.anthropic.com>, et chaque appel le consomme.

## Prix relevés le 17/12/2026 sur la doc d'Anthropic

| Modèle | Envoyé | Reçu | Pour Mot à mot |
|---|---|---|---|
| Claude Haiku 5.5 | 0,10 $ / MTok | 0,50 $ / MTok | **Conseillé dans `.env.example`.** Le plus rapide et le moins cher, assez bon pour traduire un mot |
| Claude Sonnet 5.5 | 2 $ / MTok | 10 $ / MTok | Entre les deux |
| Claude Opus 5.5 | 4 $ / MTok | 20 $ / MTok | Défaut du code si `CLAUDE_MODELE` est vide, 40 fois plus cher |

## Ce que ça coûte en vrai (estimation)

| Action | Tokens (environ) | Haiku 5.5 | Opus 5.5 |
|---|---|---|---|
| Traduire un mot (double-clic) | 400 envoyés, 150 reçus | 0,01 centime | 0,5 centime |
| Apprendre cette page (30 mots) | 3 000 envoyés, 1 500 reçus | 0,1 centime | 4 centimes |
| À mon niveau (un article) | 3 000 envoyés, 2 500 reçus | 0,2 centime | 6 centimes |
| **Un lecteur régulier pendant un mois** (600 mots, 30 pages, 15 articles) | | **environ 0,12 $** | environ 5 $ |

Ces chiffres sont des ordres de grandeur. Les vrais montants s'affichent dans la console, page *Usage*. **Mets une limite de dépense** dans la console (*Limits*) pour ne jamais être surpris.

Phrase pour l'oral : « Pas d'abonnement. Un lecteur régulier coûte environ 10 centimes par mois en IA. 5 $ de crédit suffisent pour des dizaines d'utilisateurs pendant un mois. »

## Pourquoi on ne peut pas utiliser un abonnement ChatGPT ou Claude à 20 €

- Un abonnement (ChatGPT Plus, Claude Pro) paie l'usage **dans leur application** : le site, l'appli mobile. Il ne donne **pas de clé** qu'un autre programme peut utiliser.
- L'API est un **compteur séparé**, pensé pour les programmes, et payé à l'usage. Ce sont deux produits différents, même chez le même fabricant.
- Brancher un abonnement dans une extension voudrait dire partager le compte de quelqu'un. Les conditions d'utilisation l'interdisent, et ça casserait vite.
- Seule exception, chez Anthropic : les abonnements **Max, Ultra et Team** donnent chaque mois des crédits API (100 $ par mois pour Max). **Pro n'y a pas droit.** Source : la page « API credits for subscribers » de la doc Claude, lue le 17/12/2026.
- Chez OpenAI, à ma connaissance, rien d'équivalent pour une extension comme la nôtre. Non revérifié.

## La meilleure option pour Mot à mot

1. **Maintenant, et pour l'oral : tu héberges la clé, avec Haiku 5.5.** L'utilisateur n'a rien à payer ni à configurer. Tu paies quelques centimes par utilisateur et par mois, avec une limite de dépense.
2. **Plus tard, si beaucoup de gens l'utilisent :** une fonctionnalité « Apporte ta clé ». L'utilisateur choisirait son fournisseur (Claude, OpenAI, Gemini, Mistral, OpenRouter) dans les options. Gemini a aussi une offre gratuite limitée, mais Google peut alors utiliser les textes envoyés pour améliorer ses produits. Rien n'est codé : ça demanderait une fiche, des tests, et de stocker des clés de façon sûre.
