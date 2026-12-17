# F07 : Lire un article à mon niveau

**Statut :** validée (par délégation du propriétaire, 2026-12-17)
**Priorité :** P2
**Dépend de :** F01, F03

## Objectif

L'utilisateur peut lire un article trop dur : il est réécrit dans la même langue avec des mots qu'il connaît, sans en changer le sens.

## Parcours utilisateur

1. Sur un article trop difficile, il ouvre le popup et clique sur « À mon niveau ».
2. Une vue de lecture s'ouvre par-dessus la page et affiche la version réécrite, avec le pourcentage de mots connus avant et après.
3. Il revient à l'article d'origine avec « Revenir à l'article » ou Échap.

## Règles métier

- La réécriture reste dans la langue de l'article et garde les faits, les noms et les chiffres.
- Claude reçoit le texte, le niveau et la liste des mots inconnus à remplacer. Les mots à apprendre sont gardés : les revoir aide à les retenir.
- Le pourcentage est calculé par l'API avec la règle unique du mot connu, jamais par Claude. Il porte sur toutes les occurrences de mots du texte, arrondi à l'unité.
- La vue indique que le texte est réécrit par une IA et peut contenir des erreurs.
- Le texte complet ne part vers Claude que sur ce clic. Le titre et l'adresse ne partent pas.
- Le texte vient du même élément que pour F05. Il fait au plus **5 000 caractères** : Claude doit répondre en moins de 28 secondes, car Chrome coupe une demande du service worker après 30 secondes.
- La vue vit dans un Shadow DOM ajouté à `html`, comme la bulle. La fermer le retire, et la page reste telle qu'elle était.

## Données touchées

Lecture seule. La réécriture n'est pas conservée.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `POST /reecritures` | `langue`, `texte` | 200, `paragraphes`, `connus_avant`, `connus_apres` (entiers de 0 à 100) | 401, 409 niveau non choisi, 413 trop long, 422, 502, 503 |

## Critères d'acceptation

- [ ] CA1 : Étant donné un article, alors Claude reçoit le niveau et les mots inconnus, sans les mots à apprendre.
- [ ] CA2 : Étant donné une réponse de Claude fixe, alors les deux pourcentages correspondent au calcul de l'API.
- [ ] CA3 : Étant donné une réécriture affichée, quand je la ferme, alors la page d'origine est intacte.
- [ ] CA4 : Étant donné une réponse de Claude coupée ou refusée, alors je reçois 502 et aucun texte partiel n'est affiché.
- [ ] CA5 : Étant donné un article de plus de 5 000 caractères, alors je reçois 413 avec la limite, Claude n'est pas appelé et le popup l'explique.
- [ ] CA6 : Étant donné un appel à Claude en cours, alors aucune transaction n'est ouverte.

## Cas d'erreur

- Article trop long : 413, l'utilisateur est prévenu avec la limite, et le texte n'est jamais coupé en silence.
- Niveau non choisi : 409, et le popup mène aux options.
- Clé Claude absente ou Claude injoignable : 503, le popup l'explique.

## Hors périmètre

- Garder les images et la mise en page.
- Conserver ou partager les articles réécrits.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/linguistique.py` | `pourcentage_connu` : part des mots connus d'un texte, selon la règle unique |
| `api/app/ia.py` | `reecrire` : consigne, schéma `paragraphes`, 28 secondes sans second essai |
| `api/app/routes/reecritures.py` | `POST /reecritures` : limite de 5 000 caractères, mots à remplacer, pourcentages |
| `api/app/main.py` | Déclare la route |
| `extension/fond/service-worker.js` | Action `reecrire`, lecture de l'onglet partagée avec F05 |
| `extension/page/lecture.js` | Vue de lecture dans un Shadow DOM, fermée par un bouton ou Échap |
| `extension/manifest.json` | Déclare `lecture.js` |
| `extension/popup/popup.html`, `popup.css`, `popup.js` | Bouton « À mon niveau », attente et erreurs |
| `docs/architecture.md` | Flux de réécriture |

**Tests :** `api/tests/test_f07_a_mon_niveau.py` (API), `api/tests/test_f07_lecture.py` (navigateur)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-17 : le propriétaire, absent, a demandé de finir le projet : fiche complétée et validée par délégation, à relire. Limite fixée à 5 000 caractères pour tenir dans 28 secondes : à vérifier avec le vrai Claude. Le titre n'est plus envoyé à l'API, qui n'en a pas besoin. Ajouts : CA5 (trop long) et CA6 (pas de transaction pendant l'appel).
- 2026-12-17 : tests écrits avant le code, puis code.
