# F08 : Test de vocabulaire intégré

**Statut :** brouillon
**Priorité :** P3
**Dépend de :** F01

## Objectif

L'utilisateur qui ignore son niveau l'obtient sans quitter l'extension. Les liens de F01 répondent déjà au besoin en attendant.

## Parcours utilisateur

1. Depuis les options, il lance le test d'une langue.
2. Il coche les mots qu'il connaît dans une courte liste.
3. L'extension propose un niveau, qu'il accepte ou change.

## Règles métier

- Les mots viennent de chaque tranche de fréquence, de A1 à C1.
- Quelques mots inventés repèrent les réponses trop optimistes.
- Le résultat est une estimation, présentée comme telle.

## Données touchées

`niveaux`, seulement si l'utilisateur accepte la proposition.

## Interface

À décider.

## Critères d'acceptation

- [ ] CA1 : Étant donné uniquement les mots des tranches A1 à B1 cochés, alors le niveau proposé est B1.
- [ ] CA2 : Étant donné un niveau proposé et refusé, alors le niveau enregistré ne change pas.

## Cas d'erreur

- Test abandonné : rien n'est enregistré.

## Hors périmètre

- Grammaire et compréhension orale.

## Carte du code

<!-- Rempli pendant l'implémentation. Une ligne par fichier : chemin, rôle. -->

| Fichier | Rôle |
|---|---|
| | |

**Tests :** à écrire après validation de la fiche

## Journal

- 2026-12-16 : fiche créée.
