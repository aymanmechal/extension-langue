import { afficherBudget } from "../budget.js";
import { LANGUES } from "../langues.js";

const $ = (id) => document.getElementById(id);
const CHAMPS = { email: "email", mot_de_passe: "mot-de-passe" };
let mode = "connexion";
let aReessayer = actualiser; // Ce que relance le bouton « Réessayer ».
let session = 0; // Change à chaque connexion ou déconnexion.

// Les mots ajoutés appartiennent au compte connecté : ils disparaissent avec lui.
function changerDeSession() {
  session += 1;
  $("etat").textContent = "";
  $("ajoutes").replaceChildren();
  $("ajoutes").hidden = true;
}

function choisirMode(nouveau) {
  mode = nouveau;
  const inscription = mode === "inscription";
  $("titre").textContent = inscription ? "Créer un compte" : "Se connecter";
  $("valider").textContent = inscription ? "Créer mon compte" : "Se connecter";
  $("basculer").textContent = inscription ? "J'ai déjà un compte" : "Créer un compte";
  $("mot-de-passe").autocomplete = inscription ? "new-password" : "current-password";
  $("aide").hidden = !inscription;
  afficherErreurs({});
}

function afficherErreurs({ detail = "", champs = {} }) {
  for (const [nom, id] of Object.entries(CHAMPS)) {
    $(`erreur-${id}`).textContent = champs[nom] ?? "";
    $(id).setAttribute("aria-invalid", String(nom in champs));
  }
  // Un message déjà placé à côté d'un champ n'est pas répété en bas.
  $("message").textContent = Object.keys(champs).length ? "" : detail;
}

async function actualiser() {
  const resultat = await chrome.runtime.sendMessage({ action: "niveaux" });
  const deconnecte = resultat.code === 401;
  $("compte").hidden = !resultat.ok;
  $("acces").hidden = !deconnecte;
  $("reessayer").hidden = resultat.ok || deconnecte;
  $("message").textContent = resultat.ok || deconnecte ? "" : resultat.detail;
  aReessayer = actualiser;
  if (!resultat.ok) return;

  await Promise.all([chargerRevisions(), chargerJeu(), chargerBudget(), chargerAcquis()]);
  $("niveaux").replaceChildren(
    ...Object.entries(LANGUES).flatMap(([code, { nom }]) =>
      ligne(nom, resultat.donnees[code] ?? "À choisir"),
    ),
  );
}

function ligne(terme, valeur) {
  const dt = document.createElement("dt");
  const dd = document.createElement("dd");
  dt.textContent = terme;
  dd.textContent = valeur;
  return [dt, dd];
}

function resumer({ ajoutes, restants }) {
  if (!ajoutes.length && !restants) return "Aucun nouveau mot à apprendre sur cette page.";
  const s = ajoutes.length > 1 ? "s" : "";
  const fait = ajoutes.length ? `${ajoutes.length} mot${s} ajouté${s}.` : "Aucun mot ajouté.";
  return restants ? `${fait} Il en reste ${restants} : clique encore pour continuer.` : fait;
}

// Commun à « Apprendre cette page » et « À mon niveau » : lit l'onglet actif, puis appelle l'API.
async function agirSurLaPage(action, attente) {
  const [onglet] = await chrome.tabs.query({ active: true, currentWindow: true });
  const boutons = [$("apprendre"), $("a-mon-niveau")];
  for (const b of boutons) b.disabled = true;
  $("reessayer").hidden = true;
  $("message").textContent = "";
  $("ajoutes").hidden = true;
  $("etat").textContent = attente;
  const demandeur = session;
  const resultat = await chrome.runtime.sendMessage({ action, onglet: onglet.id });
  for (const b of boutons) b.disabled = false;
  if (demandeur !== session) return null; // Réponse destinée au compte précédent.
  $("etat").textContent = "";
  if (resultat.ok || resultat.code === 401) return resultat;
  $("message").textContent = resultat.detail;
  // Réessayer ne sert que si l'API ou Claude n'a pas répondu correctement.
  aReessayer = action === "reecrire" ? reecrire : apprendrePage;
  $("reessayer").hidden = resultat.code === 409 || resultat.code === 422;
  return resultat;
}

async function apprendrePage() {
  const resultat = await agirSurLaPage("apprendrePage", "Ajout des mots en cours…");
  if (!resultat) return;
  if (resultat.code === 401) return actualiser();
  if (!resultat.ok) return;
  const { ajoutes } = resultat.donnees;
  $("etat").textContent = resumer(resultat.donnees);
  $("ajoutes").replaceChildren(...ajoutes.flatMap((a) => ligne(a.mot, a.traduction)));
  $("ajoutes").hidden = !ajoutes.length;
  // Les mots ajoutés sont à réviser dès aujourd'hui, et jouables.
  await Promise.all([chargerRevisions(), chargerJeu()]);
}

async function reecrire() {
  const attente = "Réécriture en cours, jusqu'à 30 secondes…";
  const resultat = await agirSurLaPage("reecrire", attente);
  if (!resultat) return;
  if (resultat.code === 401) return actualiser();
  if (resultat.ok) $("etat").textContent = "Texte réécrit dans la page.";
}

async function chargerBudget() {
  const resultat = await chrome.runtime.sendMessage({ action: "compteClaude" });
  afficherBudget($("budget"), $("budget-barre"), resultat.ok ? resultat.donnees : null);
}

