import { LANGUES, NIVEAUX } from "../langues.js";

const $ = (id) => document.getElementById(id);
const envoyer = (message) => chrome.runtime.sendMessage(message);
const STATUTS = { a_apprendre: "À apprendre", connu: "Connu" };
const PAGE = 40; // Mots affichés d'un coup dans « Mes mots ».
let mots = []; // Tous les mots de l'utilisateur, avec leur langue.
let limite = PAGE;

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

// Vue d'ensemble : un résumé du jour, puis une carte par langue.
async function chargerChiffres() {
  const resultat = await envoyer({ action: "tableau" });
  if (!resultat.ok) {
    signaler(resultat);
    return false;
  }
  const { langues } = resultat.donnees;
  const entrees = Object.entries(LANGUES).filter(([code]) => langues[code]);
  $("langues").replaceChildren(...entrees.map(([code, { nom }]) => panneau(code, nom, langues[code])));
  $("niveaux").replaceChildren(
    ...Object.entries(LANGUES).flatMap(([code, { nom }]) => {
      const niveau = langues[code]?.niveau;
      return [
        element("dt", { textContent: nom }),
        element("dd", { textContent: niveau ? `${niveau} · ${NIVEAUX[niveau]}` : "À choisir" }),
      ];
    }),
  );
  resumer(entrees.map(([code]) => langues[code]));
  // Le quiz du menu s'ouvre dans la langue qui a le plus de mots à apprendre.
  const [langueQuiz = "en"] = entrees
    .map(([code]) => code)
    .sort((a, b) => langues[b].a_apprendre - langues[a].a_apprendre);
  $("lien-quiz").href = `../quiz/quiz.html?langue=${langueQuiz}`;
  return true;
}

function resumer(stats) {
  const total = (cle) => stats.reduce((somme, s) => somme + (s[cle] ?? 0), 0);
  const aReviser = total("a_reviser");
  const acquis = total("acquis");
  const debut = aReviser
    ? `${pluriel(aReviser, "mot")} à réviser aujourd'hui.`
    : "Rien à réviser aujourd'hui. Double-clique sur un mot d'un article pour en garder de nouveaux.";
  $("resume").textContent = acquis ? `${debut} ${pluriel(acquis, "mot")} déjà acquis.` : debut;
  $("reviser-tout").hidden = !aReviser;
}

// Un chiffre lu par les tests : son élément ne contient que la valeur.
function valeur(nom, contenu, classe = "") {
  const span = element("span", { className: `num ${classe}`, textContent: contenu });
  span.dataset.chiffre = nom;
  return span;
}

function repartition(stats) {
  const total = stats.a_apprendre + stats.connus;
  const part = (n) => (total ? `${(n / total) * 100}%` : "0%");
  const barre = element(
    "div",
    { className: "repartition", role: "img", ariaLabel: `${stats.a_apprendre} à apprendre, ${stats.connus} connus` },
    element("span", { className: "seg connu" }),
    element("span", { className: "seg a_apprendre" }),
  );
  barre.children[0].style.width = part(stats.connus);
  barre.children[1].style.width = part(stats.a_apprendre);
  const legende = element(
    "div",
    { className: "legende" },
    element("span", { className: "point a_apprendre" }, valeur("a_apprendre", stats.a_apprendre), " à apprendre"),
    element("span", { className: "point connu" }, valeur("connus", stats.connus), " connus"),
  );
  return element("div", {}, barre, legende);
}

function jauge(stats) {
  const pourcentage = stats.reussite_semaine;
  const cercle = element("div", { className: "jauge", textContent: pourcentage == null ? "—" : `${pourcentage} %` });
  cercle.style.setProperty("--p", pourcentage ?? 0);
  const texte = stats.revisions_semaine
    ? `${pluriel(stats.revisions_semaine, "révision")} cette semaine`
    : "Aucune révision cette semaine";
  return element("div", { className: "semaine" }, cercle, element("span", { className: "discret", textContent: texte }));
}

