# F06 : Réviser au bon moment

**Statut :** validée (par délégation du propriétaire, 2026-12-17)
**Priorité :** P2
**Dépend de :** F03

## Objectif

L'utilisateur revoit chaque mot juste avant de l'oublier, dans la phrase où il l'a rencontré.

## Parcours utilisateur

1. Le popup indique combien de mots sont à réviser.
2. Il voit le mot dans sa phrase, cherche le sens, puis affiche la réponse.
3. Il répond « Je savais » ou « Je ne savais pas », et passe au suivant.

## Règles métier

- Un mot est à réviser si sa date est aujourd'hui ou passée.
- « Je savais » augmente l'étape de 1, jusqu'à 5. Le mot revient après 1, 3, 7, 14 ou 30 jours selon la nouvelle étape.
- « Je ne savais pas » remet l'étape à 0, et le mot revient le lendemain.
- Seul un mot à apprendre et dû aujourd'hui se révise. Une seconde réponse au même mot le même jour est refusée : un double-clic ne le fait pas avancer deux fois.
- La date du jour est celle de PostgreSQL (`current_date`).

## Données touchées

`revisions` et `mots_utilisateur`. L'opération est transactionnelle : l'historique et la prochaine date doivent raconter la même chose.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `GET /revisions` | aucune | 200, liste de `mot_id`, `langue`, `mot`, `phrase`, `traduction`, `etape`, du plus ancien au plus récent | 401 |
| `POST /revisions` | `mot_id`, `reussie` | 200, `etape`, `prochaine_revision` | 401, 404 pas mon mot ou pas dû aujourd'hui, 422 |

Popup : « N mots à réviser » et un bouton « Réviser ». Une carte montre le mot et sa phrase, puis « Voir la réponse » montre la traduction, puis « Je savais » ou « Je ne savais pas » passe au mot suivant.

## Critères d'acceptation

- [ ] CA1 : Étant donné un mot dû aujourd'hui et un mot dû demain, alors seul le premier est proposé.
- [ ] CA2 : Étant donné un mot à l'étape 1, quand je savais, alors il passe à l'étape 2 et revient dans 3 jours.
- [ ] CA3 : Étant donné un mot à l'étape 4, quand je ne savais pas, alors il passe à l'étape 0 et revient demain.
- [ ] CA4 : Étant donné une erreur après l'écriture de la révision, alors ni l'historique ni la date ne changent.
- [ ] CA5 : Étant donné le mot d'un autre utilisateur, quand je le révise, alors je reçois 404.
- [ ] CA6 : Étant donné un mot déjà révisé aujourd'hui, quand j'envoie une seconde réponse, alors je reçois 404 et rien ne change.
- [ ] CA7 : Étant donné une écriture SQL directe d'une révision pour un mot que l'utilisateur n'a pas enregistré, alors PostgreSQL la refuse et nomme la contrainte.
- [ ] CA8 : Étant donné deux mots dus, quand je les révise dans le popup, alors chacun montre sa phrase puis sa traduction, et le popup finit par dire qu'il n'y a plus rien à réviser.

## Cas d'erreur

- Aucun mot à réviser : le popup le dit.

## Hors périmètre

- Notifications.
- Algorithme adapté à chaque personne.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `db/init.sql` | Table `revisions` et sa clé étrangère composite nommée |
| `db/maj/2026-12-17-revisions.sql` | Ajoute `revisions` à une base existante, sans perte de données |
| `api/app/depots/revisions.py` | SQL : mots du jour, verrou du mot dû, historique, prochaine date |
| `api/app/routes/revisions.py` | `GET /revisions`, `POST /revisions`, calcul de l'étape et de l'intervalle |
| `api/app/main.py` | Déclare la route, messages des nouveaux champs |
| `extension/fond/service-worker.js` | Actions `revisions` et `reviser` |
| `extension/popup/popup.html`, `popup.css`, `popup.js` | Nombre de mots dus, carte de révision, vidée au changement de compte |
| `docs/architecture.md`, `docs/donnees.md` | Flux de révision, table et mise à jour d'une base existante |

**Tests :** `api/tests/test_f06_reviser.py` (API et base), `api/tests/test_f06_popup.py` (navigateur)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-17 : le propriétaire, absent, a demandé de finir le projet : fiche complétée et validée par délégation, à relire. Ajouts : refus d'une seconde réponse le même jour (CA6), contrainte nommée (CA7), parcours du popup (CA8).
- 2026-12-17 : tests écrits avant le code, puis code.
