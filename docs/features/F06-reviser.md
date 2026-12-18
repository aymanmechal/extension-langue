# F06 : Réviser au bon moment

**Statut :** validée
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
- « Je savais » augmente l'étape de 1, jusqu'à 5, et rend le mot acquis (F13, décision du propriétaire du 2026-12-17) : il n'est plus à réviser. Avant F13, il revenait après 1, 3, 7, 14 ou 30 jours.
- « Je ne savais pas » remet l'étape à 0, et le mot revient le lendemain.

## Données touchées

`revisions` et `mots_utilisateur`. L'opération est transactionnelle : l'historique et la prochaine date doivent raconter la même chose.

## Interface

`GET /revisions` renvoie les mots du jour, toutes langues confondues, les plus en retard d'abord : `mot_id`, `langue`, `lemme`, `traduction`, `phrase`, `etape`. `POST /revisions` reçoit `mot_id` et `reussie`, et renvoie `etape` et `prochaine_revision`. Un mot absent de la liste de l'utilisateur, ou marqué connu, donne 404. Un mot pas encore dû peut être révisé : la règle s'applique de la même façon.

Popup : sous « Apprendre cette page », une ligne « N mots à réviser » et un bouton « Réviser ». La carte montre le mot et sa phrase, un bouton « Voir la réponse », puis la traduction et les boutons « Je savais » et « Je ne savais pas ».

## Critères d'acceptation

- [x] CA1 : Étant donné un mot dû aujourd'hui et un mot dû demain, alors seul le premier est proposé.
- [x] CA2 : Étant donné un mot à l'étape 1, quand je savais, alors il passe à l'étape 2 et revient dans 3 jours.
- [x] CA3 : Étant donné un mot à l'étape 4, quand je ne savais pas, alors il passe à l'étape 0 et revient demain.
- [x] CA4 : Étant donné une erreur après l'écriture de la révision, alors ni l'historique ni la date ne changent.
- [x] CA5 : Étant donné le mot d'un autre utilisateur, quand je le révise, alors je reçois 404.

## Cas d'erreur

- Aucun mot à réviser : le popup le dit.
- Demande invalide : 422 avec un message par champ : « Le mot est désigné par un nombre entier. », « La réponse doit valoir vrai ou faux. ». Tests : `api/tests/test_messages_422.py`.

## Hors périmètre

- Notifications.
- Algorithme adapté à chaque personne.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `db/init.sql` | table `revisions`, contrainte `revisions_mot_utilisateur_fk` |
| `api/app/depots/revisions.py` | SQL : mots du jour, écriture de la révision puis de la prochaine date |
| `api/app/routes/revisions.py` | `GET /revisions` et `POST /revisions`, une transaction |
| `api/app/main.py` | branche la route |
| `extension/fond/service-worker.js` | actions `revisions` et `reviser` |
| `extension/popup/popup.html`, `popup.js` | compteur, carte de révision, réponses |

**Tests :** `api/tests/test_f06_reviser.py` (API et base), `api/tests/test_f06_popup.py` (popup dans Chromium)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : interface précisée et fiche validée par délégation du propriétaire absent, à relire.
- 2026-12-16 : codée, à contrôler.
- 2026-12-17 : décision du propriétaire (F13, 13 h 18) : « Je savais » rend le mot acquis (`connu`, `acquis_le`, plus de prochaine révision) au lieu de l'avancer dans la répétition espacée. Assertion adaptée dans un commit séparé « décision du propriétaire » : `test_ca2_je_savais_avance_d_une_etape` attend `prochaine_revision` nulle. Voir [F13](F13-mots-acquis.md).
- 2026-12-18 : messages des erreurs 422 précisés (lot 4 du PLAN, voir F09). Tests de régression écrits, rouges, à valider avant le correctif.