function panneau(code, nom, stats) {
  const niveau = valeur("niveau", stats.niveau ?? "—", "niveau");
  niveau.title = stats.niveau ? NIVEAUX[stats.niveau] : "Niveau à choisir dans les réglages";
  const reviser = bouton("Réviser", ouvrirRevision, stats.a_reviser ? "principal" : "");
  reviser.disabled = !stats.a_reviser;
  const jouer = element("a", { className: "bouton", href: `../quiz/quiz.html?langue=${code}`, textContent: "Jouer" });
  const article = element(
    "article",
    { className: "langue" },
    element(
      "div",
      { className: "langue-tete" },
      element("h3", { textContent: nom }),
      niveau,
      element("span", { className: "discret", textContent: stats.niveau ? NIVEAUX[stats.niveau] : "Niveau à choisir" }),
    ),
    element(
      "div",
      { className: "langue-milieu" },
      element(
        "div",
        { className: "acquis" },
        valeur("acquis", stats.acquis ?? 0),
        element("span", { className: "discret", textContent: "Mots acquis grâce à Mot à mot" }),
      ),
      jauge(stats),
    ),
    repartition(stats),
    element(
      "div",
      { className: "tuiles" },
      element(
        "div",
        { className: `tuile ${stats.a_reviser ? "chaude" : ""}` },
        element("span", { className: "discret", textContent: "À réviser aujourd'hui" }),
        valeur("a_reviser", stats.a_reviser),
        reviser,
      ),
      element(
        "div",
        { className: "tuile" },
        element("span", { className: "discret", textContent: "Meilleur score au quiz" }),
        valeur("meilleur_score", stats.meilleur_score ?? "—"),
        jouer,
      ),
    ),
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

// Mes mots : la liste de chaque langue, puis recherche, filtres et tri côté page.
async function chargerMots() {
  const codes = Object.keys(LANGUES);
  const listes = await Promise.all(codes.map((langue) => envoyer({ action: "mots", langue })));
  const echec = listes.find((r) => !r.ok);
  if (echec) return signaler(echec);
  mots = codes.flatMap((langue, i) => listes[i].donnees.map((mot) => ({ ...mot, langue })));
  afficherMots();
}

// Les menus de filtre affichent le nombre de mots de chaque choix.
function compterFiltres() {
  const compte = (filtre) => mots.filter(filtre).length;
  for (const option of $("filtre-langue").options) {
    const nom = option.value ? LANGUES[option.value].nom : "Toutes les langues";
    option.textContent = `${nom} (${compte((m) => !option.value || m.langue === option.value)})`;
  }
  const libelles = { "": "Tous les statuts", a_apprendre: "À apprendre", connu: "Connus" };
  for (const option of $("filtre-statut").options) {
    option.textContent = `${libelles[option.value]} (${compte((m) => !option.value || m.statut === option.value)})`;
  }
  $("sommaire-compte").textContent = mots.length || "";
}

const comparer = {
  alpha: (a, b) => a.lemme.localeCompare(b.lemme, "fr", { sensitivity: "base" }),
  "alpha-inverse": (a, b) => b.lemme.localeCompare(a.lemme, "fr", { sensitivity: "base" }),
  a_apprendre: (a, b) =>
    (a.statut === "a_apprendre" ? 0 : 1) - (b.statut === "a_apprendre" ? 0 : 1) || comparer.alpha(a, b),
};

function afficherMots() {
  const recherche = $("recherche").value.trim().toLowerCase();
  const langue = $("filtre-langue").value;
  const statut = $("filtre-statut").value;
  const visibles = mots
    .filter(
      (m) =>
        (!langue || m.langue === langue) &&
        (!statut || m.statut === statut) &&
        (!recherche || `${m.lemme} ${m.traduction ?? ""}`.toLowerCase().includes(recherche)),
    )
    .sort(comparer[$("tri").value]);
  $("liste").replaceChildren(...visibles.slice(0, limite).map(ligne));
  $("compte").textContent = pluriel(visibles.length, "mot");
  $("vide").hidden = visibles.length > 0;
  $("vide").textContent = mots.length
    ? "Aucun mot ne correspond à ces filtres."
    : "Aucun mot pour l'instant. Double-clique sur un mot d'un article pour le garder.";
  const reste = visibles.length - limite;
  $("plus").hidden = reste <= 0;
  $("plus").textContent = `Afficher ${Math.min(reste, PAGE)} mots de plus`;
  compterFiltres();
}

function ligne(mot) {
  const li = element(
    "li",
    { className: mot.statut },
    element(
      "div",
      { className: "entete" },
      element("strong", { className: "lemme", lang: mot.langue, textContent: mot.lemme }),
      element("span", { className: `statut ${mot.statut}`, textContent: STATUTS[mot.statut] }),
      element("span", { className: "etiquette", textContent: LANGUES[mot.langue].nom }),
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
  $("lien-budget").hidden = $("budget").hidden;
  if ($("budget").hidden) return;
  const { cle_perso, fin_cle, budget_usd, depense_usd, pourcentage_restant } = resultat.donnees;
  const cle = cle_perso ? "Ta clé" : "Clé du projet";
  $("budget-cle").textContent = fin_cle ? `${cle}, finissant par ${fin_cle}` : cle;
  const reste = Math.max(0, Math.min(100, Number(pourcentage_restant) || 0));
  $("budget-barre").style.width = `${reste}%`;
  $("budget-detail").textContent =
    `${Number(depense_usd).toFixed(2)} $ dépensés sur ${Number(budget_usd).toFixed(2)} $, ${Math.round(reste)} % restants`;
}

// Sommaire : la section visible à l'écran est mise en avant.
function suivreSections() {
  const liens = [...document.querySelectorAll(".sommaire a")];
  const observateur = new IntersectionObserver(
    (entrees) => {
      for (const entree of entrees) {
        if (!entree.isIntersecting) continue;
        for (const lien of liens) {
          if (lien.hash === `#${entree.target.id}`) lien.setAttribute("aria-current", "true");
          else lien.removeAttribute("aria-current");
        }
      }
    },
    { rootMargin: "-30% 0px -60% 0px" },
  );
  for (const id of ["vue", "mes-mots", "mes-niveaux", "budget"]) observateur.observe($(id));
}

async function charger() {
  $("message").textContent = "";
  $("reessayer").hidden = true;
  await Promise.all([chargerChiffres(), chargerMots(), chargerBudget()]);
}

$("filtre-langue").append(
  ...Object.entries(LANGUES).map(([code, { nom }]) => element("option", { value: code, textContent: nom })),
);
for (const id of ["recherche", "filtre-langue", "filtre-statut", "tri"]) {
  $(id).addEventListener("input", () => {
    limite = PAGE;
    afficherMots();
  });
}
$("plus").addEventListener("click", () => {
  limite += PAGE;
  afficherMots();
});
// « / » place le curseur dans la recherche, comme sur beaucoup de sites.
addEventListener("keydown", (e) => {
  if (e.key !== "/" || e.target.closest("input, select, textarea")) return;
  e.preventDefault();
  $("recherche").focus();
});
$("reviser-tout").addEventListener("click", ouvrirRevision);
$("reessayer").addEventListener("click", charger);
suivreSections();
charger();
