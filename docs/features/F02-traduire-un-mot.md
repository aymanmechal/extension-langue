# F02 : Traduire un mot dans sa phrase

**Statut :** validée
**Priorité :** P1
**Dépend de :** F01

## Objectif

L'utilisateur comprend un mot sans quitter sa page, avec le sens qu'il a dans cette phrase et non une liste de sens possibles.

## Parcours utilisateur

1. Il double-clique sur un mot.
2. Une bulle apparaît près du mot avec un état de chargement.
3. Elle affiche la traduction, la nature du mot et sa forme de base.
4. Il la ferme avec Échap ou en cliquant ailleurs.

## Règles métier

- La langue vient de l'attribut `lang` de la page. S'il est absent, Chrome la détecte. Seuls l'anglais et l'espagnol déclenchent la bulle.
- Seuls le mot (60 caractères au plus) et sa phrase (500 au plus, coupée autour du mot) partent vers l'API, puis vers Claude.
- La traduction est en français et correspond au sens du mot dans la phrase.
- La forme de base est calculée par l'API, pas par Claude.
- Rien n'est écrit en base.
- Un nouveau double-clic remplace la bulle. Une réponse arrivée en retard pour l'ancien mot est ignorée.
- Un double-clic dans un champ de saisie ou une zone modifiable ne fait rien.

## Données touchées

Aucune écriture.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `POST /traductions` | `langue`, `mot`, `phrase` | 200, `mot`, `lemme`, `traduction`, `nature` | 401, 422, 502, 503 |

## Critères d'acceptation

- [x] CA1 : Étant donné « She left the bank », quand je demande `bank`, alors Claude reçoit le mot **et** la phrase, et sa traduction est renvoyée.
- [x] CA2 : Étant donné `running` en anglais, quand je le traduis, alors `lemme` vaut `run`. Étant donné `casas` en espagnol, alors il vaut `casa`.
- [x] CA3 : Étant donné un mot absent de la phrase, un mot vide ou une langue non gérée, alors je reçois 422 et Claude n'est pas appelé.
- [x] CA4 : Étant donné aucune session, alors je reçois 401 et Claude n'est pas appelé.
- [x] CA5 : Étant donné une traduction demandée, alors aucune ligne n'est ajoutée en base.
- [x] CA6 : Étant donné une page anglaise, quand je double-clique sur un mot, alors la bulle affiche sa traduction, et Échap la ferme.
- [x] CA7 : Étant donné une traduction contenant du HTML, alors la bulle l'affiche comme du texte.
- [x] CA8 : Étant donné un champ de saisie, quand je double-clique dedans, alors aucune bulle n'apparaît.

## Cas d'erreur

- Claude injoignable, trop lent ou limité : 503, et la bulle propose de réessayer.
- Claude refuse ou répond de façon inutilisable : 502, et la bulle dit que la traduction a échoué.
- Utilisateur non connecté : la bulle invite à ouvrir le popup.

## Hors périmètre

- Expressions de plusieurs mots.
- Prononciation audio.
- Mémoire des traductions déjà demandées.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| `api/app/linguistique.py` | Découpage en mots, forme de base |
| `api/app/ia.py` | Appel à Claude, schéma de réponse, erreurs |
| `api/app/routes/traductions.py` | `POST /traductions` |
| `api/app/main.py` | Réponses 502 et 503, messages des nouveaux champs |
| `extension/manifest.json` | Déclare les content scripts sur les pages http et https |
| `extension/fond/service-worker.js` | Action `traduire` |
| `extension/page/texte.js` | Langue de la page, mot sélectionné, phrase |
| `extension/page/bulle.js` | Bulle : affichage, position, fermeture |

**Tests :** `api/tests/test_f02_traduire_un_mot.py` (API), `api/tests/test_f02_bulle.py` (navigateur), `api/tests/test_f02_regressions.py` (défauts trouvés à l'essai), `api/tests/test_f02_phrase.py` (défauts trouvés au contrôle), `api/conftest.py` (faux Claude, Chromium)

## Journal

- 2026-12-16 : fiche créée.
- 2026-12-16 : fiche validée par le propriétaire.
- 2026-12-16 : tests validés par le propriétaire, avant le code. Ils fixent le format attendu de Claude : un objet JSON avec `traduction` et `nature`.
- 2026-12-16 : trois défauts trouvés à l'essai et corrigés, avec un test chacun : 500 sans clé Claude, phrase coupée par un retour à la ligne du HTML, styles du site appliqués à la bulle.
- 2026-12-16 : si Claude Opus 5.5 refuse une phrase, l'API de Claude essaie un autre modèle (`fallbacks`). Les refus visent parfois des textes anodins.
- 2026-12-16 : limite connue, une abréviation comme « Mr. » peut couper la phrase trop tôt.
- 2026-12-16 : contrôle indépendant « KO », deux défauts corrigés, avec leurs tests : mots collés quand seule une balise les sépare, et contenu d'une zone de saisie voisine envoyé à Claude.
- 2026-12-16 : limites connues. Un mot suivi d'un appel de note (« bank¹ ») n'ouvre pas la bulle. Si Claude est trop lent, l'erreur arrive après environ 36 s.
- 2026-12-16 : second contrôle « KO », corrigé avec un test : le brouillon d'un éditeur partait vers Claude après un double-clic sur un élément figé placé dedans. Une image ou un bouton sépare aussi les mots.
- 2026-12-16 : autres limites connues. Pas de bulle sur un mot dans un lien, car Chromium ne sélectionne rien. Pas de bulle si une icône SVG touche deux mots sans espace, car Chromium les sélectionne ensemble. Une lettrine ou un élément flottant raccourcit la phrase.
- 2026-12-16 : troisième contrôle « KO », corrigé avec des tests : un double-clic sur un bouton envoyait le mot sélectionné dans un éditeur, avec le brouillon autour. La sélection doit maintenant être sous le clic et hors de toute zone de saisie.
- 2026-12-16 : limite connue, pas de bulle sur un mot placé dans un composant en shadow DOM.
- 2026-12-16 : quatrième contrôle « OK avec réserves ». Corrigé ensuite avec un test : une zone rendue modifiable par `-webkit-user-modify` était lue.
- 2026-12-16 : limites connues. Sans attribut `lang`, la détection de la langue, faite dans Chrome, lit aussi les éditeurs : un long brouillon en français peut empêcher la bulle. Un éditeur qui recopie la saisie dans du texte ordinaire ne peut pas être reconnu.
- 2026-12-16 : `test_f02_phrase.py` validé par le propriétaire, qui accepte l'absence d'historique Git. Fonctionnalité close.
- 2026-12-16 : clé Claude facultative, à la demande du propriétaire. Sans clé, `POST /traductions` répond 503 avec un message clair et `sans_cle` : forme de base, statut et traduction déjà enregistrés. Tests : `api/tests/test_sans_cle_claude.py`.
