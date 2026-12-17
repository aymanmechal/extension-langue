import { LANGUES, NIVEAUX } from "../langues.js";

const $ = (id) => document.getElementById(id);
const envoyer = (message) => chrome.runtime.sendMessage(message);
const STATUTS = { a_apprendre: "À apprendre", connu: "Connu" };
let mots = []; // Tous les mots de l'utilisateur, avec leur langue.

function element(balise, proprietes = {}, ...enfants) {
  const noeud = Object.assign(document.createElement(balise), proprietes);
  noeud.append(...enfants);
  return noeud;
}

function bouton(texte, action, classe = "") {
  const b = element("button", { type: "button", className: classe, textContent: texte });
  b.addEventListener("click", action);
  return b;
}

const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;

function signaler(resultat) {
  $("message").textContent =
    resultat.code === 401
      ? "Connecte-toi en cliquant sur l'icône Mot à mot, puis recharge cette page."
      : resultat.detail;
  $("reessayer").hidden = resultat.code === 401;
}

// Vue d'ensemble : une colonne par langue.
async function chargerChiffres() {
  const resultat = await envoyer({ action: "tableau" });
  if (!resultat.ok) {
    signaler(resultat);
    return false;
  }
  const { langues } = resultat.donnees;
  $("langues").replaceChildren(
    ...Object.entries(LANGUES).map(([code, { nom }]) => panneau(code, nom, langues[code])),
  );
  $("niveaux").replaceChildren(
    ...Object.entries(LANGUES).flatMap(([code, { nom }]) => {
      const niveau = langues[code]?.niveau;
      return [
        element("dt", { textContent: nom }),
        element("dd", { textContent: niveau ? `${niveau} · ${NIVEAUX[niveau]}` : "À choisir" }),
      ];
    }),
  );
  return true;
}

function chiffre(nom, valeur, libelle) {
  const dd = element("dd", { className: "num", textContent: valeur });
  dd.dataset.chiffre = nom;
  return element("div", {}, element("dt", { textContent: libelle }), dd);
}

function panneau(code, nom, stats) {
  const niveau = element("span", { className: "niveau", textContent: stats.niveau ?? "—" });
  niveau.dataset.chiffre = "niveau";
  niveau.title = stats.niveau ? NIVEAUX[stats.niveau] : "Niveau à choisir dans les réglages";
  const semaine = stats.revisions_semaine
    ? `${pluriel(stats.revisions_semaine, "révision")}, ${stats.reussite_semaine} % réussies`
    : "Aucune révision cette semaine";
  const reviser = bouton("Réviser", ouvrirRevision, stats.a_reviser ? "principal" : "");
  reviser.disabled = !stats.a_reviser;
  const jouer = element("a", {
    className: "bouton",
    href: `../quiz/quiz.html?langue=${code}`,
    textContent: "Jouer",
  });
  const article = element(
    "article",
    { className: "langue" },
    element("div", { className: "titre-ligne" }, element("h3", { textContent: nom }), niveau),
    element(
      "dl",
      {},
      chiffre("acquis", stats.acquis, "Mots acquis grâce à Mot à mot"),
      chiffre("a_apprendre", stats.a_apprendre, "À apprendre"),
      chiffre("connus", stats.connus, "Connus"),
      chiffre("a_reviser", stats.a_reviser, "À réviser aujourd'hui"),
      chiffre("meilleur_score", stats.meilleur_score ?? "—", "Meilleur score au quiz"),
    ),
    element("p", { className: "semaine discret", textContent: semaine }),
    element("div", { className: "actions" }, reviser, jouer),
  );
  article.dataset.langue = code;
  return article;
}

// La révision vit dans le popup : on l'ouvre si Chrome le permet.
async function ouvrirRevision() {
  try {
    await chrome.action.openPopup();
  } catch {
    $("info-revision").textContent = "Clique sur l'icône Mot à mot, en haut à droite, pour réviser.";
  }
}

// Mes mots : la liste de chaque langue, puis recherche et filtres côté page.
async function chargerMots() {
  const codes = Object.keys(LANGUES);
  const listes = await Promise.all(codes.map((langue) => envoyer({ action: "mots", langue })));
  const echec = listes.find((r) => !r.ok);
  if (echec) return signaler(echec);
  mots = codes.flatMap((langue, i) => listes[i].donnees.map((mot) => ({ ...mot, langue })));
  afficherMots();
}

