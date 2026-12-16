import { LANGUES } from "../langues.js";

const $ = (id) => document.getElementById(id);
const CHAMPS = { email: "email", mot_de_passe: "mot-de-passe" };
let mode = "connexion";
let aReessayer = actualiser; // Ce que relance le bouton « Réessayer ».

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

  await chargerRevisions();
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

async function apprendrePage() {
  const [onglet] = await chrome.tabs.query({ active: true, currentWindow: true });
  $("apprendre").disabled = true;
  $("reessayer").hidden = true;
  $("message").textContent = "";
  $("ajoutes").hidden = true;
  $("etat").textContent = "Ajout des mots en cours…";
  const resultat = await chrome.runtime.sendMessage({ action: "apprendrePage", onglet: onglet.id });
  $("apprendre").disabled = false;

  $("etat").textContent = resultat.ok ? resumer(resultat.donnees) : "";
  if (resultat.ok) {
    const { ajoutes } = resultat.donnees;
    $("ajoutes").replaceChildren(...ajoutes.flatMap((a) => ligne(a.mot, a.traduction)));
    $("ajoutes").hidden = !ajoutes.length;
    return;
  }
  if (resultat.code === 401) return actualiser();
  $("message").textContent = resultat.detail;
  // Réessayer ne sert que si l'API ou Claude n'a pas répondu correctement.
  aReessayer = apprendrePage;
  $("reessayer").hidden = resultat.code === 409 || resultat.code === 422;
}

async function lireAMonNiveau() {
  const [onglet] = await chrome.tabs.query({ active: true, currentWindow: true });
  $("a-mon-niveau").disabled = true;
  $("reessayer").hidden = true;
  $("message").textContent = "";
  $("etat").textContent = "Réécriture en cours…";
  const resultat = await chrome.runtime.sendMessage({ action: "aMonNiveau", onglet: onglet.id });
  $("a-mon-niveau").disabled = false;
  $("etat").textContent = "";
  if (resultat.ok) return; // La vue de lecture s'est ouverte dans un nouvel onglet.
  if (resultat.code === 401) return actualiser();
  $("message").textContent = resultat.detail;
  aReessayer = lireAMonNiveau;
  $("reessayer").hidden = resultat.code === 409 || resultat.code === 422;
}

$("a-mon-niveau").addEventListener("click", lireAMonNiveau);

let aReviser = []; // Mots du jour restants, le premier est sur la carte.

async function chargerRevisions() {
  const resultat = await chrome.runtime.sendMessage({ action: "revisions" });
  aReviser = resultat.ok ? resultat.donnees : [];
  $("carte").hidden = true;
  afficherRevisions();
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
    return;
  }
  aReviser.shift();
  if (aReviser.length) montrerCarte();
  else afficherRevisions();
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
  if (mode === "inscription") await chrome.runtime.openOptionsPage();
  await actualiser();
});

$("basculer").addEventListener("click", () =>
  choisirMode(mode === "connexion" ? "inscription" : "connexion"),
);
$("regler").addEventListener("click", () => chrome.runtime.openOptionsPage());
$("apprendre").addEventListener("click", apprendrePage);
$("reessayer").addEventListener("click", () => aReessayer());
$("deconnexion").addEventListener("click", async () => {
  const resultat = await chrome.runtime.sendMessage({ action: "deconnexion" });
  if (!resultat.ok && resultat.code !== 401) return afficherErreurs(resultat);
  choisirMode("connexion");
  await actualiser();
});

choisirMode("connexion");
actualiser();
