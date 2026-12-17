// Bulle de traduction, affichée au double-clic sur un mot.

const STYLE_BULLE = new CSSStyleSheet();
STYLE_BULLE.replaceSync(`
  /* !important : sinon une règle du site comme « div { … } » l'emporte sur :host. */
  :host { all: initial !important; position: absolute !important; left: var(--gauche) !important;
    top: var(--haut) !important; z-index: 2147483647 !important; color-scheme: dark !important; }
  /* Thème sombre imposé (F11) : light-dark() prend toujours la seconde valeur.
     Direction artistique « Ay » : jetons de ma-da/DA.md, polices déclarées dans page/surlignage.css. */
  div { --surface: light-dark(#FFF6EF, #261D18); --line: light-dark(#F0CDB9, #3A2C25); --ink: light-dark(#2B1B14, #F4E9DE);
    --muted: light-dark(#6E5246, #B5A193); --accent: light-dark(#FF6B45, #FF7650); --accent-ink: light-dark(#A4381A, #FF9A7A);
    --on-accent: #2A1004; --accent-soft: light-dark(#FFD2BF, #4A2519); --shadow: light-dark(120 50 20, 0 0 0);
    box-sizing: border-box; width: max-content; min-width: 160px; max-width: 300px; padding: 14px 16px;
    border-radius: 12px; background: color-mix(in srgb, var(--surface) 92%, transparent);
    -webkit-backdrop-filter: blur(18px) saturate(1.4); backdrop-filter: blur(18px) saturate(1.4);
    color: var(--ink); box-shadow: 0 2px 6px rgb(var(--shadow) / .08), 0 22px 52px -18px rgb(var(--shadow) / .32), 0 0 0 1px light-dark(transparent, var(--line));
    font: 400 15px/1.45 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; text-align: left;
    animation: entree 380ms cubic-bezier(.34, 1.45, .64, 1) both; }
  @keyframes entree { from { opacity: 0; transform: translateY(16px); } }
  ::selection { background: var(--accent-soft); color: var(--ink); }
  p { margin: 0; overflow-wrap: anywhere; }
  .traduction { font: 700 20px/1.2 'Mot-a-mot Bricolage Grotesque', ui-sans-serif, system-ui, sans-serif; letter-spacing: -.02em; }
  .discret { margin-top: 2px; color: var(--muted); font-size: 13px; }
  input { display: block; box-sizing: border-box; width: 100%; margin-top: 10px; padding: 8px 10px; border: 1px solid var(--line);
    border-radius: 10px; background: var(--surface); color: inherit; font: inherit; caret-color: var(--accent); }
  button { margin: 12px 8px 0 0; padding: 8px 14px; border: 0; border-radius: 10px;
    background: color-mix(in srgb, var(--ink) 8%, transparent); color: var(--ink); font: 600 14px/1.2 'Mot-a-mot Instrument Sans', ui-sans-serif, system-ui, sans-serif; cursor: pointer;
    transition: transform 140ms cubic-bezier(.34, 1.45, .64, 1), background 140ms cubic-bezier(.16, 1, .3, 1); }
  button:hover { background: color-mix(in srgb, var(--ink) 12%, transparent); }
  button:first-of-type { background: var(--accent); color: var(--on-accent); }
  button:first-of-type:hover { background: color-mix(in srgb, var(--accent) 88%, var(--ink)); }
  button:active { transform: scale(.96); }
  button:disabled { opacity: .45; cursor: default; transform: none; }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  input:focus-visible { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  @media (prefers-reduced-motion: reduce) { div { animation: none; } button { transition: none; } }
`);

const STATUTS = { a_apprendre: "À apprendre", connu: "Connu" };

// La bulle affichée, ou null. Une réponse destinée à une ancienne bulle est ignorée.
let bulle = null;

function fermerBulle() {
  bulle?.hote.remove();
  bulle = null;
}

function ouvrirBulle(rectangle) {
  fermerBulle();
  const hote = document.createElement("div");
  const racine = hote.attachShadow({ mode: "open" });
  racine.adoptedStyleSheets = [STYLE_BULLE];
  const contenu = document.createElement("div");
  contenu.setAttribute("role", "dialog");
  contenu.setAttribute("aria-label", "Traduction");
  contenu.setAttribute("aria-live", "polite");
  racine.append(contenu);
  document.documentElement.append(hote);
  bulle = { hote, contenu, rectangle, defilement: { x: scrollX, y: scrollY } };
  return bulle;
}

function remplirBulle({ hote, contenu, rectangle, defilement }, ...elements) {
  contenu.replaceChildren(...elements);
  // Sous le mot, ou au-dessus s'il n'y a pas la place. Jamais hors de l'écran à droite.
  const { offsetWidth: largeur, offsetHeight: hauteur } = contenu;
  const dessous = rectangle.bottom + 8;
  const enBas = dessous + hauteur <= innerHeight || rectangle.top < hauteur + 8;
  const gauche = Math.max(8, Math.min(rectangle.left, document.documentElement.clientWidth - largeur - 8));
  hote.style.setProperty("--gauche", `${gauche + defilement.x}px`);
  const haut = enBas ? dessous : rectangle.top - hauteur - 8;
  hote.style.setProperty("--haut", `${haut + defilement.y}px`);
}

