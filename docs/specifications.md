# Spécifications de Mot à mot

Document d'entrée des specs. Il donne la vue d'ensemble, découpe le produit en cinq périmètres et renvoie au détail : une fiche par fonctionnalité dans [features/](features/), l'avancement dans [features.json](features.json), le code dans [architecture.md](architecture.md), le schéma dans [donnees.md](donnees.md).

Règle de méthode : on n'implémente qu'une fiche au statut « validée », ses tests sont écrits depuis ses critères d'acceptation **avant** le code, et un résultat attendu n'est jamais modifié pour faire passer le code (voir [AGENTS.md](../AGENTS.md)).

## 1. Vision et problème

**Lis en VO. Garde les mots.**

Un francophone lit des articles en anglais ou en espagnol. Il bloque sur un mot, le traduit, puis l'oublie. La fois suivante, il le traduit encore. S'il traduit toute la page, il lit en français et ne progresse pas. Les applications de vocabulaire font réviser des listes sans lien avec ce qu'il lit.

Mot à mot laisse la page en VO, aide seulement sur le mot qui bloque, puis garde ce mot pour lui.

| | Google Traduction | Extension concurrente (français → japonais) | Mot à mot |
|---|---|---|---|
| Traduction | La page entière, ou une liste de sens hors contexte | Traduction avec la phonétique | Le sens du mot **dans sa phrase**, par Claude |
| Après la traduction | Rien n'est gardé | | Le mot est gardé avec sa phrase |
| Sur les autres sites | Rien | | Le mot est surligné partout, même conjugué ou au pluriel |
| Article entier | Tout traduire | | « Apprendre cette page » : jusqu'à 30 mots inconnus d'un clic |
| Mémoriser | À faire seul | Révision simple | Révision espacée : 1, 3, 7, 14 puis 30 jours |
| Article trop dur | Tout traduire | | « À mon niveau » : réécrit avec des mots connus |
| Niveau | Inconnu | | Niveau A1 à C1 par langue, test de vocabulaire intégré |
| Jeu | | | Quiz ludique (F09) |

Les cases vides ne sont pas documentées dans ce dépôt. Le pitch et les réponses aux objections sont dans [oral/pitch.md](oral/pitch.md), le contexte produit dans [projet.md](projet.md).

## 2. Utilisateurs

- **Lecteur francophone, niveau A1 à C1**, sur Chrome, sur ordinateur. Il lit en anglais ou en espagnol et veut progresser sans changer ses habitudes de lecture.
- Chaque utilisateur a un compte. Il ne voit et ne modifie que ses propres mots, niveaux, pages et révisions.

## 3. Périmètres

Statut : « close » signifie `passes: true` dans [features.json](features.json), après le verdict « OK » du contrôle indépendant. Toutes les routes, sauf l'inscription et la connexion, exigent un jeton de session (sinon 401).

### Périmètre 1 : Compte et niveau

**But :** retrouver ses mots sur tous les sites et après un redémarrage, être seul à les voir, et indiquer ce qu'on connaît déjà.

| Fonctionnalité | Fiche | Priorité | Statut |
|---|---|---|---|
| F01 Compte et niveau (A1 à C1 par langue, liens vers des tests gratuits) | [F01-compte-et-niveau.md](features/F01-compte-et-niveau.md) | P1 | close |
| F08 Test de vocabulaire (36 mots, dont 6 inventés ; niveau proposé, enregistré seulement si accepté) | [F08-test-de-vocabulaire.md](features/F08-test-de-vocabulaire.md) | P3 | close |
| F15 Supprimer mon compte et toutes ses données, après avoir redonné son mot de passe | [F15-supprimer-mon-compte.md](features/F15-supprimer-mon-compte.md) | P2 | brouillon |

- **Données :** `utilisateurs`, `sessions`, `niveaux`. F08 n'écrit rien elle-même : le niveau accepté passe par la route de F01.
- **Routes :** `POST /inscription`, `POST /connexion`, `POST /deconnexion`, `GET /niveaux`, `PUT /niveaux/{langue}`, `GET /tests-vocabulaire/{langue}`, `POST /tests-vocabulaire/{langue}`.
- **Interface :** popup (inscription, connexion), page des options (niveaux, liens, test).