// F13 : total des mots acquis, toutes langues confondues, caché à 0 ou en cas d'échec.
async function chargerAcquis() {
  const resultat = await chrome.runtime.sendMessage({ action: "tableau" });
  const n = resultat.ok
    ? Object.values(resultat.donnees.langues).reduce((somme, l) => somme + l.acquis, 0)
    : 0;
  $("acquis").textContent = `${n} mot${n > 1 ? "s" : ""} acquis grâce à Mot à mot`;
  $("acquis").hidden = !n;
}

let aReviser = []; // Mots du jour restants, le premier est sur la carte.

async function chargerRevisions() {
  const resultat = await chrome.runtime.sendMessage({ action: "revisions" });
  aReviser = resultat.ok ? resultat.donnees : [];
  $("carte").hidden = true;
  afficherRevisions();
  if (!resultat.ok && resultat.code !== 401) $("a-reviser").textContent = resultat.detail;
}

function afficherRevisions() {
  const n = aReviser.length;
  $("a-reviser").textContent = n
    ? `${n} mot${n > 1 ? "s" : ""} à réviser`
    : "Aucun mot à réviser aujourd'hui.";
  $("reviser").hidden = !n || !$("carte").hidden;
  if (!n) $("carte").hidden = true;
}

function montrerCarte() {
  const [mot] = aReviser;
  $("carte-mot").textContent = mot.lemme;
  $("carte-mot").lang = mot.langue;
  $("carte-phrase").textContent = mot.phrase ?? "";
  // La réponse n'est écrite qu'à la demande.
  $("carte-traduction").textContent = "";
  $("carte-traduction").hidden = true;
  $("reponses").hidden = true;
  $("montrer").hidden = false;
  $("carte").hidden = false;
  afficherRevisions();
}

async function repondre(reussie) {
  $("savais").disabled = $("savais-pas").disabled = true;
  const resultat = await chrome.runtime.sendMessage({
    action: "reviser",
    motId: aReviser[0].mot_id,
    reussie,
  });
  $("savais").disabled = $("savais-pas").disabled = false;
  if (!resultat.ok) {
    if (resultat.code === 401) return actualiser();
    $("message").textContent = resultat.detail;
    // Un mot retiré entre-temps (404) ne doit pas bloquer la carte : on passe au suivant.
    if (resultat.code !== 404) return;
  }
  if (resultat.ok && reussie) chargerAcquis(); // Le mot vient d'être acquis (F13).
  aReviser.shift();
  if (aReviser.length) montrerCarte();
  else afficherRevisions();
}

function ouvrirQuiz(langue) {
  chrome.tabs.create({ url: chrome.runtime.getURL(`quiz/quiz.html?langue=${langue}`) });
}

// Un bouton « Jouer » par langue qui a des mots à apprendre, ou un seul s'il n'y en a qu'une.
// Sans aucun mot, le quiz expliquera qu'il en faut au moins 4.
async function chargerJeu() {
  const codes = Object.keys(LANGUES);
  const listes = await Promise.all(
    codes.map((langue) => chrome.runtime.sendMessage({ action: "mots", langue })),
  );
  const avecMots = codes.filter(
    (_, i) => listes[i].ok && listes[i].donnees.some((m) => m.statut === "a_apprendre"),
  );
  const parLangue = avecMots.length > 1;
  $("jouer").hidden = parLangue;
  $("jouer").onclick = () => ouvrirQuiz(avecMots[0] ?? codes[0]);
  $("jeu").replaceChildren(
    $("jouer"),
    ...(parLangue ? avecMots : []).map((langue) => {
      const bouton = document.createElement("button");
      bouton.type = "button";
      bouton.textContent = `Jouer en ${LANGUES[langue].nom.toLowerCase()}`;
      bouton.addEventListener("click", () => ouvrirQuiz(langue));
      return bouton;
    }),
  );
}

$("reviser").addEventListener("click", montrerCarte);
$("montrer").addEventListener("click", () => {
  $("montrer").hidden = true;
  $("carte-traduction").textContent = aReviser[0].traduction;
  $("carte-traduction").hidden = false;
  $("reponses").hidden = false;
});
$("savais").addEventListener("click", () => repondre(true));
$("savais-pas").addEventListener("click", () => repondre(false));

$("acces").addEventListener("submit", async (evenement) => {
  evenement.preventDefault();
  $("valider").disabled = true;
  const resultat = await chrome.runtime.sendMessage({
    action: mode,
    email: $("email").value,
    motDePasse: $("mot-de-passe").value,
  });
  $("valider").disabled = false;
  if (!resultat.ok) return afficherErreurs(resultat);
  $("acces").reset();
  changerDeSession();
  if (mode === "inscription") await chrome.runtime.openOptionsPage();
  await actualiser();
});

$("basculer").addEventListener("click", () =>
  choisirMode(mode === "connexion" ? "inscription" : "connexion"),
);
$("regler").addEventListener("click", () => chrome.runtime.openOptionsPage());
$("ouvrir-tableau").addEventListener("click", () =>
  chrome.tabs.create({ url: chrome.runtime.getURL("tableau/tableau.html") }),
);
$("apprendre").addEventListener("click", apprendrePage);
$("a-mon-niveau").addEventListener("click", reecrire);
$("reessayer").addEventListener("click", () => aReessayer());
$("deconnexion").addEventListener("click", async () => {
  const resultat = await chrome.runtime.sendMessage({ action: "deconnexion" });
  if (!resultat.ok && resultat.code !== 401) return afficherErreurs(resultat);
  changerDeSession();
  choisirMode("connexion");
  await actualiser();
});

choisirMode("connexion");
actualiser();