function paragraphe(texte, classe = "") {
  const p = document.createElement("p");
  p.className = classe;
  p.textContent = texte; // Jamais innerHTML : ce texte n'est pas fiable.
  return p;
}

function bouton(texte, action) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = texte;
  b.addEventListener("click", (evenement) => {
    if (evenement.isTrusted) action(); // Un script de la page ne clique pas à la place de l'utilisateur.
  });
  return b;
}

async function envoyer(message) {
  try {
    return await chrome.runtime.sendMessage(message);
  } catch {
    // L'extension a été rechargée : ce script ne peut plus lui parler.
    return { ok: false, code: 422, detail: "Recharge la page pour continuer à traduire." };
  }
}

// Champ pour traduire soi-même, quand l'API n'a pas de clé Claude.
function champTraduction(valeur, valider) {
  const champ = document.createElement("input");
  champ.value = valeur;
  champ.maxLength = 500; // Limite de l'API.
  champ.placeholder = "Ta traduction";
  champ.setAttribute("aria-label", "Ta traduction");
  champ.addEventListener("keydown", (evenement) => {
    evenement.stopPropagation(); // Sinon le site prendrait les lettres pour des raccourcis.
    if (evenement.key === "Enter" && evenement.isTrusted && !evenement.isComposing) valider();
  });
  return champ;
}

// Traduction, statut du mot et boutons pour le changer. `erreur` explique un échec.
function afficherMot(cible, demande, mot, erreur = "") {
  const choisir = (statut) => {
    const traduction = mot.traduction || champ.value.trim();
    if (statut === "a_apprendre" && !traduction) return champ.focus();
    for (const b of boutons) b.disabled = true;
    enregistrer(cible, demande, { ...mot, saisie: champ?.value }, statut, traduction);
  };
  const boutons = [
    bouton("Apprendre", () => choisir("a_apprendre")),
    bouton("Je connais", () => choisir("connu")),
  ];
  const valider = () => {
    if (!boutons[0].disabled) choisir("a_apprendre");
  };
  const champ = mot.traduction ? null : champTraduction(mot.saisie ?? "", valider);

  const elements = [
    ...(champ ? [] : [paragraphe(mot.traduction, "traduction")]),
    paragraphe([mot.lemme, mot.nature].filter(Boolean).join(", "), "discret"),
  ];
  if (mot.statut) elements.push(paragraphe(STATUTS[mot.statut]));
  if (mot.avis) elements.push(paragraphe(mot.avis, "discret"));
  if (champ) elements.push(champ);
  if (erreur) elements.push(paragraphe(erreur));
  remplirBulle(cible, ...elements, ...boutons);
  return boutons;
}

async function enregistrer(cible, demande, mot, statut, traduction) {
  const resultat = await envoyer({ action: "enregistrer", ...demande, statut, traduction });
  if (resultat.ok) actualiserSurlignage();
  if (bulle !== cible) return;

  const nouveaux = resultat.ok
    ? afficherMot(cible, demande, { ...mot, statut, traduction })
    : afficherMot(cible, demande, mot, `Le mot n'est pas enregistré. ${resultat.detail}`);
  // Le bouton cliqué a été remplacé : redonner le focus, pour continuer au clavier.
  nouveaux[statut === "connu" ? 1 : 0].focus();
}

async function traduire(cible, demande) {
  remplirBulle(cible, paragraphe("Traduction en cours…", "discret"));
  const resultat = await envoyer({ action: "traduire", ...demande });
  if (bulle !== cible) return;

  if (resultat.ok) {
    afficherMot(cible, demande, resultat.donnees);
  } else if (resultat.sansCle) {
    afficherMot(cible, demande, { ...resultat.sansCle, avis: resultat.detail });
  } else if (resultat.code === 401) {
    remplirBulle(cible, paragraphe("Connecte-toi en cliquant sur l'icône de l'extension."));
  } else if (resultat.code === 422) {
    remplirBulle(cible, paragraphe(resultat.detail));
  } else {
    remplirBulle(cible, paragraphe(resultat.detail), bouton("Réessayer", () => traduire(cible, demande)));
  }
}

document.addEventListener("dblclick", async (evenement) => {
  // Un script de la page ne peut pas déclencher d'appel à Claude, qui est payant.
  if (!evenement.isTrusted) return;
  // Tout le chemin compte : un élément figé peut se trouver dans un éditeur de texte.
  if (evenement.target === bulle?.hote || evenement.composedPath().some(estZoneDeSaisie)) return;
  // Lire la sélection tout de suite : elle peut changer pendant la détection de la langue.
  const selection = motSelectionne(evenement.composedPath()[0]);
  if (!selection) return;
  const langue = await langueDeLaPage();
  if (!langue) return;
  const { mot, phrase, rectangle } = selection;
  traduire(ouvrirBulle(rectangle), { langue, mot, phrase });
});

document.addEventListener("keydown", (evenement) => {
  if (evenement.key === "Escape") fermerBulle();
}, true);

document.addEventListener("pointerdown", (evenement) => {
  if (evenement.target !== bulle?.hote) fermerBulle();
}, true);