### Périmètre 2 : Lecture et traduction

**But :** comprendre un mot sans quitter la page, revoir ses mots partout, et lire un article trop dur.

| Fonctionnalité | Fiche | Priorité | Statut |
|---|---|---|---|
| F02 Traduire un mot dans sa phrase (double-clic, bulle) | [F02-traduire-un-mot.md](features/F02-traduire-un-mot.md) | P1 | close |
| F04 Surligner ses mots à apprendre sur toutes les pages, sous toutes leurs formes | [F04-surligner.md](features/F04-surligner.md) | P1 | close |
| F07 À mon niveau : article réécrit avec des mots connus, pourcentage de mots connus avant et après | [F07-a-mon-niveau.md](features/F07-a-mon-niveau.md) | P2 | close |
| F10 Ma clé Claude, mon budget, plus de vitesse : cache des traductions, modèle rapide pour un mot, clé personnelle chiffrée, budget mensuel estimé | [F10-claude-cle-budget-vitesse.md](features/F10-claude-cle-budget-vitesse.md) | P2 | close |
| F12 Agir sur une sélection : menu « À mon niveau » et « Traduire » sur une sélection de plusieurs mots | [F12-agir-sur-une-selection.md](features/F12-agir-sur-une-selection.md) | P2 | close |
| F16 Limite d'appels à Claude par utilisateur et par jour (clé du serveur seulement) | [F16-limite-claude-par-jour.md](features/F16-limite-claude-par-jour.md) | P2 | brouillon |

- **Données :** lecture seule (`niveaux`, `mots`, `mots_utilisateur`). La réécriture n'est pas conservée. Depuis F10, la traduction d'un mot est gardée dans `traductions_cache` et chaque appel à Claude est noté dans `consommations_claude`.
- **Routes :** `POST /traductions`, `POST /analyses`, `POST /reecritures`.
- **Interface :** bulle dans la page (Shadow DOM), surlignage par l'API CSS Custom Highlight, bouton « À mon niveau » du popup, texte réécrit à la place de l'article avec un bandeau pour revenir au texte original.

### Périmètre 3 : Vocabulaire

**But :** garder un mot avec sa phrase, ou dire qu'on le connaît ; ajouter d'un clic les mots inconnus d'un article.

| Fonctionnalité | Fiche | Priorité | Statut |
|---|---|---|---|
| F03 Enregistrer un mot (« Apprendre » ou « Je connais »), retrouvé après un redémarrage | [F03-enregistrer-un-mot.md](features/F03-enregistrer-un-mot.md) | P1 | close |
| F05 Apprendre cette page : jusqu'à 30 mots inconnus, tous ou aucun | [F05-apprendre-cette-page.md](features/F05-apprendre-cette-page.md) | P1 | close |

- **Données :** `mots` (partagés, rien de personnel), `mots_utilisateur`, `pages`.
- **Routes :** `PUT /mots`, `GET /mots`, `DELETE /mots/{mot_id}`, `POST /pages`.
- **Interface :** boutons de la bulle, bouton « Apprendre cette page » du popup.
- F05 porte la transaction montrée à l'oral (voir section 4).

### Périmètre 4 : Apprentissage et jeu

**But :** retenir ses mots en les revoyant au bon moment, dans la phrase où on les a lus.

| Fonctionnalité | Fiche | Priorité | Statut |
|---|---|---|---|
| F06 Réviser : les mots du jour dans le popup, la réponse fixe la prochaine date | [F06-reviser.md](features/F06-reviser.md) | P2 | close |
| F09 Quiz ludique : traduction, mot, écoute, séries et record ; la partie compte comme une révision | [F09-quiz.md](features/F09-quiz.md) | P2 | close |
| F11 Tableau de bord : chiffres par langue, mes mots à trier, raccourcis ; thème sombre | [F11-tableau-de-bord.md](features/F11-tableau-de-bord.md) | P2 | close |
| F13 Mots acquis : un mot réussi en révision ou au quiz est acquis, plus surligné ; statistique « mots acquis grâce à Mot à mot » | [F13-mots-acquis.md](features/F13-mots-acquis.md) | P2 | close |

