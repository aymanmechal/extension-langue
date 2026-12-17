import { LANGUES } from "../langues.js";

const $ = (id) => document.getElementById(id);
const CHAMPS = { email: "email", mot_de_passe: "mot-de-passe" };
let mode = "connexion";
let aReessayer = actualiser; // Ce que relance le bouton « Réessayer ».
let session = 0; // Change à chaque connexion ou déconnexion.
let aRevoir = []; // Mots à réviser aujourd'hui, le prochain en tête.

// Les mots ajoutés et révisés appartiennent au compte connecté : ils disparaissent avec lui.
function changerDeSession() {
  session += 1;
  $("etat").textContent = "";
  $("ajoutes").replaceChildren();
  $("ajoutes").hidden = true;
  aRevoir = [];
  montrerCarte();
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

  $("niveaux").replaceChildren(
    ...Object.entries(LANGUES).flatMap(([code, { nom }]) =>
      ligne(nom, resultat.donnees[code] ?? "À choisir"),
    ),
  );
  await chargerRevisions();
}

// --- Révision (F06) ---

async function chargerRevisions() {
  const demandeur = session;
  const resultat = await chrome.runtime.sendMessage({ action: "revisions" });
  if (demandeur !== session) return; // Réponse destinée au compte précédent.
  aRevoir = resultat.ok ? resultat.donnees : [];
  if ($("revision").hidden) montrerCompte();
  if (!resultat.ok && resultat.code !== 401) $("a-reviser").textContent = resultat.detail;
}

function montrerCompte() {
  const n = aRevoir.length;
  const s = n > 1 ? "s" : "";
  $("a-reviser").textContent = n ? `${n} mot${s} à réviser aujourd'hui.` : "Aucun mot à réviser aujourd'hui.";
  $("reviser").hidden = !n || !$("revision").hidden;
}

// Montre le prochain mot, sans sa traduction. Sans mot, range la carte.
function montrerCarte() {
  const [mot] = aRevoir;
  $("revision-mot").textContent = mot?.mot ?? "";
  $("revision-mot").lang = mot?.langue ?? "";
  $("revision-phrase").textContent = mot?.phrase ?? "";
  // Vide, et pas seulement cachée : la réponse ne doit pas être lisible avant d'être demandée.
  $("revision-traduction").textContent = "";
  $("voir").hidden = false;
  $("choix").hidden = true;
  $("revision").hidden = !mot;
  montrerCompte();
  if (mot) $("voir").focus();
}

function voirLaReponse() {
  $("revision-traduction").textContent = aRevoir[0].traduction;
  $("voir").hidden = true;
  $("choix").hidden = false;
  $("savais").focus();
}

async function repondre(reussie) {
  const demandeur = session;
  const [mot] = aRevoir;
  $("savais").disabled = $("savais-pas").disabled = true;
  const resultat = await chrome.runtime.sendMessage({ action: "reviser", motId: mot.mot_id, reussie });
  $("savais").disabled = $("savais-pas").disabled = false;
  if (demandeur !== session) return;
  if (resultat.code === 401) return actualiser();
  // 404 : le mot a déjà été révisé ailleurs, ou retiré. Il n'y a rien à refaire.
  if (!resultat.ok && resultat.code !== 404) {
    $("message").textContent = resultat.detail;
    return;
  }
  $("message").textContent = "";
  aRevoir.shift();
  montrerCarte();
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
  const demandeur = session;
  const resultat = await chrome.runtime.sendMessage({ action: "apprendrePage", onglet: onglet.id });
  $("apprendre").disabled = false;
  if (demandeur !== session) return; // Réponse destinée au compte précédent.

  $("etat").textContent = resultat.ok ? resumer(resultat.donnees) : "";
  if (resultat.ok) {
    const { ajoutes } = resultat.donnees;
    $("ajoutes").replaceChildren(...ajoutes.flatMap((a) => ligne(a.mot, a.traduction)));
    $("ajoutes").hidden = !ajoutes.length;
    if ($("revision").hidden) await chargerRevisions(); // Les mots ajoutés sont dus aujourd'hui.
    return;
  }
  if (resultat.code === 401) return actualiser();
  $("message").textContent = resultat.detail;
  // Réessayer ne sert que si l'API ou Claude n'a pas répondu correctement.
  aReessayer = apprendrePage;
  $("reessayer").hidden = resultat.code === 409 || resultat.code === 422;
}

async function aMonNiveau() {
  const [onglet] = await chrome.tabs.query({ active: true, currentWindow: true });
  $("niveau").disabled = $("apprendre").disabled = true;
  $("reessayer").hidden = true;
  $("message").textContent = "";
  $("etat").textContent = "Réécriture en cours, jusqu'à 30 secondes…";
  const demandeur = session;
  const resultat = await chrome.runtime.sendMessage({ action: "reecrire", onglet: onglet.id });
  $("niveau").disabled = $("apprendre").disabled = false;
  if (demandeur !== session) return; // Réponse destinée au compte précédent.

  $("etat").textContent = resultat.ok ? "L'article réécrit est affiché sur la page." : "";
  if (resultat.ok) return;
  if (resultat.code === 401) return actualiser();
  $("message").textContent = resultat.detail;
  aReessayer = aMonNiveau;
  $("reessayer").hidden = [409, 413, 422].includes(resultat.code);
}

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
$("apprendre").addEventListener("click", apprendrePage);
$("niveau").addEventListener("click", aMonNiveau);
$("reviser").addEventListener("click", montrerCarte);
$("voir").addEventListener("click", voirLaReponse);
$("savais").addEventListener("click", () => repondre(true));
$("savais-pas").addEventListener("click", () => repondre(false));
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
