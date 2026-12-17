// Donne au service worker le texte de l'article, à la demande de l'utilisateur.

const LONGUEUR_ARTICLE = 100_000; // Limite de l'API.

function blocsDeLArticle() {
  // Un élément caché (modèle, fenêtre fermée) n'est pas ce que l'utilisateur lit.
  const visible = (selecteur) =>
    [...document.querySelectorAll(selecteur)].find((e) => e.checkVisibility({ visibilityProperty: true }));
  const article = visible("article") ?? visible("main") ?? document.body;
  if (estDansUneZoneDeSaisie(article)) return []; // Un brouillon n'est pas un article.
  return blocsDe(article);
}

// Blocs de texte de `racine` dans l'ordre de lecture (titre, paragraphe, élément de liste) :
// le texte de chacun et ses nœuds de texte, que « À mon niveau » remplace.
function blocsDe(racine) {
  const blocs = [];
  let bloc = { texte: "", noeuds: [] };
  const couper = () => {
    blocs.push(bloc);
    bloc = { texte: "", noeuds: [] };
  };
  (function parcourir(parent) {
    for (const noeud of parent.childNodes) {
      if (noeud.nodeType === Node.TEXT_NODE) {
        bloc.texte += noeud.data;
        bloc.noeuds.push(noeud);
      }
      if (noeud.nodeType !== Node.ELEMENT_NODE) continue;
      const { display } = getComputedStyle(noeud);
      if (display === "none") continue;
      const enLigne = /^(inline|contents|ruby)/.test(display);
      if (noeud.matches(SEPARATEURS) || noeud.matches(NON_LUS) || estZoneDeSaisie(noeud)) {
        if (enLigne) bloc.texte += " ";
        else couper();
        continue;
      }
      if (!enLigne) couper();
      parcourir(noeud);
      if (!enLigne) couper();
    }
  })(racine);
  couper();
  return blocs
    .map(({ texte, noeuds }) => ({ texte: texte.replace(/\s+/g, " ").trim(), noeuds }))
    .filter(({ texte }) => texte);
}

// Les blocs du dernier texte lu, pour y placer sa réécriture.
let blocsLus = [];

async function lirePage() {
  return {
    langue: await langueDeLaPage(),
    url: location.href,
    titre: document.title.slice(0, 500),
    // Un bloc par ligne, pour que l'API ne mélange pas un titre et la phrase qui suit.
    texte: (blocsLus = blocsDeLArticle())
      .map(({ texte }) => texte)
      .join("\n")
      .slice(0, LONGUEUR_ARTICLE),
  };
}

chrome.runtime.onMessage.addListener((message, _expediteur, repondre) => {
  if (message.action === "actualiser") actualiserSurlignage();
  if (message.action === "afficherReecriture") {
    afficherReecriture(blocsLus, message);
    repondre(true);
  }
  if (message.action !== "lirePage") return false;
  if (message.original) revenirAuTexteOriginal(); // « À mon niveau » relancé : partir de l'original.
  lirePage().then(repondre);
  return true; // La réponse arrivera plus tard.
});