- **Données :** `revisions`, `mots_utilisateur` (`etape`, `prochaine_revision`).
- **Routes :** `GET /revisions`, `POST /revisions`, `GET /tableau` (F11, lecture seule).
- **Règle F06 :** « Je savais » avance d'une étape (au plus 5) ; la prochaine révision tombe 1, 3, 7, 14 puis 30 jours plus tard. « Je ne savais pas » remet l'étape à 0 et le mot revient le lendemain. Pas d'appel à Claude.
- **Règle F13 (décision du propriétaire, 2026-12-17) :** une révision réussie ou une bonne réponse au quiz rend le mot **acquis** (`connu`, `acquis_le` rempli) au lieu de l'avancer d'une étape : il n'est plus révisé, joué ni surligné. Il n'est pas supprimé, pour compter les mots acquis grâce à Mot à mot (`GET /tableau`, champ `acquis`). Un mot marqué « connu » à la main n'est pas acquis.

### Périmètre 5 : Mise en ligne

**But :** utiliser Mot à mot sans rien lancer sur sa machine, puis le publier sur le Chrome Web Store. Suite du travail : [PLAN.md](PLAN.md), lots 2 et 5.

| Fonctionnalité | Fiche | Priorité | Statut |
|---|---|---|---|
| F14 L'extension appelle l'API en ligne, sauf en mode développeur ; choix du serveur dans les options | [F14-api-en-ligne.md](features/F14-api-en-ligne.md) | P2 | brouillon |

- **Hébergement :** API sur Render (`render.yaml`), base sur Neon. Procédure : [publication.md](publication.md).

## 4. Exigences non fonctionnelles

### Sécurité

- Mots de passe hachés avec Argon2 (10 à 128 caractères). L'email est stocké en minuscules.
- Session : jeton aléatoire envoyé en `Authorization: Bearer`. La base ne garde que son SHA-256. Durée : 30 jours.
- Seul le service worker lit le jeton et appelle l'API. Une page web ne peut pas le voler.
- Isolation : toute requête SQL sur des données personnelles filtre sur l'utilisateur de la session, jamais sur un identifiant envoyé par le client. Les mots d'un autre compte sont invisibles et intouchables (tests `test_ca5_*` de F03 et F06). Valeurs SQL toujours passées en paramètres.
- La clé Claude reste dans l'API (`.env`). Elle n'apparaît jamais dans `extension/`, dans une réponse ou dans un log.
- Clé personnelle (F10) : envoyée une fois à l'API, stockée chiffrée par `pgp_sym_encrypt` avec `CLE_CHIFFREMENT`, jamais renvoyée ; seuls ses 4 derniers caractères s'affichent.
- Budget (F10) : estimation à partir de notre compteur de tokens et des prix publics, **pas** le solde Anthropic. Budget atteint : 402 avant tout appel à Claude.
- Le texte venu d'une page web ou de Claude s'affiche avec `textContent`, jamais `innerHTML`.
- L'API et PostgreSQL n'écoutent que sur la machine locale (`127.0.0.1:8000`). Aucune origine web n'est autorisée par CORS ; l'extension passe par `host_permissions`.
- Erreurs au format `{"detail": "message lisible"}`, sans détail interne ni SQL.

### Intégrité

