// « Agir sur une sélection » (F12) : un menu sous une sélection de plusieurs mots, pour la réécrire
// à son niveau ou la traduire.

const LONGUEUR_REECRITURE = 5000; // Limite de POST /reecritures.
const LONGUEUR_PASSAGE = 500; // Limite de POST /traductions/passage.

const STYLE_MENU = new CSSStyleSheet();
STYLE_MENU.replaceSync(`
  /* !important : sinon une règle du site comme « div { … } » l'emporte sur :host. */
  :host { all: initial !important; position: absolute !important; left: var(--gauche) !important;
    top: var(--haut) !important; z-index: 2147483647 !important; color-scheme: light dark !important; }
  div { ${JETONS}
    box-sizing: border-box; width: max-content; max-width: 320px; padding: 6px; border-radius: 12px;
    background: color-mix(in srgb, var(--surface) 94%, transparent); color: var(--ink);
    -webkit-backdrop-filter: blur(18px) saturate(1.4); backdrop-filter: blur(18px) saturate(1.4);
    box-shadow: 0 2px 6px rgb(var(--shadow) / .08), 0 16px 40px -18px rgb(var(--shadow) / .32), 0 0 0 1px var(--line);
    font: 400 14px/1.4 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; text-align: left; }
  p { margin: 4px 6px; overflow-wrap: anywhere; }
  p:empty { display: none; }
  button { margin: 0 4px 0 0; padding: 7px 12px; border: 0; border-radius: 9px; cursor: pointer;
    background: color-mix(in srgb, var(--ink) 8%, transparent); color: var(--ink);
    font: 600 13px/1.2 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; }
  button:first-of-type { background: var(--accent); color: var(--on-accent); }
  button:hover { filter: brightness(1.06); }
  button:disabled { opacity: .45; cursor: default; }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
`);

// Le menu affiché, ou null.
let menu = null;

function fermerMenu() {
  menu?.hote.remove();
  menu = null;
}

function direDansLeMenu(cible, texte) {
  if (menu !== cible) return;
  cible.message.textContent = texte; // Texte de l'API ou de Claude : jamais innerHTML.
  for (const b of cible.boutons) b.disabled = false;
}

function ouvrirMenu(plage) {
  fermerMenu();
  const hote = document.createElement("div");
  const racine = hote.attachShadow({ mode: "open" });
  racine.adoptedStyleSheets = [STYLE_MENU];
  const contenu = document.createElement("div");
  contenu.setAttribute("role", "toolbar");
  contenu.setAttribute("aria-label", "Mot à mot");
  const message = document.createElement("p");
  message.setAttribute("aria-live", "polite");
  const cible = { hote, message, boutons: [] };
  cible.boutons = [
    bouton("À mon niveau", () => reecrireSelection(cible, plage)),
    bouton("Traduire", () => traduireSelection(cible, plage.toString())),
  ];
  contenu.append(...cible.boutons, message);
  racine.append(contenu);
  // Sous la fin de la sélection, là où la souris a été relâchée.
  const rectangle = [...plage.getClientRects()].at(-1) ?? plage.getBoundingClientRect();
  const gauche = Math.max(8, Math.min(rectangle.left, document.documentElement.clientWidth - 328));
  hote.style.setProperty("--gauche", `${gauche + scrollX}px`);
  hote.style.setProperty("--haut", `${rectangle.bottom + 8 + scrollY}px`);
  document.documentElement.append(hote);
  menu = cible;
}

// Blocs (au sens de F07) dont un nœud de texte contient une partie de la sélection.
function blocsSelectionnes(plage) {
  const touche = (noeud) =>
    plage.intersectsNode(noeud) &&
    !(noeud === plage.endContainer && plage.endOffset === 0) &&
    !(noeud === plage.startContainer && plage.startOffset === noeud.length);
  return blocsDe(blocDeTexte(plage.commonAncestorContainer)).filter(({ noeuds }) => noeuds.some(touche));
}

async function reecrireSelection(cible, plage) {
  // Désactivés d'abord : revenir à l'original peut vider la sélection, ce qui fermerait le menu.
  for (const b of cible.boutons) b.disabled = true;
  revenirAuTexteOriginal(); // Une seule réécriture à la fois, toujours depuis l'original.
  const blocs = blocsSelectionnes(plage);
  const texte = blocs.map(({ texte }) => texte).join("\n");
  if (texte.length > LONGUEUR_REECRITURE) {
    return direDansLeMenu(cible, "Sélection trop longue : 5 000 caractères au plus.");
  }
  const langue = await langueDeLaPage();
  if (!langue) return direDansLeMenu(cible, "Cette page n'est ni en anglais ni en espagnol.");
  cible.message.textContent = "Réécriture en cours, jusqu'à 30 secondes…";
  const titre = document.title.slice(0, 500);
  const resultat = await envoyer({ action: "reecrireTexte", langue, titre, texte });
  if (!resultat.ok) return direDansLeMenu(cible, resultat.detail);
  if (menu === cible) fermerMenu();
  getSelection().removeAllRanges();
  afficherReecriture(blocs, resultat.donnees);
}

async function traduireSelection(cible, selectionne) {
  for (const b of cible.boutons) b.disabled = true;
  const texte = selectionne.replace(/\s+/g, " ").trim();
  if (texte.length > LONGUEUR_PASSAGE) {
    return direDansLeMenu(cible, "Sélection trop longue : 500 caractères au plus.");
  }
  const langue = await langueDeLaPage();
  if (!langue) return direDansLeMenu(cible, "Cette page n'est ni en anglais ni en espagnol.");
  cible.message.textContent = "Traduction en cours…";
  const resultat = await envoyer({ action: "traduirePassage", langue, texte });
  direDansLeMenu(cible, resultat.ok ? resultat.donnees.traduction : resultat.detail);
}

function examinerSelection() {
  const selection = getSelection();
  if (!selection.rangeCount || selection.isCollapsed) return;
  const plage = selection.getRangeAt(0);
  if (estDansUneZoneDeSaisie(plage.commonAncestorContainer)) return;
  // Un seul mot : c'est la bulle du double-clic (F02).
  if ([...formesDuTexte(selection.toString())].length < 2) return;
  ouvrirMenu(plage.cloneRange());
}

document.addEventListener("mouseup", (evenement) => {
  if (!evenement.isTrusted || evenement.target === menu?.hote) return;
  setTimeout(examinerSelection); // La sélection est à jour après l'événement.
});

// Sélection vidée sans clic (clavier, script) : le menu n'a plus d'objet, sauf pendant une action.
document.addEventListener("selectionchange", () => {
  if (menu && getSelection().isCollapsed && !menu.boutons[0].disabled) fermerMenu();
});

document.addEventListener("keydown", (evenement) => {
  if (evenement.key === "Escape") fermerMenu();
}, true);

document.addEventListener("pointerdown", (evenement) => {
  if (evenement.target !== menu?.hote) fermerMenu();
}, true);
