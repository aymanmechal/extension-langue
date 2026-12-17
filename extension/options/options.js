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
  return element(
    "fieldset",
    {},
    element("legend", { textContent: langue.nom }),
    element("div", { className: "niveaux" }, ...niveaux),
    element("p", { className: "discret" }, "Tu ne connais pas ton niveau ? Fais un test gratuit : ", ...tests),
    zoneDeTest(code),
  );
}

// --- Test de vocabulaire (F08) ---

function zoneDeTest(code) {
  const zoneTest = element("div", { className: "test" });
  const lancer = element("button", { type: "button", textContent: "Faire le test (2 minutes)" });
  lancer.addEventListener("click", () => commencerTest(code, zoneTest));
  zoneTest.append(element("p", { className: "discret" }, "Ou fais notre test de vocabulaire, sans quitter l'extension. "), lancer);
  return zoneTest;
}

function erreurDeTest(zoneTest, resultat) {
  if (resultat.code === 401) return actualiser();
  annoncer(resultat.detail, true);
}

async function commencerTest(code, zoneTest) {
  const resultat = await chrome.runtime.sendMessage({ action: "testVocabulaire", langue: code });
  if (!resultat.ok) return erreurDeTest(zoneTest, resultat);
  annoncer("");
  const cases = resultat.donnees.mots.map((mot) =>
    element("label", { lang: code }, element("input", { type: "checkbox", value: mot }), mot),
  );
  const voir = element("button", { type: "button", className: "principal", textContent: "Voir mon niveau" });
  const annuler = element("button", { type: "button", className: "lien", textContent: "Annuler" });
  annuler.addEventListener("click", () => zoneTest.replaceWith(zoneDeTest(code)));
  voir.addEventListener("click", async () => {
    const connus = [...zoneTest.querySelectorAll("input:checked")].map((c) => c.value);
    voir.disabled = true;
    const proposition = await chrome.runtime.sendMessage({ action: "proposerNiveau", langue: code, connus });
    voir.disabled = false;
    if (!proposition.ok) return erreurDeTest(zoneTest, proposition);
    montrerProposition(code, zoneTest, proposition.donnees);
  });
  zoneTest.replaceChildren(
    element("p", {}, "Coche les mots dont tu connais le sens. Certains sont inventés : ne coche que ceux dont tu es sûr."),
    element("div", { className: "mots" }, ...cases),
    voir,
    annuler,
  );
  zoneTest.querySelector("input")?.focus();
}

function montrerProposition(code, zoneTest, { niveau, mots_inventes }) {
  const s = mots_inventes > 1 ? "s" : "";
  const avertissement = mots_inventes
    ? ` Tu as coché ${mots_inventes} mot${s} inventé${s} : l'estimation en tient compte.`
    : "";
  const choisir = element("button", { type: "button", className: "principal", textContent: "Choisir ce niveau" });
  const garder = element("button", { type: "button", textContent: "Garder mon niveau" });
  garder.addEventListener("click", () => zoneTest.replaceWith(zoneDeTest(code)));
  choisir.addEventListener("click", async () => {
    choisir.disabled = true;
    const resultat = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue: code, niveau });
    await actualiser();
    if (resultat.ok) annoncer(`${LANGUES[code].nom} : niveau ${niveau} enregistré.`);
    else if (resultat.code !== 401) annoncer(resultat.detail, true);
  });
  zoneTest.replaceChildren(
    element(
      "p",
      { className: "proposition" },
      `Niveau estimé : ${niveau} (${NIVEAUX[niveau]}). C'est une estimation, d'après ton vocabulaire seulement.${avertissement}`,
    ),
    element("div", { className: "actions" }, choisir, garder),
  );
  choisir.focus();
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
  if (target.type !== "radio") return; // Une case du test de vocabulaire n'enregistre rien.
  const { name: langue, value: niveau } = target;
  const resultat = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue, niveau });
  if (resultat.ok) return annoncer(`${LANGUES[langue].nom} : niveau ${niveau} enregistré.`);
  // Revenir au niveau réellement enregistré, puis expliquer l'échec.
  await actualiser();
  if (resultat.code !== 401) annoncer(resultat.detail, true);
});
reessayer.addEventListener("click", actualiser);

actualiser();
