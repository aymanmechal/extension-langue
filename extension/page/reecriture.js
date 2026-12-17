// « À mon niveau » (F07) : remplace le texte de l'article par sa réécriture, puis le rend à l'identique.

// Jetons de extension/commun.css, comme la bulle. Partagés avec le menu de sélection (F12).
const JETONS = `--surface: light-dark(#FFF6EF, #261D18); --line: light-dark(#F0CDB9, #3A2C25);
  --ink: light-dark(#2B1B14, #F4E9DE); --muted: light-dark(#6E5246, #B5A193); --accent: light-dark(#FF6B45, #FF7650);
  --on-accent: #2A1004; --shadow: light-dark(120 50 20, 0 0 0);`;

const STYLE_BANDEAU = new CSSStyleSheet();
STYLE_BANDEAU.replaceSync(`
  /* !important : sinon une règle du site comme « div { … } » l'emporte sur :host. */
  :host { all: initial !important; position: fixed !important; left: 50% !important; bottom: 16px !important;
    transform: translateX(-50%) !important; z-index: 2147483646 !important; color-scheme: light dark !important; }
  div { ${JETONS}
    display: flex; align-items: center; gap: 16px; box-sizing: border-box; width: max-content; max-width: calc(100vw - 32px);
    padding: 10px 10px 10px 16px; border-radius: 12px; background: color-mix(in srgb, var(--surface) 94%, transparent);
    -webkit-backdrop-filter: blur(18px) saturate(1.4); backdrop-filter: blur(18px) saturate(1.4); color: var(--ink);
    box-shadow: 0 2px 6px rgb(var(--shadow) / .08), 0 16px 40px -18px rgb(var(--shadow) / .32), 0 0 0 1px var(--line);
    font: 400 14px/1.35 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; text-align: left; }
  p { margin: 0; }
  strong { font-weight: 700; font-variant-numeric: tabular-nums; }
  .discret { color: var(--muted); font-size: 12px; }
  button { flex: none; padding: 8px 12px; border: 0; border-radius: 9px; background: var(--accent); color: var(--on-accent);
    font: 600 13px/1.2 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; cursor: pointer; }
  button:hover { background: color-mix(in srgb, var(--accent) 88%, var(--ink)); }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
`);

// Valeur d'origine de chaque nœud de texte remplacé, et hôte du bandeau. null si rien n'est réécrit.
let reecriture = null;

function revenirAuTexteOriginal() {
  if (!reecriture) return;
  for (const [noeud, texte] of reecriture.originaux) noeud.data = texte;
  reecriture.hote.remove();
  reecriture = null;
  surligner();
}

function bandeau(avant, apres) {
  const hote = document.createElement("div");
  const racine = hote.attachShadow({ mode: "open" });
  racine.adoptedStyleSheets = [STYLE_BANDEAU];
  const contenu = document.createElement("div");
  contenu.setAttribute("role", "region");
  contenu.setAttribute("aria-label", "À mon niveau");
  const texte = document.createElement("section");
  const parts = document.createElement("p");
  const chiffres = document.createElement("strong");
  chiffres.textContent = `${avant}\u202f% → ${apres}\u202f%`;
  parts.append("Mots connus : ", chiffres);
  const avertissement = document.createElement("p");
  avertissement.className = "discret";
  avertissement.textContent = "Réécrit par une IA, des erreurs sont possibles.";
  texte.append(parts, avertissement);
  const revenir = document.createElement("button");
  revenir.type = "button";
  revenir.textContent = "Revenir au texte original";
  revenir.addEventListener("click", (evenement) => {
    if (evenement.isTrusted) revenirAuTexteOriginal();
  });
  contenu.append(texte, revenir);
  racine.append(contenu);
  return hote;
}

// Tout change dans la même tâche : la page n'est jamais dessinée à moitié réécrite.
function afficherReecriture(blocs, { paragraphes, connus_avant, connus_apres }) {
  revenirAuTexteOriginal();
  if (!blocs.length) return;
  const originaux = new Map();
  blocs.forEach(({ noeuds }, i) => {
    // Paragraphes en trop : dans le dernier bloc. Blocs en trop : vidés.
    const texte = i < blocs.length - 1 ? (paragraphes[i] ?? "") : paragraphes.slice(i).join(" ");
    const remplis = noeuds.filter((noeud) => noeud.data.trim());
    remplis.forEach((noeud, j) => {
      originaux.set(noeud, noeud.data);
      noeud.data = j === 0 ? texte : ""; // Texte de Claude : un nœud de texte, jamais du HTML.
    });
  });
  const hote = bandeau(connus_avant, connus_apres);
  document.documentElement.append(hote);
  reecriture = { originaux, hote };
  surligner(); // Sans attendre le MutationObserver.
}
