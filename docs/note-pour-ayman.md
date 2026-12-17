# Note pour Ayman (nuit du 16 au 17 décembre 2026)

Tu changes de PC ce matin. Ce fichier dit tout ce qu'il faut pour reprendre. Pour un agent : « lis `docs/CURRENTS.md` puis `docs/note-pour-ayman.md` et reprends ».

## 1. Ce matin, sur le nouveau PC (20 minutes)

1. Récupérer le travail. Il est sur la branche `claakecode/rlm-1a28057b1d6`, poussée sur GitHub (pas encore fusionnée dans `main`) :
   ```bash
   git clone https://github.com/aymanmechal/extension-langue.git
   cd extension-langue
   git checkout claakecode/rlm-1a28057b1d6
   ```
   Pour la mettre dans `main` : `git checkout main && git merge claakecode/rlm-1a28057b1d6 && git push`.
2. Créer la clé Claude (section 3) et la copier dans `.env` :
   ```bash
   cp .env.example .env   # puis remplir POSTGRES_PASSWORD et ANTHROPIC_API_KEY
   docker compose up -d --build
   ```
3. Dans Chrome : `chrome://extensions`, **mode développeur**, **Charger l'extension non empaquetée**, choisir le dossier `extension/`.
4. Premier essai, dans l'ordre : créer un compte, choisir B1 en anglais, ouvrir un article en anglais, double-cliquer sur un mot.
5. **Si la traduction échoue** (« Claude ne répond pas » ou « pas de réponse utilisable ») :
   - lire `docker compose logs api | tail -20` ;
   - si l'erreur parle de modèle ou de requête invalide (`BadRequestError`), mettre `CLAUDE_MODELE=claude-opus-5-5` dans `.env`, puis `docker compose up -d`.
   - Raison : le code a été testé avec un faux Claude seulement. Je n'avais pas de clé pour essayer Haiku 5.5 en vrai.
6. Lancer les tests une fois : `docker compose run --rm tests`. Attendu : tout passe sauf un cas connu de F02 (icône SVG, « bankopens »), accepté.

## 2. Ce que j'ai fait cette nuit

