# F12 : Agir sur une sélection

**Statut :** validée (décision du propriétaire, 2026-12-17)
**Priorité :** P2
**Dépend de :** F02, F07

## Objectif

Beaucoup d'articles dépassent 5 000 caractères, et « À mon niveau » les refuse. L'utilisateur sélectionne le passage qui l'intéresse et applique les actions de Mot à mot à ce seul passage.

## Parcours utilisateur

1. Il sélectionne plusieurs mots dans une page.
2. Un petit menu flottant apparaît sous la sélection : « À mon niveau » et « Traduire ».
3. « À mon niveau » réécrit seulement les paragraphes touchés par la sélection, dans la page, avec le mécanisme de F07 : bandeau, retour au texte original, mots cliquables et surlignés.
4. « Traduire » affiche la traduction française du passage dans une bulle sous la sélection.
5. Le double-clic sur un seul mot ouvre toujours la bulle de F02, sans menu.

## Règles métier

- Le menu n'apparaît que pour une sélection d'au moins deux mots, faite par l'utilisateur (événement `isTrusted`), hors des zones de saisie.
- « À mon niveau » réutilise `POST /reecritures` (5 000 caractères au plus). Au-delà, le menu dit « Sélection trop longue : 5 000 caractères au plus », sans appeler l'API.
- « Traduire » : 500 caractères au plus. Au-delà, le menu dit « Sélection trop longue : 500 caractères au plus », sans appeler l'API.
- Le texte de la page et celui de Claude s'affichent avec `textContent`.
- Rien n'est conservé.

## Données touchées

Aucune. Lecture seule pour « À mon niveau » (niveau et statuts) ; « Traduire » ne lit rien.

## Interface

- Extension : menu dans un Shadow DOM, fixé sous la sélection, jetons de `extension/commun.css`. Il se ferme avec Échap, un clic ailleurs ou une sélection vide.
- Les paragraphes touchés sont les blocs (au sens de F07) dont un nœud de texte croise la sélection, lus à partir du bloc qui contient toute la sélection.
- `POST /traductions/passage` reçoit `langue` et `texte` (1 à 500 caractères), et renvoie `{"traduction": "..."}`. Session obligatoire (401). Plus de 500 caractères ou texte vide : 422. Réponse de Claude inutilisable : 502. Sans clé Claude : 503.
- Claude reçoit seulement le passage : `traduire_passage` est une nouvelle fonction de `api/app/ia.py`.

## Critères d'acceptation

- [ ] CA1 : Étant donné une sélection de plusieurs mots, alors le menu apparaît avec « À mon niveau » et « Traduire ».
- [ ] CA2 : Étant donné un double-clic sur un seul mot, alors la bulle de F02 s'ouvre et le menu n'apparaît pas.
- [ ] CA3 : Étant donné une sélection dans le 2e paragraphe d'un article de trois, quand je clique sur « À mon niveau », alors seul ce paragraphe part vers Claude et est remplacé ; le bandeau permet de revenir à la page d'origine, identique.
- [ ] CA4 : Étant donné une sélection de plus de 5 000 caractères, quand je clique sur « À mon niveau », alors le menu affiche « Sélection trop longue : 5 000 caractères au plus » et Claude n'est pas appelé.
- [ ] CA5 : Étant donné une sélection, quand je clique sur « Traduire », alors la traduction s'affiche sous la sélection, en texte (une balise reste du texte).
- [ ] CA6 : `POST /traductions/passage` : 401 sans session, 422 au-delà de 500 caractères sans appeler Claude, 502 si la réponse de Claude est coupée, et la réponse ne dépend que du texte envoyé (aucune donnée d'un autre utilisateur).

## Cas d'erreur

- Niveau non choisi : le menu affiche le message de l'API (409).
- API éteinte ou non connecté : le menu affiche le message du service worker.

## Hors périmètre

- Garder la sélection après la réécriture.
- Traduire plus de 500 caractères, ou conserver les traductions de passages.

## Carte du code

| Fichier | Rôle |
|---|---|

## Journal

- 2026-12-17, 13 h : fiche créée et validée sur décision du propriétaire.
- 2026-12-17 : test CA4 corrigé avant tout code, dans un commit séparé. Il sélectionnait par triple-clic, or le 2e clic déclenche le double-clic de F02, qui appelle Claude pour un mot : `claude.requetes == []` ne pouvait pas passer, quel que soit le code de F12. La sélection se fait maintenant à la souris, du premier au dernier mot. Le critère et le résultat attendu ne changent pas.
