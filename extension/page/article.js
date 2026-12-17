// Donne au service worker le texte de l'article, à la demande de l'utilisateur.

const LONGUEUR_ARTICLE = 100_000; // Limite de l'API.

// Un bloc par ligne, pour que l'API ne mélange pas un titre et la phrase qui suit.
function texteDeLArticle() {
  // Un élément caché (modèle, fenêtre fermée) n'est pas ce que l'utilisateur lit.
  const visible = (selecteur) =>
    [...document.querySelectorAll(selecteur)].find((e) => e.checkVisibility({ visibilityProperty: true }));
  const article = visible("article") ?? visible("main") ?? document.body;
  if (estDansUneZoneDeSaisie(article)) return ""; // Un brouillon n'est pas un article.
  let texte = "";
  (function parcourir(parent) {
    for (const noeud of parent.childNodes) {
      if (noeud.nodeType === Node.TEXT_NODE) texte += noeud.data.replace(/\s+/g, " ");
      if (noeud.nodeType !== Node.ELEMENT_NODE) continue;
      const { display } = getComputedStyle(noeud);
      if (display === "none") continue;
      const enLigne = /^(inline|contents|ruby)/.test(display);
      if (noeud.matches(SEPARATEURS) || noeud.matches(NON_LUS) || estZoneDeSaisie(noeud)) {
        texte += enLigne ? " " : "\n";
        continue;
      }
      if (!enLigne) texte += "\n";
      parcourir(noeud);
      if (!enLigne) texte += "\n";
    }
  })(article);
  return texte.replace(/ +/g, " ").replace(/\s*\n\s*/g, "\n").trim().slice(0, LONGUEUR_ARTICLE);
}

async function lirePage() {
  return {
    langue: await langueDeLaPage(),
    url: location.href,
    titre: document.title.slice(0, 500),
    texte: texteDeLArticle(),
  };
}

chrome.runtime.onMessage.addListener((message, _expediteur, repondre) => {
  if (message.action === "actualiser") actualiserSurlignage();
  if (message.action !== "lirePage") return false;
  lirePage().then(repondre);
  return true; // La réponse arrivera plus tard.
});
