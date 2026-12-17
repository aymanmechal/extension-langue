# Pitch et questions de l'oral

Document pour préparer l'oral du jeudi 17 décembre 2026. Le produit s'appelle **Mot à mot**.

## En une phrase

Mot à mot t'aide à lire en anglais ou en espagnol sans quitter la VO : tu double-cliques sur le mot qui te bloque, tu lis son sens dans la phrase, et l'extension le garde, le surligne partout et te le fait réviser.

## Le problème, en 30 secondes

- Un francophone lit un article en anglais. Il bloque sur un mot.
- Il le traduit dans Google Traduction. Il comprend, puis il l'oublie. La fois suivante, il le traduit encore.
- Ou il traduit toute la page. Il lit alors en français et ne progresse pas.
- Les applis de vocabulaire (Duolingo, Anki) font réviser des listes sans lien avec ce qu'il lit.

## Ce que fait Mot à mot, et que les autres ne font pas

1. **Le sens dans la phrase.** « bank » dans « river bank » donne « rive », pas « banque ». Claude lit la phrase entière.
2. **La page reste en VO.** On n'aide que sur le mot qui bloque. C'est ce qui fait progresser.
3. **Le mot te suit.** Une fois gardé, il est surligné sur tous les sites, même sous une autre forme (« ran » pour « run », « houses » pour « house »).
4. **La révision au bon moment, avec ta phrase.** Chaque mot revient après 1, 3, 7, 14 puis 30 jours, dans la phrase où tu l'as lu. Un oubli le fait revenir le lendemain.
5. **Apprendre cette page.** Un clic garde les 30 mots les plus utiles de l'article que tu ne connais pas encore. Les mots de ton niveau ne sont pas proposés.
6. **À mon niveau.** Un article trop dur est réécrit avec des mots que tu connais, avec le pourcentage de mots connus avant et après.
7. **Ton niveau en deux minutes.** Un test de 36 mots, dont 6 inventés pour repérer ceux qui cochent tout.

## Questions de « client difficile », et réponses

**« Je fais la même chose avec Google Traduction. »**
Pas tout à fait. Google Traduction traduit, puis oublie. Il ne sait pas quels mots tu as déjà cherchés, ne te les remontre pas sur les autres sites, et ne te les fait pas réviser. Et si tu traduis toute la page, tu lis en français : tu n'apprends rien. Mot à mot, c'est la traduction plus la mémoire.

**« L'extension Google Traduction traduit aussi un mot sélectionné. »**
Oui, hors contexte ou avec une liste de sens. Ici, le sens dépend de la phrase, et le mot est gardé avec cette phrase. La traduction n'est que la première étape.

**« Duolingo ou Anki font déjà réviser. »**
Avec des listes faites par d'autres. Ici, on révise **ses** mots, ceux des articles qu'on lit vraiment, dans la phrase où on les a rencontrés. Pas besoin de créer des cartes à la main.

**« Et si l'IA se trompe ? »**
Si Claude ne répond pas, la bulle propose d'écrire sa propre traduction. La vue « À mon niveau » affiche que le texte est réécrit par une IA et peut contenir des erreurs, et l'article d'origine ne change jamais.

**« Ça coûte combien ? »**
Aucun abonnement. L'API de Claude se paie à l'usage. Avec Claude Haiku 5.5, un lecteur régulier coûte de l'ordre de 10 centimes par mois. Le calcul est dans [cle-api.md](../cle-api.md).

**« Pourquoi un compte ? »**
Pour retrouver ses mots sur tous les sites et après un redémarrage. Les mots sont dans PostgreSQL. Chaque requête filtre sur l'utilisateur de la session : personne ne voit les mots d'un autre.

**« Et mes données ? »**
On garde le mot, sa phrase, l'adresse et le titre de la page. Pas l'historique de navigation. La clé de l'IA reste sur le serveur, jamais dans l'extension.

**« Pourquoi seulement l'anglais et l'espagnol, et seulement Chrome ? »**
Pour finir un produit qui marche dans le temps du projet. La structure accepte d'autres langues (liste de mots par fréquence, règles de lemmes).

## Ordre de démo conseillé

Suivre `docs/projet.md` (section Démo). Commencer par le cas « bank » : c'est le plus parlant face à Google Traduction. Garder des captures d'écran au cas où le réseau ou Claude ne répondrait pas.