function afficherMots() {
  const recherche = $("recherche").value.trim().toLowerCase();
  const langue = $("filtre-langue").value;
  const statut = $("filtre-statut").value;
  const visibles = mots.filter(
    (m) =>
      (!langue || m.langue === langue) &&
      (!statut || m.statut === statut) &&
      (!recherche || `${m.lemme} ${m.traduction ?? ""}`.toLowerCase().includes(recherche)),
  );
  $("liste").replaceChildren(...visibles.map(ligne));
  $("compte").textContent = pluriel(visibles.length, "mot");
  $("vide").hidden = visibles.length > 0;
  $("vide").textContent = mots.length
    ? "Aucun mot ne correspond à ces filtres."
    : "Aucun mot pour l'instant. Double-clique sur un mot d'un article pour le garder.";
}

function ligne(mot) {
  const li = element(
    "li",
    {},
    element(
      "div",
      { className: "entete" },
      element("strong", { className: "lemme", lang: mot.langue, textContent: mot.lemme }),
      element("span", { className: `statut ${mot.statut}`, textContent: STATUTS[mot.statut] }),
      element("span", { className: "discret", textContent: LANGUES[mot.langue].nom }),
    ),
    element("p", { className: "traduction", textContent: mot.traduction ?? "" }),
    element("p", { className: "phrase discret", lang: mot.langue, textContent: mot.phrase ?? "" }),
  );
  li.dataset.motId = mot.id;
  const actions = element("div", { className: "actions" });
  if (mot.statut === "a_apprendre") actions.append(bouton("Je le connais", () => changer(mot, "connu")));
  // Apprendre un mot exige sa traduction (F03).
  else if (mot.traduction) actions.append(bouton("À apprendre", () => changer(mot, "a_apprendre")));
  actions.append(bouton("Retirer", () => retirer(mot), "lien"));
  li.append(actions);
  return li;
}

async function changer(mot, statut) {
  const resultat = await envoyer({
    action: "enregistrer",
    langue: mot.langue,
    mot: mot.lemme,
    statut,
    traduction: mot.traduction,
  });
  if (!resultat.ok) return signaler(resultat);
  mot.statut = statut;
  afficherMots();
  await chargerChiffres();
}

async function retirer(mot) {
  const resultat = await envoyer({ action: "supprimerMot", motId: mot.id });
  // Déjà retiré ailleurs (404) : il disparaît aussi d'ici.
  if (!resultat.ok && resultat.code !== 404) return signaler(resultat);
  mots = mots.filter((m) => m !== mot);
  afficherMots();
  await chargerChiffres();
}

// Carte fournie par une autre fonctionnalité : affichée seulement si la route répond.
async function chargerBudget() {
  const resultat = await envoyer({ action: "compteClaude" });
  // Comme le popup (budget.js) : pas de carte sans réponse ou sans budget fixé.
  $("budget").hidden = !resultat.ok || resultat.donnees.pourcentage_restant == null;
  if ($("budget").hidden) return;
  const { cle_perso, fin_cle, budget_usd, depense_usd, pourcentage_restant } = resultat.donnees;
  const cle = cle_perso ? "Ta clé" : "Clé du projet";
  $("budget-cle").textContent = fin_cle ? `${cle}, finissant par ${fin_cle}` : cle;
  const reste = Math.max(0, Math.min(100, Number(pourcentage_restant) || 0));
  $("budget-barre").style.width = `${reste}%`;
  $("budget-detail").textContent =
    `${Number(depense_usd).toFixed(2)} $ dépensés sur ${Number(budget_usd).toFixed(2)} $, ${Math.round(reste)} % restants`;
}

async function charger() {
  $("message").textContent = "";
  $("reessayer").hidden = true;
  await Promise.all([chargerChiffres(), chargerMots(), chargerBudget()]);
}

$("filtre-langue").append(
  ...Object.entries(LANGUES).map(([code, { nom }]) => element("option", { value: code, textContent: nom })),
);
for (const id of ["recherche", "filtre-langue", "filtre-statut"]) $(id).addEventListener("input", afficherMots);
$("reessayer").addEventListener("click", charger);
charger();
