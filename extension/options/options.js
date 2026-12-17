import { afficherBudget } from "../budget.js";
import { LANGUES, NIVEAUX } from "../langues.js";

const message = document.getElementById("message");
const reessayer = document.getElementById("reessayer");
const zone = document.getElementById("langues");

function element(balise, proprietes = {}, ...enfants) {
  const noeud = Object.assign(document.createElement(balise), proprietes);
  noeud.append(...enfants);
  return noeud;
}

function annoncer(texte, erreur = false) {
  message.textContent = texte;
  message.classList.toggle("erreur", erreur);
}

function choixDeNiveau(code, langue, actuel) {
  const niveaux = Object.entries(NIVEAUX).map(([niveau, description]) =>
    element(
      "label",
      {},
      element("input", { type: "radio", name: code, value: niveau, checked: niveau === actuel }),
      element("strong", { textContent: niveau }),
      element("span", { textContent: description }),
    ),
  );
  const tests = langue.tests.flatMap(({ nom, url }, i) => [
    i ? ", " : "",
    element("a", { href: url, target: "_blank", rel: "noreferrer", textContent: nom }),
  ]);
  const panneau = element("div", { className: "test" });
  panneau.setAttribute("aria-live", "polite");
  const lancer = bouton("Faire le test de vocabulaire", () => lancerTest(code, panneau, lancer));
  return element(
    "fieldset",
    {},
    element("legend", { textContent: langue.nom }),
    element("div", { className: "niveaux" }, ...niveaux),
    element(
      "div",
      { className: "aide" },
      element("p", { className: "discret" }, "Tu ne connais pas ton niveau ? Fais notre test de deux minutes, ou un test gratuit : ", ...tests, "."),
      lancer,
    ),
    panneau,
  );
}

function bouton(texte, action, classe = "") {
  const b = element("button", { type: "button", className: classe, textContent: texte });
  b.addEventListener("click", action);
  return b;
}

function signalerEchec(resultat) {
  if (resultat.code === 401) annoncer("Connecte-toi en cliquant sur l'icône de l'extension, puis réessaie.");
  else annoncer(resultat.detail, true);
}

// Test de vocabulaire (F08). L'API choisit les mots et calcule le niveau ; rien n'est enregistré
// tant que l'utilisateur n'a pas cliqué sur « Choisir ».
async function lancerTest(code, panneau, lancer) {
  lancer.disabled = true;
  const resultat = await chrome.runtime.sendMessage({ action: "testVocabulaire", langue: code });
  lancer.disabled = false;
  if (!resultat.ok) return signalerEchec(resultat);

  const fermer = () => {
    panneau.replaceChildren();
    lancer.hidden = false;
    lancer.focus();
  };
  const cases = resultat.donnees.mots.map((mot) =>
    element("label", {}, element("input", { type: "checkbox", value: mot }), element("span", { textContent: mot })),
  );
  const voir = bouton("Voir mon niveau", () => estimer(code, panneau, voir, fermer), "principal");
  lancer.hidden = true;
  panneau.replaceChildren(
    element("p", {}, "Coche les mots dont tu connais le sens. Certains sont inventés : ne coche que ceux que tu connais vraiment."),
    element("div", { className: "mots", lang: code }, ...cases),
    element("div", { className: "actions" }, voir, bouton("Annuler", fermer)),
  );
  panneau.querySelector("input").focus();
}

