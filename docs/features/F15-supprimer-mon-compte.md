# F15 : Supprimer mon compte

**Statut :** brouillon (écrite par l'agent le 2026-12-18, à valider par le propriétaire)
**Priorité :** P2
**Périmètre :** Compte et niveau
**Dépend de :** F01

## Objectif

L'utilisateur peut supprimer son compte et toutes ses données depuis les options. C'est le droit de suppression du RGPD, et une condition de la politique de confidentialité du Chrome Web Store ([publication.md](../publication.md), section 4).

## Parcours utilisateur

1. En bas des options, section « Supprimer mon compte », il clique « Supprimer mon compte ».
2. Un champ « Mot de passe » et un bouton « Supprimer définitivement » apparaissent, avec la phrase : « Tes mots, niveaux, pages, révisions, parties et ta clé Claude seront effacés. C'est définitif. »
3. Avec le bon mot de passe, le compte est supprimé. Les options et le popup reviennent à l'écran de connexion.
4. Avec un mauvais mot de passe, rien n'est supprimé et le message le dit.

## Règles métier

- Le mot de passe est redemandé, pour qu'un ordinateur resté ouvert ne suffise pas.
- Une seule requête : `DELETE FROM utilisateurs WHERE id = <utilisateur de la session>`. Les clés étrangères `ON DELETE CASCADE` effacent le reste ([donnees.md](../donnees.md)) : sessions, niveaux, pages, mots de l'utilisateur, révisions, parties, compte Claude, consommations. Une seule instruction SQL, donc tout ou rien.
- Les tables partagées ne changent pas : `mots` et `traductions_cache` ne contiennent rien de personnel.
- L'identifiant vient de la session, jamais du client.
- Après la suppression, l'email peut servir à un nouveau compte.

## Données touchées

`utilisateurs` et, par cascade, toutes les tables personnelles. Aucune table ni contrainte nouvelle.

## Interface

| Route | Entrée | Réponse | Erreurs |
|---|---|---|---|
| `DELETE /compte` | `mot_de_passe` | 204 | 401 sans session, 403 « Mot de passe incorrect. », 422 |

403 et non 401 pour un mauvais mot de passe : le service worker efface le jeton sur un 401, ce qui déconnecterait l'utilisateur pour une faute de frappe.

## Critères d'acceptation

- [ ] CA1 : Étant donné un compte avec niveaux, mots, page, révisions, partie de quiz, clé Claude et consommation, quand je le supprime avec le bon mot de passe, alors je reçois 204 et plus aucune ligne de ces tables ne porte son identifiant.
- [ ] CA2 : Étant donné deux comptes qui partagent un mot, quand l'un se supprime, alors l'autre garde tout, et la ligne de `mots` existe toujours.
- [ ] CA3 : Étant donné un mauvais mot de passe, alors je reçois 403 et rien n'est supprimé.
- [ ] CA4 : Étant donné un compte supprimé, quand j'utilise son ancien jeton, alors je reçois 401 ; et je peux créer un compte avec le même email.
- [ ] CA5 : Sans session, `DELETE /compte` donne 401.
- [ ] CA6 : Dans Chromium, depuis les options, la suppression avec le bon mot de passe ramène les options et le popup à l'écran de connexion ; avec un mauvais, le message « Mot de passe incorrect. » s'affiche et la session reste ouverte.

## Cas d'erreur

- Mot de passe vide : 422.
- Session expirée entre-temps : 401, l'écran de connexion revient.

## Hors périmètre

- Export des données avant suppression.
- Délai de grâce ou annulation.
- Supprimer le compte sans mot de passe (mot de passe oublié : hors périmètre de F01).

## Carte du code

| Fichier | Rôle |
|---|---|
| | |

**Tests :** à écrire après validation, `api/tests/test_f15_supprimer_compte.py`.

## Journal

- 2026-12-18 : fiche écrite par l'agent (lot 5 du plan).
