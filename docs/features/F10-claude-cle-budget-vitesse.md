# F10 : Ma clé Claude, mon budget, plus de vitesse

**Statut :** validée (décision du propriétaire, 2026-12-17)
**Priorité :** P2
**Périmètre :** Lecture et traduction (vitesse), Compte (clé et budget)
**Dépend de :** F01, F02

## Objectif

La traduction d'un mot arrive plus vite, et coûte moins. Chaque utilisateur peut aussi apporter sa propre clé Claude et se fixer un budget mensuel, avec une barre qui montre ce qu'il lui reste.

## Parcours utilisateur

1. Il double-clique sur un mot. La bulle s'ouvre tout de suite avec « Traduction en cours… » (déjà le cas depuis F02), puis la traduction s'affiche. Un mot déjà traduit dans la même phrase s'affiche sans attendre Claude.
2. Dans les options, section « Claude » : il saisit « Ta clé API Claude », clique « Enregistrer ». La page affiche « Clé enregistrée, se termine par …abcd ». « Supprimer » l'efface.
3. Dans la même section, il fixe un « Budget mensuel ($) ». Les options et le popup affichent « Budget Claude ce mois : X % restant ».
4. Budget atteint : la traduction, « Apprendre cette page » et « À mon niveau » affichent « Budget Claude du mois atteint. Augmente-le dans les options. ».

## Règles métier

### Vitesse (priorité)

- **Cache** : une traduction obtenue est gardée pour la même langue, la même forme de base et la même phrase. Une nouvelle demande identique, de n'importe quel utilisateur, est servie depuis la base sans appeler Claude, donc sans coût ni budget. Le cache ne contient rien de personnel (pas d'utilisateur).
- **Modèle rapide** : la traduction d'un mot utilise `CLAUDE_MODELE_MOT`. `.env.example` le met à `claude-haiku-5-5`. Vide : le modèle de `CLAUDE_MODELE`, puis `claude-opus-5-5`, le défaut du code (le test F02 CA1 l'exige).
- **Requête courte** : consigne réduite et `max_tokens` = 1024 pour un mot, au lieu de 8000. Pas plus bas : les modèles 5.5 réfléchissent d'abord (environ 140 tokens de réflexion mesurés), et une réponse coupée donnerait une erreur 502.

### Consommation et budget