Chaque règle est portée par une contrainte PostgreSQL **nommée** (`db/init.sql`), pour que PostgreSQL dise laquelle refuse une écriture. Exemples : `utilisateurs_email_unique`, `niveaux_niveau_valide`, `mots_langue_lemme_unique`, `mots_utilisateur_traduction_si_a_apprendre`, `mots_utilisateur_revision_si_a_apprendre`, `mots_utilisateur_page_fk` (clé étrangère composite : impossible de rattacher son mot à la page d'un autre), `revisions_mot_utilisateur_fk`. La liste complète et la raison de chacune sont dans [donnees.md](donnees.md). `db/demo/contraintes.sql` montre six violations refusées directement en SQL.

### Transactions

| Opération | Écritures dans une même transaction | Pourquoi ensemble |
|---|---|---|
| Inscription (F01) | `utilisateurs`, `sessions` | Pas de compte créé avec une réponse en erreur |
| Enregistrer un mot (F03) | `mots`, `mots_utilisateur` | Pas de mot orphelin |
| Apprendre cette page (F05) | `pages`, `mots`, `mots_utilisateur` (jusqu'à 61 lignes) | Une page « apprise » avec la moitié de ses mots serait fausse, sans que l'utilisateur le sache |
| Réviser (F06) | `revisions`, `mots_utilisateur` | L'historique et la prochaine date doivent raconter la même chose |

- Aucun appel à Claude pendant une transaction ouverte : F05 demande les traductions **avant** d'ouvrir la transaction.
- Démonstration : `db/demo/echec_12e_mot.sql` (échec au 12ᵉ mot, rien de conservé) et les tests `test_ca5_une_erreur_au_12e_mot_annule_tout` (F05) et `test_ca4_une_erreur_apres_l_historique_annule_tout` (F06).

### Tests

- Les tests n'appellent jamais le vrai Claude : un faux serveur Claude (`api/conftest.py`) est actif pour toute la suite. Le vrai est payant et variable.
- Vraie base PostgreSQL jetable (service `db-tests`, en mémoire) et vrai Chromium (Playwright) pour les parcours dans l'extension.
- Commande : `docker compose run --rm tests`.

### Limites

| Limite | Valeur | Où |
|---|---|---|
| Mots ajoutés par « Apprendre cette page » | 30 par clic | `MOTS_PAR_CLIC`, `api/app/routes/pages.py` |
| Texte envoyé à « Apprendre cette page » | 100 000 caractères | `api/app/routes/pages.py` |
| Article réécrit par « À mon niveau » | 5 000 caractères, refus clair au-delà, sans appeler Claude | `LONGUEUR_MAX`, `api/app/routes/reecritures.py` |
| Formes envoyées pour le surlignage | 1 à 5 000 par demande | `api/app/routes/analyses.py` |
| Mot | 1 à 60 caractères | `api/app/routes/mots.py`, `traductions.py` |
| Phrase, traduction | 500 caractères | `api/app/routes/mots.py`, `traductions.py` |
| Mots supposés connus selon le niveau (A1 à C1) | 500, 1 000, 2 000, 4 000, 8 000 | [architecture.md](architecture.md), « Mot connu : la règle unique » |

### Sans clé Claude

La clé est facultative. Sans elle, l'API répond 503 avec « clé Claude manquante dans .env ». Comptes, enregistrement, surlignage, révision et test de vocabulaire fonctionnent ; la bulle propose d'écrire sa propre traduction. « Apprendre cette page » et « À mon niveau » ont besoin de la clé. Coût et choix du modèle : [cle-api.md](cle-api.md).

## 5. Contraintes

- Tout se lance avec Docker Compose (`db`, `api`, et `db-tests` et `tests` pour les tests).
- Extension Chrome Manifest V3 en JavaScript sans compilation, Chrome 123 au moins.
- API Python FastAPI, SQL écrit à la main avec psycopg, PostgreSQL 17 (15 au moins pour `ON DELETE SET NULL (colonne)`).
- Claude par le SDK `anthropic` : Opus 5.5 par défaut dans le code, modèle réglable par `CLAUDE_MODELE` (Haiku 5.5 dans `.env.example`).
- Exigences du cours : [consigne.md](../consigne.md).

## 6. Hors périmètre

- Firefox, mobile, PDF, autres langues que l'anglais et l'espagnol.
- Hébergement en ligne (plan dans [publication.md](publication.md)).
- Mot de passe oublié, vérification de l'email, limitation des tentatives de connexion.
- Expressions de plusieurs mots, prononciation audio.
- Cadres intégrés (`iframe`), vidéos.
- Notifications de révision, algorithme de révision adapté à chaque personne.
- Choix du fournisseur d'IA par l'utilisateur (« Apporte ta clé »), reporté après l'oral.

Le détail est dans la section « Hors périmètre » de chaque fiche.

## 7. Traçabilité

| Fonctionnalité | Fiche | Tests (`api/tests/`) |
|---|---|---|
| F01 | [F01-compte-et-niveau.md](features/F01-compte-et-niveau.md) | `test_f01_compte_et_niveau.py`, `test_f01_regressions.py` |
| F02 | [F02-traduire-un-mot.md](features/F02-traduire-un-mot.md) | `test_f02_traduire_un_mot.py`, `test_f02_bulle.py`, `test_f02_phrase.py`, `test_f02_regressions.py` |
| F03 | [F03-enregistrer-un-mot.md](features/F03-enregistrer-un-mot.md) | `test_f03_enregistrer_un_mot.py`, `test_f03_bulle.py`, `test_f03_regressions.py` |
| F04 | [F04-surligner.md](features/F04-surligner.md) | `test_f04_surligner.py`, `test_f04_regressions.py` |
| F05 | [F05-apprendre-cette-page.md](features/F05-apprendre-cette-page.md) | `test_f05_apprendre_cette_page.py`, `test_f05_popup.py`, `test_f05_regressions.py`, `test_f05_controle.py` |
| F06 | [F06-reviser.md](features/F06-reviser.md) | `test_f06_reviser.py`, `test_f06_popup.py` |
| F07 | [F07-a-mon-niveau.md](features/F07-a-mon-niveau.md) | `test_f07_a_mon_niveau.py`, `test_f07_lecture.py`, `test_f07_dans_la_page.py` |
| F12 | [F12-agir-sur-une-selection.md](features/F12-agir-sur-une-selection.md) | `test_f12_selection.py`, `test_f12_passage.py` |
| F09 | [F09-quiz.md](features/F09-quiz.md) | `test_f09_quiz.py`, `test_f09_quiz_page.py` |
| F08 | [F08-test-de-vocabulaire.md](features/F08-test-de-vocabulaire.md) | `test_f08_test_de_vocabulaire.py`, `test_f08_options.py` |
| F10 | [F10-claude-cle-budget-vitesse.md](features/F10-claude-cle-budget-vitesse.md) | `test_f10_claude.py`, `test_f10_options.py`, `test_f10_controle.py` |
| F11 | [F11-tableau-de-bord.md](features/F11-tableau-de-bord.md) | `test_f11_tableau.py`, `test_f11_tableau_page.py` |
| F13 | [F13-mots-acquis.md](features/F13-mots-acquis.md) | `test_f13_acquis.py`, `test_f13_acquis_page.py` |
| F14 | [F14-api-en-ligne.md](features/F14-api-en-ligne.md) | à écrire après validation de la fiche |
| F15 | [F15-supprimer-mon-compte.md](features/F15-supprimer-mon-compte.md) | à écrire après validation de la fiche |
| F16 | [F16-limite-claude-par-jour.md](features/F16-limite-claude-par-jour.md) | à écrire après validation de la fiche |
| Sans clé Claude (F02, F03, popup) | décision du 2026-12-16, voir [journal.md](journal.md) | `test_sans_cle_claude.py` |

Les fichiers `*_regressions.py` et `*_controle.py` ajoutent des tests pour des défauts trouvés à l'essai ou au contrôle indépendant ; les tests validés avant le code n'ont pas été modifiés, sauf les cas acceptés par le propriétaire et notés dans [journal.md](journal.md). Chaque test cite son critère d'acceptation (CA) quand il en couvre un. Les fichiers de code de chaque fonctionnalité sont dans la section « Carte du code » de sa fiche.
