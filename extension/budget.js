// Barre « Budget Claude ce mois » (F10), commune au popup et aux options.
// C'est une estimation à partir du compteur de l'API, pas le solde du compte Anthropic.

export function afficherBudget(texte, barre, compte) {
  const restant = compte?.pourcentage_restant;
  texte.hidden = barre.hidden = restant == null;
  if (restant == null) return;
  texte.textContent = `Budget Claude ce mois : ${restant} % restant`;
  barre.value = restant;
  barre.setAttribute("aria-label", texte.textContent);
}
