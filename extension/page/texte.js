// Lecture de la page : langue, mot sélectionné et phrase qui l'entoure.
// Les content scripts ne sont pas des modules : ces fonctions sont partagées avec bulle.js.

const LANGUES_GEREES = ["en", "es"];
const LONGUEUR_PHRASE = 500; // Limite de l'API.
// Éléments sans texte à lire, mais qui séparent deux mots à l'écran.
const NON_LUS = "script, style, noscript, template, pre, code";
const SEPARATEURS = "br, img, svg, button, video, audio, canvas, iframe, object";

async function langueDeLaPage() {
  let code = document.documentElement.lang;
  if (!code) {
    const texte = document.body.innerText.slice(0, 5000);
    code = (await chrome.i18n.detectLanguage(texte)).languages[0]?.language ?? "";
  }
  code = code.slice(0, 2).toLowerCase();
  return LANGUES_GEREES.includes(code) ? code : null;
}

function estZoneDeSaisie(noeud) {
  if (!(noeud instanceof Element)) return false;
  if (noeud.isContentEditable || noeud.matches("input, textarea, select")) return true;
  // Ancienne façon de rendre une zone modifiable, que isContentEditable ignore.
  return getComputedStyle(noeud).webkitUserModify !== "read-only";
}

function estDansUneZoneDeSaisie(noeud) {
  for (let n = noeud; n; n = n.parentNode) if (estZoneDeSaisie(n)) return true;
  return false;
}

// Plus proche ancêtre qui forme un bloc de texte, comme un paragraphe.
function blocDeTexte(noeud) {
  let element = noeud.nodeType === Node.ELEMENT_NODE ? noeud : noeud.parentElement;
  while (element.parentElement && getComputedStyle(element).display.startsWith("inline")) {
    element = element.parentElement;
  }
  return element;
}

// Texte du bloc tel qu'on le lit autour de la sélection, et position du mot dedans.
// `textContent` ne convient pas : il colle les mots séparés par une balise, et il lit les scripts
// et les zones de saisie.
function texteAutour(bloc, plage, mot) {
  const repere = plage.startContainer;
  let texte = "";
  let debutPlage = -1;
  const position = () => (debutPlage < 0 ? -1 : texte.indexOf(mot, debutPlage));

  // Renvoie true quand le passage qui contient le mot est complet.
  function finDePassage() {
    if (position() >= 0) return true;
    texte = "";
    if (debutPlage >= 0) debutPlage = 0;
    return false;
  }

  function parcourir(parent) {
    for (const noeud of parent.childNodes) {
      if (noeud === repere) debutPlage = texte.length + plage.startOffset;
      if (noeud.nodeType === Node.TEXT_NODE) texte += noeud.data;
      if (noeud.nodeType !== Node.ELEMENT_NODE) continue;

      const { display } = getComputedStyle(noeud);
      if (noeud.matches(SEPARATEURS) || estZoneDeSaisie(noeud)) {
        texte += " ";
      } else if (display === "none") {
        continue;
      } else if (/^(inline|contents|ruby)/.test(display)) {
        if (parcourir(noeud)) return true;
      } else if (finDePassage() || parcourir(noeud) || finDePassage()) {
        return true;
      }
    }
    return false;
  }

  parcourir(bloc);
  return { texte, position: position() };
}

// Renvoie { mot, phrase, rectangle }, ou null si la sélection n'est pas un seul mot sous le clic.
function motSelectionne(elementClique) {
  const selection = getSelection();
  if (!selection.rangeCount) return null;
  const plage = selection.getRangeAt(0);
  // Un double-clic sur un bouton laisse sélectionné un mot choisi ailleurs, parfois dans un éditeur.
  if (!plage.intersectsNode(elementClique) || estDansUneZoneDeSaisie(plage.startContainer)) return null;
  const mot = plage.toString().trim(); // Sous Windows, la sélection peut inclure l'espace qui suit.
  if (mot.length > 60 || !/^\p{L}+(?:['’]\p{L}+)*$/u.test(mot)) return null;

  const { texte: brutAutour, position } = texteAutour(blocDeTexte(plage.startContainer), plage, mot);
  if (position < 0) return null;

  // Un retour à la ligne du code HTML n'est qu'une espace à l'écran, pas une fin de phrase.
  const compacter = (texte) => texte.replace(/\s+/g, " ");
  const texteAvant = compacter(brutAutour.slice(0, position));
  const texte = texteAvant + mot + compacter(brutAutour.slice(position + mot.length));
  const debut = texteAvant.length;

  const segments = new Intl.Segmenter(undefined, { granularity: "sentence" }).segment(texte);
  const { segment, index } = segments.containing(debut);
  const avant = segment.slice(0, debut - index).trimStart();
  const apres = segment.slice(debut - index + mot.length).trimEnd();

  // Phrase trop longue : garder autant de texte que possible de chaque côté du mot.
  const place = LONGUEUR_PHRASE - mot.length;
  const placeAvant = Math.min(avant.length, Math.max(Math.floor(place / 2), place - apres.length));
  const phrase = avant.slice(avant.length - placeAvant) + mot + apres.slice(0, place - placeAvant);

  return { mot, phrase, rectangle: plage.getBoundingClientRect() };
}