- **F07 « À mon niveau » et F08 « Test de vocabulaire »** : codées, testées, documentées.
- **F05 et F06** : contrôle indépendant OK, closes. Trois petits défauts du popup signalés par le contrôle sont corrigés.
- **F07 et F08** : contrôle indépendant OK, closes. Deux petites remarques corrigées (ordre alphabétique du test en espagnol, message « clé manquante »).
- **Toutes les fonctionnalités F01 à F08 sont closes** dans `docs/features.json`.
- **Le test de F07 qui semblait faux** : corrigé avec ton accord (« finis l'extension »). Commit `f31a14c`, facile à annuler.
- **Nouveau nom : Mot à mot.** Dans le manifeste, le popup, la vue de lecture, le README, `AGENTS.md`, `docs/projet.md`. Les icônes s'appellent maintenant `extension/icones/logo-*.png`.
- **Logo gardé** (tu l'aimes) : le A commun de ta DA et la bulle corail.
- **Positionnement de marque** contre Google Traduction :
  - slogan « Lis en VO. Garde les mots. » ;
  - description de l'extension (visible dans `chrome://extensions`) ;
  - une phrase de présentation sur l'écran de connexion du popup ;
  - une section « Comment ça marche » en 5 ��tapes dans les options (on y arrive juste après la création du compte) ;
  - un tableau « Pourquoi pas Google Traduction ? » en tête du README ;
  - `docs/pitch-oral.md` : le pitch et les réponses aux questions du « client difficile ».
- **Modèle Claude moins cher** : `.env.example` met `CLAUDE_MODELE=claude-haiku-5-5`. Le code garde Opus 5.5 si la ligne est vide, car un test de F02 vérifie ce choix et je n'ai pas le droit de le modifier.
- Tout est commité et poussé.

## 3. La clé API, expliquée simplement

### Ce qu'on achète

- Une IA comme Claude se paie au **token**. Un token est un morceau de mot : environ 4 lettres en anglais, donc un mot fait 1 à 2 tokens.
- On paie ce qu'on **envoie** (le mot, la phrase, la consigne) et ce que l'IA **répond** (la traduction). La réponse coûte plus cher.
- Les prix sont donnés **par million de tokens** (MTok). Il n'y a **pas d'abonnement** : on achète du crédit (par exemple 5 $) sur <https://console.anthropic.com>, et chaque appel le consomme.

### Prix relevés le 17/12/2026 sur la doc d'Anthropic

| Modèle | Envoyé | Reçu | Pour Mot à mot |
|---|---|---|---|
| Claude Haiku 5.5 | 0,10 $ / MTok | 0,50 $ / MTok | **Choisi.** Le plus rapide et le moins cher, assez bon pour traduire un mot |
| Claude Sonnet 5.5 | 2 $ / MTok | 10 $ / MTok | Entre les deux |
| Claude Opus 5.5 | 4 $ / MTok | 20 $ / MTok | Le choix d'avant, 40 fois plus cher |

### Ce que ça coûte en vrai (estimation)

| Action | Tokens (environ) | Haiku 5.5 | Opus 5.5 |
|---|---|---|---|
| Traduire un mot (double-clic) | 400 envoyés, 150 reçus | 0,01 centime | 0,5 centime |
| Apprendre cette page (30 mots) | 3 000 envoyés, 1 500 reçus | 0,1 centime | 4 centimes |
| À mon niveau (un article) | 3 000 envoyés, 2 500 reçus | 0,2 centime | 6 centimes |
| **Un lecteur régulier pendant un mois** (600 mots, 30 pages, 15 articles) | | **environ 0,12 $** | environ 5 $ |

Ces chiffres sont des ordres de grandeur. Les vrais montants s'affichent dans la console, page *Usage*. **Mets une limite de dépense** dans la console (*Limits*) pour ne jamais être surpris.

Phrase pour l'oral : « Pas d'abonnement. Un lecteur régulier coûte environ 10 centimes par mois en IA. 5 $ de crédit suffisent pour des dizaines d'utilisateurs pendant un mois. »

### Pourquoi on ne peut pas utiliser un abonnement ChatGPT ou Claude à 20 €

- Un abonnement (ChatGPT Plus, Claude Pro) paie l'usage **dans leur application** : le site, l'appli mobile. Il ne donne **pas de clé** qu'un autre programme peut utiliser.
- L'API est un **compteur séparé**, pensé pour les programmes, et payé à l'usage. Ce sont deux produits différents, même chez le même fabricant.
- Brancher un abonnement dans une extension voudrait dire partager le compte de quelqu'un. Les conditions d'utilisation l'interdisent, et ça casserait vite.
- Seule exception, chez Anthropic : les abonnements **Max, Ultra et Team** donnent chaque mois des crédits API (100 $ par mois pour Max). **Pro n'y a pas droit.** Source : la page « API credits for subscribers » de la doc Claude, lue le 17/12/2026.
- Chez OpenAI, à ma connaissance, rien d'équivalent pour une extension comme la nôtre. Je n'ai pas pu le revérifier cette nuit.

### La meilleure option pour Mot à mot

1. **Maintenant, et pour l'oral : tu héberges la clé, avec Haiku 5.5.** L'utilisateur n'a rien à payer ni à configurer. Tu paies quelques centimes par utilisateur et par mois, avec une limite de dépense.
2. **Plus tard, si beaucoup de gens l'utilisent :** une fonctionnalité « Apporte ta clé » (F09). L'utilisateur choisirait son fournisseur (Claude, OpenAI, Gemini, Mistral, OpenRouter) dans les options. Gemini a aussi une offre gratuite limitée, mais Google peut alors utiliser les textes envoyés pour améliorer ses produits. Rien n'est codé : ça demanderait une fiche, des tests, et de stocker des clés de façon sûre.

## 4. Décisions prises sans toi, à relire

- Nom « Mot à mot » partout. Le nom du dépôt et les noms de dossiers ne changent pas.
- Haiku 5.5 conseillé dans `.env.example`, pour le coût. Retour à Opus : vider la ligne `CLAUDE_MODELE` dans `.env`. Si tu veux Haiku comme défaut du code, il faut changer le résultat attendu de `test_ca1_claude_recoit_le_mot_et_sa_phrase` (F02) : à toi de le décider.
- F07 : article limité à 5 000 caractères, réécriture dans un onglet à part.
- F08 : 36 mots, dont 6 inventés. Le niveau n'est enregistré qu'au clic sur « Choisir ».
- Fiches F07 et F08 validées par délégation, et leurs tests aussi.
- Textes de marque : slogan, description, « Comment ça marche ». Sans humour, conformément à ta DA.

## 5. Avant l'oral (15 h)

- [ ] Essayer tout le parcours dans Chrome avec la vraie clé (section 1).
- [ ] Choisir **l'article de la démo** et le tester : un article en anglais avec un mot à double sens (« bank », « fair », « match »).
- [ ] Faire des **captures d'écran de secours** : bulle, surlignage, révision, « À mon niveau », options.
- [ ] Relire `docs/pitch-oral.md` (questions du client difficile).
- [ ] Préparer les deux scripts SQL de la démo (README, section « Montrer l'intégrité et les transactions »).
- [ ] Fusionner la branche dans `main` si tu veux montrer `main`.

## 6. À savoir

- Sur l'ancien PC, une autre session avait fait un travail proche sur la branche locale `claakecode/rlm-1a2804236f0`. Elle n'est **pas** poussée et je ne l'ai pas utilisée. La branche à prendre est `claakecode/rlm-1a28057b1d6`.
- Les outils que j'ai utilisés hors Docker (venv, PostgreSQL local, captures) étaient dans `C:/Users/ayman/aytrad-tools` sur l'ancien PC. Le nouveau PC n'en a pas besoin : Docker suffit.
