# Projet : [Nom du projet]

<!-- Référence produit. Le détail d'une fonctionnalité va dans sa fiche docs/features/Fxx-*.md. -->

## Le problème

Un francophone qui lit des articles en anglais ou en espagnol traduit des mots, puis les oublie. Les traducteurs donnent souvent un sens hors contexte et ne gardent rien. Les applications de vocabulaire font réviser des listes sans lien avec ce qu'il lit.

## La solution en une phrase

Une extension Chrome qui traduit un mot dans sa phrase, l'enregistre, le surligne sur toutes les pages et le fait réviser au bon moment.

## Utilisateurs

- **Lecteur francophone, niveau A1 à C1**, sur Chrome, sur ordinateur. Il veut progresser sans changer ses habitudes de lecture.

## Périmètre

Le détail et l'état de chaque fonctionnalité sont dans `features.json` et `features/`.

- **P1 (indispensable)** : F01 compte et niveau, F02 traduire un mot, F03 enregistrer, F04 surligner, F05 apprendre cette page.
- **P2 (si le temps le permet)** : F06 réviser, puis F07 à mon niveau.
- **P3 (bonus)** : F08 test de vocabulaire intégré.
- **Si le temps manque** : couper F08, puis F07, puis F06. F05 ne se coupe pas : elle porte la transaction exigée à l'oral.
- **Hors périmètre** : Firefox, mobile, PDF, hébergement en ligne, autres langues. Le délai ne le permet pas.

## Contraintes

La source est `consigne.md`, à la racine.

- Extension Chrome ou Firefox, qui lit et écrit dans PostgreSQL en passant par une API.
- Lancement avec Docker Compose.
- Contraintes et clés étrangères, avec une violation refusée **directement en SQL**.
- Plusieurs écritures dans une même transaction, avec une erreur provoquée après la première et rien de conservé.
- Tests écrits à partir des fiches, avant le code. L'agent ne modifie jamais un résultat attendu.
- Oral le jeudi 17 décembre 2026, entre 15 h et 17 h.
- L'usage de Claude est payant et demande une connexion Internet.

## Critères de réussite

- Les cinq fonctionnalités P1 marchent dans un vrai Chrome, sur un vrai article.
- Les mots sont toujours là après `docker compose down` puis `docker compose up`.
- PostgreSQL refuse chaque violation montrée et nomme la contrainte.
- L'échec au 12ᵉ mot ne laisse ni page ni mot en base.
- Un utilisateur ne peut ni lire ni modifier les mots d'un autre.
- Chaque choix de `architecture.md` peut être justifié à l'oral.

## Démo

1. Créer un compte et choisir le niveau B1 en anglais.
2. Ouvrir un article en anglais, double-cliquer sur un mot et lire sa traduction dans la phrase.
3. Cliquer sur « Apprendre » : le mot est surligné, aussi sous ses autres formes et sur un autre site.
4. Cliquer sur « Apprendre cette page » : jusqu'à 30 mots s'ajoutent d'un coup.
5. Montrer les lignes en base, redémarrer les conteneurs, montrer qu'elles sont toujours là.
6. Lancer le script SQL : doublon, niveau invalide et page d'un autre utilisateur sont refusés.
7. Provoquer l'échec au 12ᵉ mot et montrer que rien n'a été conservé.
8. Si elles sont prêtes : réviser un mot (F06), puis réécrire un article (F07).

Prévoir un article déjà testé et des captures d'écran, au cas où le réseau ou Claude ne répondrait pas.
