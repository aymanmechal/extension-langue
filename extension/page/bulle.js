// Bulle de traduction, affichée au double-clic sur un mot.

const STYLE_BULLE = new CSSStyleSheet();
STYLE_BULLE.replaceSync(`
  /* !important : sinon une règle du site comme « div { … } » l'emporte sur :host. */
  :host { all: initial !important; position: absolute !important; left: var(--gauche) !important;
    top: var(--haut) !important; z-index: 2147483647 !important; color-scheme: light dark !important; }
  div { box-sizing: border-box; width: max-content; min-width: 140px; max-width: 300px; padding: 12px 14px;
    border: 1px solid light-dark(#cfccc3, #4a4e55); border-radius: 8px; background: light-dark(#ffffff, #26282c);
    color: light-dark(#22252a, #eceae4); box-shadow: 0 4px 16px rgb(0 0 0 / 0.18); font: 15px/1.4 system-ui, sans-serif; }
  p { margin: 0; overflow-wrap: anywhere; }
  .traduction { font-size: 1.15rem; font-weight: 600; }
  .discret { margin-top: 2px; color: light-dark(#5d636d, #a9adb5); font-size: 0.87rem; }
  input { display: block; box-sizing: border-box; width: 100%; margin-top: 10px; padding: 7px 9px; border: 1px solid light-dark(#cfccc3, #4a4e55);
    border-radius: 6px; background: transparent; color: inherit; font: inherit; }
  button { margin: 10px 8px 0 0; padding: 6px 12px; border: 1px solid light-dark(#17624f, #7fd1b9); border-radius: 6px;
    background: none; color: light-dark(#17624f, #7fd1b9); font: inherit; cursor: pointer; }
  button:disabled { opacity: 0.5; cursor: default; }
  button:focus-visible, input:focus-visible { outline: 2px solid light-dark(#17624f, #7fd1b9); outline-offset: 2px; }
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
