# F01 : Compte et niveau

**Statut :** validée
**Priorité :** P1
**Dépend de :** aucune

## Objectif

L'utilisateur crée un compte pour retrouver ses mots et être seul à les voir. Il indique son niveau par langue, pour que l'extension sache quels mots il connaît sans doute déjà.

## Parcours utilisateur

1. Il ouvre le popup et s'inscrit avec un email et un mot de passe.
2. Il arrive sur les options et choisit un niveau de A1 à C1 pour l'anglais, l'espagnol ou les deux.
3. S'il ne connaît pas son niveau, il ouvre un des tests proposés, puis revient le choisir.
4. Plus tard, il se connecte ou se déconnecte depuis le popup.

## Règles métier

- L'email est enregistré en minuscules et sans espaces autour. Il est unique.
- Le mot de passe fait de 10 à 128 caractères. Il est haché avec Argon2.
- La session dure 30 jours. La déconnexion la supprime en base.
- Le message d'échec de connexion est le même pour un email inconnu et un mauvais mot de passe.
- Le niveau est facultatif et modifiable. Une langue sans niveau n'a aucun mot supposé connu.
- Liens proposés, vérifiés le 2026-12-16 : pour l'anglais, [EF SET](https://www.efset.org/) et [Cambridge](https://www.cambridgeenglish.org/test-your-english/) ; pour l'espagnol, [Sprachcaffe](https://www.sprachcaffe.com/english/language-test/spanish-test.htm) ; pour les deux, [DIALANG](https://dialang.net/).

## Données touchées

`utilisateurs`, `sessions` et `niveaux` (voir `docs/donnees.md`). L'inscription est transactionnelle : le compte et sa première session sont créés ensemble.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `POST /inscription` | `email`, `mot_de_passe` | 201, `jeton`, `expire_le` | 409 email déjà pris, 422 |
| `POST /connexion` | `email`, `mot_de_passe` | 200, `jeton`, `expire_le` | 401 |
| `POST /deconnexion` | | 204 | 401 |
| `GET /niveaux` | | 200, `{"en": "B1", "es": null}` | 401 |
| `PUT /niveaux/{langue}` | `niveau` | 200, `langue`, `niveau` | 401, 404 langue inconnue, 422 |

Le jeton est envoyé dans l'en-tête `Authorization: Bearer`. Écrans : popup (inscription, connexion) et options (niveaux, liens).

## Critères d'acceptation

- [x] CA1 : Étant donné un email libre, quand je m'inscris, alors je reçois un jeton qui donne accès à `GET /niveaux`.
- [x] CA2 : Étant donné `Ana@exemple.fr` déjà inscrit, quand je m'inscris avec `ana@exemple.fr`, alors je reçois 409 et il reste un seul compte.
- [x] CA3 : Étant donné un compte, quand je lis la base, alors ni le mot de passe ni le jeton n'y figurent en clair.
- [x] CA4 : Étant donné un mauvais mot de passe ou un email inconnu, quand je me connecte, alors je reçois le même 401.
- [x] CA5 : Étant donné une session supprimée ou expirée, quand j'utilise son jeton, alors je reçois 401.
- [x] CA6 : Étant donné le niveau B1 choisi en anglais, quand je choisis B2, alors `GET /niveaux` renvoie B2 et il reste une seule ligne pour l'anglais.
- [x] CA7 : Étant donné deux comptes, quand l'un change son niveau, alors celui de l'autre ne change pas.
- [x] CA8 : Étant donné une écriture SQL directe du niveau `Z9`, alors PostgreSQL la refuse et nomme la contrainte.
- [x] CA9 : Étant donné une erreur provoquée à la création de la session, quand je m'inscris, alors aucun compte n'est conservé.

## Cas d'erreur

- Email mal formé ou mot de passe trop court : 422, avec un message clair à côté du champ.
- API éteinte : le popup indique que le serveur local ne répond pas.
- Session expirée : le popup revient à la connexion.

## Hors périmètre

- Mot de passe oublié et vérification de l'email : ils demanderaient un envoi d'emails.
- Limitation des tentatives de connexion : l'API n'écoute que sur la machine locale. À ajouter avant toute mise en ligne.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `docker-compose.yml`, `.env.example` | Services et variables à remplir |
| `api/Dockerfile`, `api/requirements.txt`, `api/requirements-dev.txt`, `api/pyproject.toml` | Images de l'API et des tests, dépendances, réglages |
| `db/init.sql` | Tables `langues`, `utilisateurs`, `sessions`, `niveaux` |
| `api/app/main.py` | Application, messages d'erreur 422 et 500, valeurs refusées par PostgreSQL |
| `api/app/bd.py` | Ouvre une transaction PostgreSQL |
| `api/app/securite.py` | Argon2, jetons, utilisateur de la session |
| `api/app/routes/comptes.py` | Inscription, connexion, déconnexion |
| `api/app/routes/niveaux.py` | Lire et choisir un niveau |
| `api/app/depots/comptes.py` | SQL des comptes et des sessions |
| `api/app/depots/niveaux.py` | SQL des niveaux |
| `extension/manifest.json` | Permissions et points d'entrée |
| `extension/fond/service-worker.js` | Appels à l'API, garde du jeton |
| `extension/langues.js` | Noms des langues et niveaux, liens vers les tests |
| `extension/commun.css` | Styles partagés |
| `extension/popup/popup.html`, `popup.css`, `popup.js` | Inscription, connexion, résumé des niveaux |
| `extension/options/options.html`, `options.css`, `options.js` | Choix des niveaux |

**Tests :** `api/tests/test_f01_compte_et_niveau.py`, `api/tests/test_f01_regressions.py` (défaut trouvé au contrôle), `api/tests/conftest.py`

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : fiche validée par le propriétaire.
- 2026-12-16 : tests validés par le propriétaire, avant le code.
- 2026-12-16 : la réponse 422 ajoute `champs` (un message par champ), pour afficher l'erreur à côté du bon champ.
- 2026-12-16 : contrôle indépendant « OK avec réserves ». Corrigé : un caractère nul donnait 500 au lieu de 422. Chrome 123 est le minimum, à cause de `light-dark()`.
- 2026-12-16 : second contrôle indépendant « OK ». Fonctionnalité close.
