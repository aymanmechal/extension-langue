// Surligne les mots à apprendre, sans modifier le DOM de la page.

const NOM_SURLIGNAGE = "mots-a-apprendre";
const FORMES_PAR_DEMANDE = 5000; // Limite de l'API.
const LONGUEUR_FORME = 60; // Limite de l'API.
const DELAI = 400; // Regroupe les changements rapprochés, en millisecondes.
const REPOS = 20; // Une grande page animée est relue moins souvent : 20 fois la durée de lecture...
const DELAI_MAX = 10_000; // ... sans dépasser 10 secondes.

// Forme du texte -> true si elle est à surligner. Évite de redemander les mêmes formes.
let formesConnues = new Map();
let langue = null;
let attente = null;
let dureeLecture = 0;
let enCours = false;
let aRefaire = false;
let enPanne = false; // API éteinte ou utilisateur non connecté : ne plus rien demander.

function* textesDeLaPage() {
  if (estDansUneZoneDeSaisie(document.body)) return; // Page entièrement modifiable.
  const filtre = (noeud) => {
    if (noeud.nodeType === Node.TEXT_NODE) return NodeFilter.FILTER_ACCEPT;
    const ignorer = noeud.matches(NON_LUS) || estZoneDeSaisie(noeud);
    return ignorer ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP;
  };
  const types = NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT;
  const parcours = document.createTreeWalker(document.body, types, filtre);
  while (parcours.nextNode()) yield parcours.currentNode;
}

// Même découpage que linguistique.py.
const formesDuTexte = (texte) => texte.matchAll(/\p{L}+(?:['’]\p{L}+)*/gu);

async function demanderNouvellesFormes() {
  const connues = formesConnues; // Remplacée si un mot change : une réponse en retard est perdue.
  const nouvelles = new Set();
  for (const noeud of textesDeLaPage()) {
    for (const [forme] of formesDuTexte(noeud.data)) {
      if (forme.length <= LONGUEUR_FORME && !connues.has(forme)) nouvelles.add(forme);
    }
  }
  const liste = [...nouvelles];
  for (let i = 0; i < liste.length; i += FORMES_PAR_DEMANDE) {
    const formes = liste.slice(i, i + FORMES_PAR_DEMANDE);
    const resultat = await envoyer({ action: "analyser", langue, formes });
    if (!resultat.ok) return false;
    const aApprendre = new Set(resultat.donnees.a_apprendre);
    for (const forme of formes) connues.set(forme, aApprendre.has(forme));
  }
  return true;
}

function appliquerSurlignage() {
  const debut = performance.now();
  const surlignage = new Highlight();
  for (const noeud of textesDeLaPage()) {
    for (const { 0: forme, index } of formesDuTexte(noeud.data)) {
      if (!formesConnues.get(forme)) continue;
      const plage = document.createRange();
      plage.setStart(noeud, index);
      plage.setEnd(noeud, index + forme.length);
      surlignage.add(plage);
    }
  }
  CSS.highlights.set(NOM_SURLIGNAGE, surlignage);
  dureeLecture = performance.now() - debut;
}

async function surligner() {
  if (enCours) {
    aRefaire = true;
    return;
  }
  enCours = true;
  do {
    aRefaire = false;
    langue ??= await langueDeLaPage();
    if (!langue || enPanne) break;
    const connues = formesConnues;
    if (await demanderNouvellesFormes()) appliquerSurlignage();
    // Si un mot a changé entre-temps, cet échec est périmé et une autre lecture va suivre.
    else if (connues === formesConnues) enPanne = true;
  } while (aRefaire);
  enCours = false;
}

// À appeler quand les mots de l'utilisateur ont changé.
function actualiserSurlignage() {
  formesConnues = new Map();
  enPanne = false;
  surligner();
}

// Pas d'annulation du délai en cours : une page qui change sans arrêt serait sinon jamais traitée.
new MutationObserver(() => {
  attente ??= setTimeout(() => {
    attente = null;
    surligner();
  }, Math.min(DELAI_MAX, Math.max(DELAI, dureeLecture * REPOS)));
}).observe(document.documentElement, { childList: true, characterData: true, subtree: true });

surligner();
