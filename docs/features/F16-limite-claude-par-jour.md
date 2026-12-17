# F16 : Limite d'appels à Claude par jour

**Statut :** brouillon (écrite par l'agent le 2026-12-18, à valider par le propriétaire)
**Priorité :** P2
**Périmètre :** Lecture et traduction
**Dépend de :** F10

## Objectif

Une fois l'API en ligne, n'importe qui peut créer un compte et utiliser la clé Claude du propriétaire. Une limite d'appels par utilisateur et par jour plafonne ce qu'un seul compte peut coûter, même en cas d'abus.

## Parcours utilisateur

1. Un utilisateur traduit des mots, apprend des pages, réécrit des articles. Tant qu'il reste sous la limite, rien ne change.
2. À la limite, la bulle, « Apprendre cette page », « À mon niveau » et « Traduire » affichent : « Limite du jour atteinte. Reviens demain, ou enregistre ta propre clé Claude dans les options. »
3. Le lendemain, il peut de nouveau appeler Claude.

## Règles métier

- La limite ne s'applique qu'aux appels faits avec **la clé du serveur**. Avec sa propre clé (F10), l'utilisateur paie lui-même : seul son budget compte.
- Valeur : variable d'environnement `CLAUDE_APPELS_PAR_JOUR`, 200 par défaut. Vide ou 0 : pas de limite (développement local).
- Compte : les lignes de `consommations_claude` de l'utilisateur de la session depuis minuit (jour civil, heure du serveur PostgreSQL), comme le mois de F10. Aucune table nouvelle : chaque appel réussi y est déjà noté.
- Une traduction servie par le cache n'appelle pas Claude : elle ne compte pas et reste servie à la limite.
- Le contrôle se fait **avant** l'appel, au même endroit que le budget de F10 (`cle_pour_appeler`), dans la même courte transaction de lecture. Jamais pendant une transaction ouverte autour de l'appel.
- Deux demandes simultanées peuvent dépasser la limite d'un ou deux appels : accepté, la limite sert à plafonner un coût, pas à compter au plus juste.
- Ordre des refus : budget atteint (402) d'abord, puis limite du jour (429).

## Données touchées

Lecture seule de `consommations_claude` (index `consommations_claude_utilisateur_date_idx` déjà présent). Aucune écriture nouvelle.

## Interface

- Routes qui appellent Claude (`POST /traductions`, `POST /traductions/passage`, `POST /pages`, `POST /reecritures`) : 429 avec `{"detail": "Limite du jour atteinte. Reviens demain, ou enregistre ta propre clé Claude dans les options."}`.
- `.env.example` et `render.yaml` : `CLAUDE_APPELS_PAR_JOUR`.

## Critères d'acceptation

- [ ] CA1 : Étant donné une limite de 3 et 3 appels faits aujourd'hui avec la clé du serveur, quand je traduis un mot nouveau, alors je reçois 429 avec le message, et le faux Claude ne reçoit rien.
- [ ] CA2 : Étant donné la même situation, quand je demande une traduction déjà en cache, alors elle est servie (200).
- [ ] CA3 : Étant donné 3 appels faits hier, alors l'appel d'aujourd'hui passe.
- [ ] CA4 : Étant donné une clé personnelle enregistrée, alors la limite ne s'applique pas.
- [ ] CA5 : Étant donné un autre compte à la limite, alors mes appels passent.
- [ ] CA6 : Étant donné `CLAUDE_APPELS_PAR_JOUR` vide, alors aucune limite.
- [ ] CA7 : « Apprendre cette page », « À mon niveau » et « Traduire » une sélection refusent aussi à la limite, et rien n'est écrit en base.
- [ ] CA8 : Dans Chromium, à la limite, la bulle affiche le message.

## Cas d'erreur

- Budget atteint et limite atteinte en même temps : 402 (le budget est choisi par l'utilisateur, son message est plus utile).

## Hors périmètre

- Limite par adresse IP, ou sur la création de comptes.
- Compteur visible de « appels restants ».

## Questions pour le propriétaire

- Valeur de la limite : 200 appels par jour ? D'après [cle-api.md](../cle-api.md), avec Haiku 5.5 : 200 mots par jour coûtent environ 0,6 $ par mois ; 200 réécritures d'article par jour, le pire cas, environ 12 $ par mois et par compte.

## Carte du code

| Fichier | Rôle |
|---|---|
| | |

**Tests :** à écrire après validation, `api/tests/test_f16_limite.py`.

## Journal

- 2026-12-18 : fiche écrite par l'agent (lot 5 du plan).
