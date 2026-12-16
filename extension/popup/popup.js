import { LANGUES } from "../langues.js";

const $ = (id) => document.getElementById(id);
const CHAMPS = { email: "email", mot_de_passe: "mot-de-passe" };
let mode = "connexion";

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
  if (!resultat.ok) return;

  $("niveaux").replaceChildren(
    ...Object.entries(LANGUES).flatMap(([code, { nom }]) => {
      const terme = document.createElement("dt");
      const valeur = document.createElement("dd");
      terme.textContent = nom;
      valeur.textContent = resultat.donnees[code] ?? "À choisir";
      return [terme, valeur];
    }),
  );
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
  if (mode === "inscription") await chrome.runtime.openOptionsPage();
  await actualiser();
});

$("basculer").addEventListener("click", () =>
  choisirMode(mode === "connexion" ? "inscription" : "connexion"),
);
$("regler").addEventListener("click", () => chrome.runtime.openOptionsPage());
$("reessayer").addEventListener("click", actualiser);
$("deconnexion").addEventListener("click", async () => {
  const resultat = await chrome.runtime.sendMessage({ action: "deconnexion" });
  if (!resultat.ok && resultat.code !== 401) return afficherErreurs(resultat);
  choisirMode("connexion");
  await actualiser();
});

choisirMode("connexion");
actualiser();
