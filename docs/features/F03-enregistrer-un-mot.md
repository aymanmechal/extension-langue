# F03 : Enregistrer un mot

**Statut :** validée
**Priorité :** P1
**Dépend de :** F02

## Objectif

L'utilisateur garde un mot à apprendre avec sa phrase, ou indique qu'il le connaît déjà. Cela corrige aussi l'estimation faite à partir de son niveau.

## Parcours utilisateur

1. Dans la bulle, il clique sur « Apprendre » ou « Je connais ».
2. La bulle confirme le choix.
3. S'il retraduit ce mot plus tard, la bulle montre son statut et permet de le changer.

## Règles métier

- Le mot est enregistré sous sa forme de base : `run` et `running` sont un seul mot.
- « Apprendre » garde la traduction et la phrase, met l'étape à 0 et rend le mot disponible à la révision le jour même.
- « Je connais » vide la prochaine date de révision.
- Recommencer la même action ne crée pas de doublon et ne remet pas l'avancement à zéro.
- Repasser un mot connu en « à apprendre » remet l'étape à 0.
- Un utilisateur ne voit et ne modifie que ses mots.

## Données touchées

`mots` et `mots_utilisateur` (voir `docs/donnees.md`). L'opération est transactionnelle : pas de mot créé sans lien avec l'utilisateur.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `PUT /mots` | `langue`, `mot`, `statut`, `traduction`, `phrase` | 200, `id`, `lemme`, `statut` | 401, 422 |
| `GET /mots?langue=en` | | 200, liste des mots de l'utilisateur | 401, 422 |
| `DELETE /mots/{id}` | | 204 | 401, 404 |

`POST /traductions` (F02) renvoie en plus `statut`, nul si le mot n'est pas enregistré.

## Critères d'acceptation

- [x] CA1 : Étant donné un mot traduit, quand je clique sur « Apprendre », alors `GET /mots` le renvoie avec sa traduction et sa phrase.
- [x] CA2 : Étant donné `run` enregistré, quand j'enregistre `running`, alors il reste une seule ligne.
- [x] CA3 : Étant donné un mot à l'étape 3, quand je clique encore sur « Apprendre », alors il reste à l'étape 3.
- [x] CA4 : Étant donné un mot à apprendre, quand je clique sur « Je connais », alors son statut est `connu` et sa date de révision est vide.
- [x] CA5 : Étant donné un mot de l'utilisateur A, quand B liste ses mots ou supprime celui de A, alors B ne le voit pas et reçoit 404.
- [x] CA6 : Étant donné deux utilisateurs, quand ils enregistrent le même mot, alors il existe une ligne dans `mots` et deux dans `mots_utilisateur`.
- [x] CA7 : Étant donné un mot enregistré, quand je fais `docker compose down` puis `up`, alors il est toujours là.
- [x] CA8 : Étant donné une écriture SQL directe, alors PostgreSQL refuse un doublon, un mot à apprendre sans traduction et un mot connu avec une date de révision, en nommant la contrainte.

## Cas d'erreur

- « Apprendre » sans traduction : 422.
- API éteinte : la bulle garde la traduction et indique que le mot n'est pas enregistré.

## Hors périmètre

- Modifier une traduction à la main.
- Exporter ses mots.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `db/init.sql` | Tables `mots` et `mots_utilisateur`, avec leurs contraintes |
| `api/app/depots/mots.py` | SQL des mots : enregistrer, lister, lire le statut, supprimer |
| `api/app/routes/mots.py` | `PUT`, `GET` et `DELETE /mots`, transaction d'enregistrement |
| `api/app/routes/traductions.py` | Ajoute `statut` à la réponse |
| `api/app/main.py` | Déclare les routes, messages des nouveaux champs |
| `extension/fond/service-worker.js` | Action `enregistrer` |
| `extension/page/bulle.js` | Boutons « Apprendre » et « Je connais », statut, échec |

**Tests :** `api/tests/test_f03_enregistrer_un_mot.py` (API et base), `api/tests/test_f03_bulle.py` (navigateur), `api/tests/test_f03_regressions.py` (défaut trouvé au contrôle). CA7 se vérifie à la main.

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : fiche validée par le propriétaire.
- 2026-12-16 : tests validés par le propriétaire, avant le code. Un test de F02 attend maintenant aussi `statut`, avec son accord.
- 2026-12-16 : refaire la même action ne change rien, pas même la traduction ou la phrase. Changer de statut remet l'étape à 0.
- 2026-12-16 : contrôle indépendant « OK avec réserves ». Corrigé ensuite avec un test : un script de la page pouvait traduire et enregistrer un mot. Fonctionnalité close.
- 2026-12-16 : limites connues. La page peut lire le contenu de la bulle (shadow DOM ouvert). La bulle est en fin de page pour la touche Tab. « don't » a pour forme de base « do ». Supprimer un mot laisse sa ligne dans `mots`, partagée et sans donnée personnelle.
- 2026-12-16 : clé Claude facultative, à la demande du propriétaire. Sans clé, la bulle propose un champ « Ta traduction », car un mot à apprendre doit en avoir une.
