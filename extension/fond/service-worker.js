// Seul fichier qui appelle l'API et qui lit le jeton de session.

const API = "http://localhost:8000";

// Les content scripts n'ont pas accès au jeton.
chrome.storage.local.setAccessLevel({ accessLevel: "TRUSTED_CONTEXTS" });

async function appeler(methode, route, corps) {
  const { jeton } = await chrome.storage.local.get("jeton");
  const entetes = {};
  if (corps) entetes["Content-Type"] = "application/json";
  if (jeton) entetes.Authorization = `Bearer ${jeton}`;

  let reponse;
  try {
    reponse = await fetch(API + route, {
      method: methode,
      headers: entetes,
      body: corps && JSON.stringify(corps),
    });
  } catch {
    return { ok: false, code: 0, detail: "Le serveur local ne répond pas. Vérifie qu'il est lancé." };
  }

  const donnees = await reponse.json().catch(() => ({}));
  if (reponse.ok) return { ok: true, donnees };
  // Session expirée ou supprimée : le jeton ne sert plus à rien.
  if (reponse.status === 401) await chrome.storage.local.remove("jeton");
  return {
    ok: false,
    code: reponse.status,
    detail: donnees.detail ?? "Une erreur est survenue.",
    champs: donnees.champs ?? {},
    sansCle: donnees.sans_cle, // Présent si l'API n'a pas de clé Claude.
  };
}

async function ouvrirSession(route, { email, motDePasse }) {
  const resultat = await appeler("POST", route, { email, mot_de_passe: motDePasse });
  if (!resultat.ok) return resultat;
  await chrome.storage.local.set({ jeton: resultat.donnees.jeton });
  return { ok: true };
}

// Le texte de l'article affiché dans l'onglet, ou une erreur à montrer telle quelle.
async function lirePage(onglet) {
  const illisible = (detail) => ({ erreur: { ok: false, code: 422, detail } });
  let page;
  try {
    page = await chrome.tabs.sendMessage(onglet, { action: "lirePage" });
  } catch {
    return illisible("Cette page ne peut pas être lue. Recharge-la, ou ouvre un article.");
  }
  if (!page.langue) return illisible("Cette page n'est ni en anglais ni en espagnol.");
  if (!page.texte) return illisible("Cette page ne contient pas de texte à lire.");
  return { page };
}

async function apprendrePage({ onglet }) {
  const { page, erreur } = await lirePage(onglet);
  if (erreur) return erreur;
  const resultat = await appeler("POST", "/pages", page);
  // L'onglet a pu être fermé entre-temps.
  if (resultat.ok) chrome.tabs.sendMessage(onglet, { action: "actualiser" }).catch(() => {});
  return resultat;
}

// La réécriture s'ouvre dans un onglet de l'extension : la page d'origine n'est jamais modifiée.
async function reecrire({ onglet }) {
  const { page, erreur } = await lirePage(onglet);
  if (erreur) return erreur;
  const { langue, titre, texte } = page;
  const resultat = await appeler("POST", "/reecritures", { langue, titre, texte });
  if (!resultat.ok) return resultat;

  // storage.session reste en mémoire et n'est lisible que par l'extension.
  const id = crypto.randomUUID();
  await chrome.storage.session.set({ [`lecture-${id}`]: { langue, titre, ...resultat.donnees } });
  const { index } = await chrome.tabs.get(onglet);
  await chrome.tabs.create({
    url: chrome.runtime.getURL(`lecture/lecture.html?id=${id}`),
    index: index + 1,
    openerTabId: onglet, // Fermer la lecture ramène à l'article.
  });
  return { ok: true };
}

const actions = {
  apprendrePage,
  reecrire,
  inscription: (message) => ouvrirSession("/inscription", message),
  connexion: (message) => ouvrirSession("/connexion", message),
  async deconnexion() {
    const resultat = await appeler("POST", "/deconnexion");
    if (resultat.ok) await chrome.storage.local.remove("jeton");
    return resultat;
  },
  async niveaux() {
    const { jeton } = await chrome.storage.local.get("jeton");
    return jeton ? appeler("GET", "/niveaux") : { ok: false, code: 401 };
  },
  choisirNiveau: ({ langue, niveau }) => appeler("PUT", `/niveaux/${langue}`, { niveau }),
  traduire: ({ langue, mot, phrase }) => appeler("POST", "/traductions", { langue, mot, phrase }),
  async analyser({ langue, formes }) {
    const { jeton } = await chrome.storage.local.get("jeton");
    return jeton ? appeler("POST", "/analyses", { langue, formes }) : { ok: false, code: 401 };
  },
  testVocabulaire: ({ langue }) => appeler("GET", `/tests-vocabulaire/${langue}`),
  estimerNiveau: ({ langue, coches }) => appeler("POST", `/tests-vocabulaire/${langue}`, { coches }),
  revisions: () => appeler("GET", "/revisions"),
  reviser: ({ motId, reussie }) => appeler("POST", "/revisions", { mot_id: motId, reussie }),
  mots: ({ langue }) => appeler("GET", `/mots?langue=${encodeURIComponent(langue)}`),
  quiz: ({ langue }) => appeler("GET", `/quiz/${encodeURIComponent(langue)}`),
  finirQuiz: ({ langue, reponses }) =>
    appeler("POST", `/quiz/${encodeURIComponent(langue)}/parties`, { reponses }),
  compteClaude: () => appeler("GET", "/claude/compte"),
  budgetClaude: ({ budget }) => appeler("PUT", "/claude/budget", { budget_usd: budget }),
  // La clé ne fait que passer : elle n'est gardée ni dans l'extension ni dans le navigateur.
  cleClaude: ({ cle }) => appeler("PUT", "/claude/cle", { cle }),
  supprimerCleClaude: () => appeler("DELETE", "/claude/cle"),
  enregistrer: ({ langue, mot, statut, traduction, phrase }) =>
    appeler("PUT", "/mots", { langue, mot, statut, traduction, phrase }),
};

chrome.runtime.onMessage.addListener((message, _expediteur, repondre) => {
  if (!Object.hasOwn(actions, message.action)) return false;
  actions[message.action](message).then(repondre);
  return true; // La réponse arrivera plus tard.
});