async function estimer(code, panneau, voir, fermer) {
  const coches = [...panneau.querySelectorAll("input:checked")].map((c) => c.value);
  voir.disabled = true;
  const resultat = await chrome.runtime.sendMessage({ action: "estimerNiveau", langue: code, coches });
  voir.disabled = false;
  if (!resultat.ok) return signalerEchec(resultat);

  const { niveau, inventes_coches: inventes } = resultat.donnees;
  const s = inventes > 1 ? "s" : "";
  const choisir = bouton(`Choisir ${niveau}`, () => enregistrer(code, niveau), "principal");
  panneau.replaceChildren(
    element("p", { className: "resultat" }, element("strong", { textContent: `Niveau estimé : ${niveau}` }), ` · ${NIVEAUX[niveau]}`),
    element("p", { className: "discret" }, "C'est une estimation, à partir de mots courants. Tu peux changer de niveau à tout moment."),
    inventes ? element("p", { className: "attention" }, `Tu as coché ${inventes} mot${s} inventé${s} : l'estimation en tient compte.`) : "",
    element("div", { className: "actions" }, choisir, bouton("Garder mon niveau", fermer)),
  );
  choisir.focus();
}

async function enregistrer(langue, niveau) {
  const resultat = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue, niveau });
  if (!resultat.ok) return signalerEchec(resultat);
  await actualiser();
  annoncer(`${LANGUES[langue].nom} : niveau ${niveau} enregistré.`);
}

async function actualiser() {
  const resultat = await chrome.runtime.sendMessage({ action: "niveaux" });
  zone.replaceChildren();
  reessayer.hidden = resultat.ok;
  if (resultat.ok) {
    annoncer("");
    for (const [code, langue] of Object.entries(LANGUES)) {
      zone.append(choixDeNiveau(code, langue, resultat.donnees[code]));
    }
  } else if (resultat.code === 401) {
    annoncer("Connecte-toi en cliquant sur l'icône de l'extension, puis réessaie.");
  } else {
    annoncer(resultat.detail, true);
  }
}

zone.addEventListener("change", async ({ target }) => {
  if (target.type !== "radio") return; // Les cases du test ne changent pas le niveau.
  const { name: langue, value: niveau } = target;
  const resultat = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue, niveau });
  if (resultat.ok) return annoncer(`${LANGUES[langue].nom} : niveau ${niveau} enregistré.`);
  // Revenir au niveau réellement enregistré, puis expliquer l'échec.
  await actualiser();
  if (resultat.code !== 401) annoncer(resultat.detail, true);
});
reessayer.addEventListener("click", actualiser);

// Clé et budget Claude (F10). La clé saisie part une fois vers l'API, puis le champ est vidé.
const $ = (id) => document.getElementById(id);

function afficherCompte(compte) {
  afficherBudget($("budget"), $("budget-barre"), compte);
  $("cle-etat").textContent = compte.cle_perso
    ? `Clé enregistrée, se termine par …${compte.fin_cle}`
    : "Aucune clé : la clé du serveur est utilisée.";
  $("cle-supprimer").hidden = !compte.cle_perso;
  if (compte.budget_usd != null) $("budget-champ").value = compte.budget_usd;
}

async function claude(message, erreur) {
  erreur.textContent = "";
  const resultat = await chrome.runtime.sendMessage(message);
  if (resultat.ok) afficherCompte(resultat.donnees);
  else if (resultat.code === 401) erreur.textContent = "Connecte-toi en cliquant sur l'icône de l'extension, puis réessaie.";
  else erreur.textContent = resultat.detail;
  return resultat.ok;
}

$("cle-enregistrer").addEventListener("click", async () => {
  const cle = $("cle-champ").value.trim();
  if (await claude({ action: "cleClaude", cle }, $("cle-erreur"))) $("cle-champ").value = "";
});
$("cle-supprimer").addEventListener("click", () => claude({ action: "supprimerCleClaude" }, $("cle-erreur")));
$("budget-enregistrer").addEventListener("click", () => {
  const champ = $("budget-champ");
  const valeur = champ.value.trim();
  if (!champ.checkValidity()) {
    $("budget-erreur").textContent = "Le budget doit être un nombre de dollars, de 0,01 à 10 000.";
    return;
  }
  claude({ action: "budgetClaude", budget: valeur === "" ? null : Number(valeur) }, $("budget-erreur"));
});

actualiser();
chrome.runtime.sendMessage({ action: "compteClaude" }).then((r) => r.ok && afficherCompte(r.donnees));
