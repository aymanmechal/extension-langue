# F05 : Apprendre cette page

**Statut :** validée
**Priorité :** P1
**Dépend de :** F03

## Objectif

L'utilisateur ajoute d'un seul clic les mots inconnus d'un article. C'est aussi la transaction présentée à l'oral : tous les mots s'ajoutent, ou aucun.

## Parcours utilisateur

1. Sur un article, il ouvre le popup et clique sur « Apprendre cette page ».
2. Le popup montre que la demande est en cours.
3. Il affiche les mots ajoutés avec leur traduction, et combien il en reste.
4. Les mots se surlignent dans l'article. Un nouveau clic ajoute les suivants.

## Règles métier

- Le texte vient du premier élément `article` visible, sinon `main` visible, sinon `body`. Il est limité à 100 000 caractères.
- Les mots inconnus sont définis par la règle unique de `docs/architecture.md`. Les mots déjà enregistrés sont exclus.
- On garde au plus 30 mots par clic, les plus fréquents de la langue d'abord, car ce sont les plus utiles.
- Pour chaque mot, l'API garde la première phrase où il apparaît. Seuls ces mots et ces phrases partent vers Claude, en un seul appel.
- Claude signale les noms propres : ils ne sont pas ajoutés. Il peut donc y avoir moins de 30 mots.
- **Claude répond avant l'ouverture de la transaction.** La page, les mots et les liens sont ensuite écrits dans une seule transaction.
- Un mot enregistré entre-temps garde son statut et son avancement.
- Réapprendre une page ne la duplique pas.

## Données touchées

`pages`, `mots` et `mots_utilisateur` (voir `docs/donnees.md`). L'opération est transactionnelle : une page « apprise » avec la moitié de ses mots serait fausse, sans que l'utilisateur le sache.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `POST /pages` | `langue`, `url`, `titre`, `texte` | 200, `page_id`, `ajoutes` (mot, traduction), `restants` | 401, 409 niveau non choisi, 422, 502, 503 |

`page_id` est nul si aucun mot n'est ajouté. Démonstration : un script de `db/demo/` rejoue l'échec au 12ᵉ mot en SQL.

## Critères d'acceptation

- [ ] CA1 : Étant donné un article avec 5 mots inconnus, quand j'apprends la page, alors la page et les 5 mots sont en base, rattachés à elle, avec leur traduction et leur phrase.
- [ ] CA2 : Étant donné un article avec 40 mots inconnus, alors les 30 plus fréquents sont ajoutés et `restants` vaut 10. Un second clic ajoute les 10 autres.
- [ ] CA3 : Étant donné un mot sous deux formes dans l'article, alors il est ajouté une seule fois.
- [ ] CA4 : Étant donné un mot connu par mon niveau, marqué connu ou déjà à apprendre, alors il n'est ni ajouté ni modifié.
- [ ] CA5 : **Étant donné une erreur de base provoquée au 12ᵉ mot, alors ni la page, ni les 11 premiers mots, ni leurs liens ne sont conservés.**
- [ ] CA6 : Étant donné une réponse de Claude où il manque un mot demandé, alors je reçois 502 et rien n'est écrit.
- [ ] CA7 : Étant donné un appel à Claude en cours, alors aucune transaction n'est ouverte.
- [ ] CA8 : Étant donné une écriture SQL directe qui rattache mon mot à la page d'un autre, alors PostgreSQL la refuse et nomme la contrainte.
- [ ] CA9 : Étant donné aucun mot inconnu, alors je reçois une liste vide, Claude n'est pas appelé et aucune page n'est écrite.

## Cas d'erreur

- Niveau non choisi : 409, et le popup mène aux options.
- Page sans texte, ou dans une autre langue : le popup l'explique et n'envoie rien.
- Claude injoignable : 503, rien n'est écrit et le popup propose de réessayer.

## Hors périmètre

- Choisir les mots un par un avant l'ajout. À proposer plus tard si 30 mots d'un coup se révèlent trop nombreux.
- Vidéos, PDF et pages réservées de Chrome.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `db/init.sql` | Table `pages`, colonne `page_id` et sa clé étrangère composite |
| `db/demo/echec_12e_mot.sql` | Rejoue l'échec au 12ᵉ mot en SQL |
| `db/demo/contraintes.sql` | Six violations refusées, avec le nom de la contrainte |
| `api/requirements.txt` | Ajoute `wordfreq` : rang de chaque mot par fréquence |
| `api/app/linguistique.py` | Règle du mot connu, rang et ordre de fréquence, première phrase de chaque mot |
| `api/app/ia.py` | Traduit une liste en un appel, écarte les noms propres |
| `api/app/depots/pages.py`, `api/app/depots/mots.py` | SQL de la page et de ses mots |
| `api/app/routes/pages.py` | `POST /pages` : choix des mots, Claude, puis transaction |
| `api/app/main.py` | Déclare la route, messages des nouveaux champs |
| `extension/manifest.json` | Déclare le script `article.js` |
| `extension/page/article.js` | Texte du premier `article` ou `main` visible, à la demande du popup |
| `extension/page/texte.js` | Liste commune des éléments non lus |
| `extension/page/surlignage.js` | Lit des passages entiers, comme `article.js`, pour surligner un mot coupé par une balise |
| `extension/fond/service-worker.js` | Action `apprendrePage` |
| `extension/popup/popup.html`, `popup.css`, `popup.js` | Bouton, attente, mots ajoutés (effacés au changement de compte), erreurs |
| `README.md`, `docs/architecture.md`, `docs/donnees.md`, `docs/CURRENTS.md` | Documentation de la fonctionnalité et de la démonstration |

**Tests :** `api/tests/test_f05_apprendre_cette_page.py` (API et base), `api/tests/test_f05_popup.py` (navigateur), `api/tests/test_f05_regressions.py` (article en cours d'écriture), `api/tests/test_f05_controle.py` (défauts du contrôle du 2026-12-17), `api/tests/test_sans_cle_claude.py` (sans clé Claude)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : fiche validée par le propriétaire.
- 2026-12-16 : tests validés par le propriétaire, avant le code.
- 2026-12-16 : limite connue, acceptée par le propriétaire. Les noms propres écartés ne sont pas mémorisés : un nouveau clic les renvoie à Claude, et ils prennent des places parmi les 30.
- 2026-12-16 : Claude a 28 secondes pour répondre, sans second essai, car Chrome peut couper une demande du service worker après 30 secondes. « Réessayer » relance.
- 2026-12-16 : les mots d'une seule lettre sont ignorés. Si tous les mots sont des noms propres, aucune page n'est écrite.
- 2026-12-16 : clé Claude facultative, à la demande du propriétaire. Sans clé, « Apprendre cette page » affiche que la clé manque et n'écrit rien.
- 2026-12-17 : contrôle indépendant KO, quatre défauts corrigés avec leurs tests de régression. Les mots ajoutés disparaissent du popup au changement de compte, même si la réponse arrive en retard. Un `article` caché n'est pas lu. Au-delà des 30 000 mots classés, la fréquence `wordfreq` départage les mots. Un mot coupé par une balise en ligne est surligné entier.
