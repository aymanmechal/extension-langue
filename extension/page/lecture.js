// Vue de lecture d'un article réécrit (F07), par-dessus la page.
// Elle vit dans un Shadow DOM ajouté à <html> : la fermer laisse la page telle qu'elle était.

const STYLE_LECTURE = new CSSStyleSheet();
STYLE_LECTURE.replaceSync(`
  /* !important : sinon une règle du site comme « div { … } » l'emporte sur :host. */
  :host { all: initial !important; position: fixed !important; inset: 0 !important;
    z-index: 2147483647 !important; color-scheme: light dark !important; }
  .fond { box-sizing: border-box; height: 100%; overflow-y: auto; padding: 32px 16px;
    background: light-dark(#fbfaf7, #1c1d20); color: light-dark(#22252a, #eceae4);
    font: 18px/1.65 Georgia, "Times New Roman", serif; }
  article { max-width: 680px; margin: 0 auto; }
  header { margin-bottom: 24px; font: 15px/1.5 system-ui, sans-serif; }
  h1 { margin: 0 0 8px; font: 700 1.6rem/1.25 system-ui, sans-serif; }
  p { margin: 0 0 1em; overflow-wrap: anywhere; }
  .discret { color: light-dark(#5d636d, #a9adb5); }
  .avertissement { padding: 8px 12px; border-left: 3px solid light-dark(#17624f, #7fd1b9);
    background: light-dark(#ffffff, #26282c); }
  button { margin-bottom: 16px; padding: 8px 14px; border: 1px solid light-dark(#17624f, #7fd1b9);
    border-radius: 6px; background: none; color: light-dark(#17624f, #7fd1b9); font: inherit;
    cursor: pointer; }
  button:focus-visible { outline: 2px solid light-dark(#17624f, #7fd1b9); outline-offset: 2px; }
`);

let lecture = null; // { hote, avant } : la vue ouverte, et l'élément qui avait le focus.

function fermerLecture() {
  if (!lecture) return;
  lecture.hote.remove();
  document.removeEventListener("keydown", fermerAvecEchap, true);
  lecture.avant?.focus?.();
  lecture = null;
}

function fermerAvecEchap(evenement) {
  if (evenement.key !== "Escape") return;
  evenement.stopPropagation();
  fermerLecture();
}

function element(balise, texte = "", classe = "") {
  const noeud = document.createElement(balise);
  noeud.className = classe;
  noeud.textContent = texte; // Jamais innerHTML : ce texte vient de la page ou de Claude.
  return noeud;
}

function ouvrirLecture({ titre, langue, paragraphes, connus_avant, connus_apres }) {
  fermerLecture();
  fermerBulle();
  const hote = document.createElement("div");
  const racine = hote.attachShadow({ mode: "open" });
  racine.adoptedStyleSheets = [STYLE_LECTURE];

  const revenir = element("button", "Revenir à l'article");
  revenir.type = "button";
  revenir.addEventListener("click", fermerLecture);
  const entete = element("header");
  entete.append(
    revenir,
    element("h1", titre),
    element("p", `Mots connus : ${connus_avant} % dans l'article, ${connus_apres} % ici.`),
    element("p", "Texte réécrit par une IA : il peut contenir des erreurs.", "avertissement"),
  );
  const article = element("article");
  article.lang = langue;
  article.append(entete, ...paragraphes.map((texte) => element("p", texte)));

  const fond = element("div", "", "fond");
  fond.setAttribute("role", "dialog");
  fond.setAttribute("aria-modal", "true");
  fond.setAttribute("aria-label", "Article à mon niveau");
  fond.append(article);
  racine.append(fond);

  lecture = { hote, avant: document.activeElement };
  document.documentElement.append(hote);
  document.addEventListener("keydown", fermerAvecEchap, true);
  revenir.focus();
}

chrome.runtime.onMessage.addListener((message, _expediteur, repondre) => {
  if (message.action !== "afficherReecriture") return false;
  ouvrirLecture(message);
  repondre(true); // Sans réponse, le service worker croirait l'onglet fermé.
  return false;
});