- Après chaque appel réussi à Claude (traduction d'un mot, « Apprendre cette page », « À mon niveau »), l'API enregistre une ligne : utilisateur, date, modèle, tokens d'entrée et de sortie, coût estimé en dollars. L'insertion se fait **après** l'appel, dans sa propre courte transaction.
- Coût estimé = tokens d'entrée × prix d'entrée + tokens de sortie × prix de sortie, avec les prix par million de tokens de `docs/cle-api.md` : Haiku 5.5 0,10 / 0,50 $, Sonnet 5.5 2 / 10 $, Opus 5.5 4 / 20 $. Modèle inconnu : prix d'Opus, pour ne jamais sous-estimer.
- Le mois est le mois civil en cours (heure du serveur PostgreSQL).
- Budget facultatif, en dollars, strictement positif, 10 000 $ au plus. `null` le retire.
- Si la dépense du mois atteint ou dépasse le budget, tout appel à Claude est refusé **avant** l'appel : code 402, « Budget Claude du mois atteint. Augmente-le dans les options. ». Une traduction en cache reste servie.
- Pourcentage restant = (budget − dépense) / budget × 100, arrondi à l'unité, jamais sous 0. `null` sans budget.
- **Phrase honnête pour l'oral :** « Ce pourcentage est une estimation calculée à partir de notre propre compteur de tokens et des prix publics. Ce n'est pas le solde de votre compte Anthropic : l'API ne donne pas ce solde avec une clé normale. »

### Clé personnelle

- La clé est envoyée une fois à l'API (`PUT /claude/cle`), puis stockée **chiffrée** par PostgreSQL (`pgp_sym_encrypt`, extension `pgcrypto`) avec le secret `CLE_CHIFFREMENT` du `.env`. Le secret passe en paramètre SQL, jamais dans le texte de la requête ni dans un log.
- La clé n'est **jamais renvoyée** : seuls ses 4 derniers caractères sont gardés en clair pour l'affichage « se termine par …abcd ».
- Format accepté : commence par `sk-ant-`, de 20 à 300 caractères, sans espace.
- Si l'utilisateur a sa clé, ses appels à Claude l'utilisent ; sinon, celle du serveur. Le budget s'applique dans les deux cas.
- Sans `CLE_CHIFFREMENT` configuré, `PUT /claude/cle` répond 503 « Clé personnelle indisponible : CLE_CHIFFREMENT manque dans .env. ».

## Données touchées

- Nouvelles tables (voir `docs/donnees.md`) : `traductions_cache`, `consommations_claude`, `comptes_claude`. Script pour une base existante : `db/maj/2026-12-17-claude.sql`.
- Lecture avant l'appel, une courte transaction : cache, compte Claude (clé déchiffrée, budget, dépense du mois).
- Écriture après l'appel, une courte transaction : la consommation, et pour un mot la ligne du cache.

## Interface

- `GET /claude/compte` → 200 `{"cle_perso": bool, "fin_cle": str|null, "budget_usd": number|null, "depense_usd": number, "pourcentage_restant": number|null}`. Contrat partagé avec le tableau de bord.
- `PUT /claude/budget` `{"budget_usd": number|null}` → 200, même réponse. 422 si ≤ 0 ou > 10 000.
- `PUT /claude/cle` `{"cle": str}` → 200, même réponse. 422 si le format est faux. 503 sans `CLE_CHIFFREMENT`.
- `DELETE /claude/cle` → 200, même réponse.
- Toutes : 401 sans session. Elles ne concernent que l'utilisateur de la session.
- `POST /traductions`, `POST /pages`, `POST /reecritures` : 402 si le budget est atteint.
- Options : section « Claude » (clé, budget, barre). Popup : barre « Budget Claude ce mois : X % restant » si un budget est fixé.

## Critères d'acceptation

- [ ] CA1 : Étant donné un mot déjà traduit dans la même phrase et la même langue, quand on le redemande (même par un autre utilisateur), alors la réponse est la même et le faux Claude n'a été appelé qu'une fois.
- [ ] CA2 : Une phrase différente, ou une autre langue, rappelle Claude.
- [ ] CA3 : Avec `CLAUDE_MODELE_MOT=claude-haiku-5-5`, la traduction d'un mot demande Haiku, avec `max_tokens` ≤ 1024 ; sans rien de configuré, Opus (F02 CA1 inchangé).
- [ ] CA4 : Après un appel, une ligne de consommation existe pour l'utilisateur, avec le modèle, les tokens et le coût estimé ; `GET /claude/compte` renvoie la dépense du mois.
- [ ] CA5 : Avec un budget fixé et une dépense du mois qui l'atteint, `/traductions`, `/pages` et `/reecritures` répondent 402 avec le message clair, sans appeler Claude. La dépense d'un mois passé ne compte pas.
- [ ] CA6 : `PUT /claude/budget` refuse 0, un négatif et plus de 10 000 (422), accepte `null` ; le pourcentage restant est juste.
- [ ] CA7 : Une clé enregistrée est chiffrée en base (le texte de la clé n'y apparaît pas), n'est jamais renvoyée par l'API, et `fin_cle` vaut ses 4 derniers caractères. Les appels de l'utilisateur partent avec sa clé ; ceux d'un autre utilisateur avec celle du serveur.
- [ ] CA8 : Isolation : un utilisateur ne voit ni la clé, ni le budget, ni la dépense d'un autre ; supprimer sa clé ne touche pas celle d'un autre.
- [ ] CA9 : Contraintes nommées : budget positif, tokens et coût positifs, clé et fin de clé présentes ensemble.
- [ ] CA11 (ajouté le 2026-12-17, 13 h 15, décision du propriétaire) : Étant donné un mot déjà dans ma liste avec une traduction (quelle que soit la forme double-cliquée), quand je le double-clique, la bulle affiche ma traduction et mon statut, sans appel à Claude, même sans clé. Le mot d'un autre utilisateur ne compte pas. Choix assumé : ma traduction gardée passe avant le sens exact dans la nouvelle phrase.
- [ ] CA10 : Options : enregistrer une clé affiche « se termine par … » sans jamais afficher la clé ; fixer un budget affiche la barre ; le popup affiche aussi la barre.

## Cas d'erreur

- 401 sans session, 402 budget atteint, 422 entrée invalide, 503 sans `CLE_CHIFFREMENT` ou si Claude ne répond pas (clé perso refusée par Anthropic comprise).

## Hors périmètre

- Le solde réel du compte Anthropic (non disponible avec une clé normale).
- Vérifier la clé auprès d'Anthropic à l'enregistrement : un appel payant et non testable.
- Compter les tokens d'un appel dont la réponse est inutilisable (502) : il n'est pas enregistré.

## Mesures de latence (2026-12-17, vraie clé, un appel curl par modèle, mot « bank » dans « She left the bank. »)

| Réglage | Haiku 5.5 | Opus 5.5 |
|---|---|---|
| `effort: low`, `max_tokens` 1024 (réglage retenu) | 1,46 s | 3,49 s |
| Haiku avec réflexion désactivée (Opus la refuse) | 1,27 s | refusé (400) |
| Cache en base (CA1) | pas d'appel à Claude | pas d'appel à Claude |

Les deux modèles répondent (HTTP 200). Haiku est environ 2,4 fois plus rapide et 40 fois moins cher qu'Opus pour un mot. Avec `max_tokens` 60, les deux modèles s'arrêtent avant de répondre (60 tokens de réflexion) : d'où 1024.

## Carte du code

| Fichier | Rôle |
|---|---|
| `db/init.sql` | Extension `pgcrypto`, tables `traductions_cache`, `consommations_claude`, `comptes_claude`, contraintes nommées |
| `db/maj/2026-12-17-claude.sql` | Même ajout pour une base existante |
| `api/app/ia.py` | `_client(cle)` : clé perso ou du serveur ; `Consommation` (tokens) renvoyée par chaque appel ; consigne courte, `CLAUDE_MODELE_MOT` et `max_tokens` 1024 pour un mot |
| `api/app/compte_claude.py` | Prix par modèle, coût estimé, état du compte, `cle_pour_appeler` (402 si budget atteint), `noter` après l'appel |
| `api/app/depots/claude.py` | SQL : cache, consommation, dépense du mois, clé chiffrée et déchiffrée, budget, toujours filtré sur l'utilisateur de la session |
| `api/app/routes/claude.py` | `GET /claude/compte`, `PUT /claude/budget`, `PUT` et `DELETE /claude/cle` |
| `api/app/routes/traductions.py` | Cache d'abord, puis ma traduction gardée (CA11), puis budget et clé, Claude, consommation et cache après l'appel |
| `api/app/routes/pages.py`, `api/app/routes/reecritures.py` | Budget et clé avant l'appel, consommation après |
| `api/app/main.py` | Route `/claude`, messages d'erreur `budget_usd` et `cle` |
| `api/conftest.py` | Le faux Claude garde les en-têtes, dont la clé utilisée |
| `api/tests/conftest.py` | Vide aussi `traductions_cache` avant chaque test |
| `extension/budget.js` | Barre « Budget Claude ce mois : X % restant », commune au popup et aux options |
| `extension/fond/service-worker.js` | Actions `compteClaude`, `budgetClaude`, `cleClaude`, `supprimerCleClaude` |
| `extension/options/options.*` | Section « Claude » : clé (Enregistrer, Supprimer), budget, barre |
| `extension/popup/popup.*` | Barre du budget si un budget est fixé |
| `docker-compose.yml`, `.env.example` | `CLAUDE_MODELE_MOT`, `CLE_CHIFFREMENT` |

**Tests :** `api/tests/test_f10_claude.py`, `api/tests/test_f10_options.py`, `api/tests/test_f10_controle.py` (régression du premier contrôle), `api/tests/test_f10_mot_enregistre.py` (CA11)

## Journal

- 2026-12-17 : la bulle avait déjà un état de chargement immédiat (« Traduction en cours… », F02) : rien à changer côté bulle.
- 2026-12-17 : décision du propriétaire, F02 CA5 « rien n'est écrit en base » devient « aucun mot n'est enregistré pour l'utilisateur » : le cache et la consommation écrivent désormais à chaque traduction. Test modifié dans un commit séparé, avant le code.
- 2026-12-17 : réflexion désactivée non retenue : Opus, le défaut du code, la refuse.
- 2026-12-17 : le SDK `anthropic` 2.21 envoie la clé dans `Authorization: Bearer`, pas dans `x-api-key`. Le faux Claude (`api/conftest.py`, outil de test, pas un résultat attendu) range donc la clé reçue sous `x-api-key` ; le test CA7 n'a pas changé.
- 2026-12-17 : `api/tests/conftest.py` vide aussi `traductions_cache` avant chaque test (commit séparé, avant le code) : sinon une traduction en cache d'un test précédent empêcherait l'appel attendu au faux Claude.
- 2026-12-17 : un appel dont la réponse est inutilisable (502) n'est pas compté : limite connue, l'estimation peut être un peu basse.
- 2026-12-17 : suite complète 325 tests verts (287 avant F10, plus 38), ruff check et ruff format sans erreur. Contrôle indépendant par le `verificateur` encore à faire : `passes` reste à false.
- 2026-12-17 : contrôle indépendant KO. Un budget de 0,001 $ donnait 500, après l'arrondi PostgreSQL à 0,00. Corrigé : test de régression `api/tests/test_f10_controle.py`, budget minimum 0,01 $ (API et options). Le client Claude n'est plus gardé que pour la dernière clé (`lru_cache(maxsize=1)`), pour qu'une clé perso déchiffrée ne reste pas en mémoire.
- 2026-12-17, 13 h 15 : CA11 ajouté à la demande du propriétaire (« ne pas retraduire un mot déjà dans ma base »). Tests `test_f10_mot_enregistre.py` écrits avant le code.
- 2026-12-17, 13 h 20 : décision du propriétaire, conséquence de CA11. `test_sans_cle_claude.py::test_un_mot_deja_enregistre_montre_sa_traduction` n'exige plus l'avis « clé manquante » pour un mot déjà dans la liste : ce mot n'a plus besoin de Claude. Le reste du test (traduction et statut gardés affichés, pas de champ) est inchangé. Commit séparé, avant le code.
- 2026-12-17, 13 h 28 : contrôle indépendant KO sur CA11 : le cache partagé était lu avant ma traduction gardée (une autre traduction de la même phrase l'emportait). Test de régression `c4b8088` avant le code, puis ma traduction est lue avant le cache. Flux mis à jour dans architecture.md.
- 2026-12-17, 13 h 33 : second contrôle indépendant de CA11 : OK (rapport F10-CA11-bis).
