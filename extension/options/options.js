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

// F08 : test de vocabulaire. Les mots viennent de l'API : affichés avec textContent.
function zoneDeTest(langue) {
  const zoneTest = element("div", { className: "test" });
  const lancer = element("button", { type: "button", textContent: "Faire le test" });
  const fermer = () => zoneTest.replaceChildren(lancer);

  lancer.addEventListener("click", async () => {
    const resultat = await chrome.runtime.sendMessage({ action: "testVocabulaire", langue });
    if (!resultat.ok) return annoncer(resultat.detail, true);
    const cases = resultat.donnees.mots.map((mot) =>
      element("label", { lang: langue }, element("input", { type: "checkbox", value: mot }), mot),
    );
    const voir = element("button", { type: "button", textContent: "Voir mon niveau" });
    voir.addEventListener("click", () => proposer(langue, zoneTest, fermer));
    zoneTest.replaceChildren(
      element("p", {}, "Coche les mots dont tu connais le sens. Certains sont inventés."),
      element("div", { className: "mots-du-test" }, ...cases),
      voir,
    );
  });
  fermer();
  return zoneTest;
}

async function proposer(langue, zoneTest, fermer) {
  const connus = [...zoneTest.querySelectorAll("input:checked")].map((c) => c.value);
  const resultat = await chrome.runtime.sendMessage({ action: "estimerNiveau", langue, connus });
  if (!resultat.ok) return annoncer(resultat.detail, true);
  const { niveau } = resultat.donnees;
  const choisir = element("button", { type: "button", className: "principal", textContent: "Choisir ce niveau" });
  const garder = element("button", { type: "button", textContent: "Garder mon niveau" });
  choisir.addEventListener("click", async () => {
    const choix = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue, niveau });
    await actualiser();
    annoncer(choix.ok ? `${LANGUES[langue].nom} : niveau ${niveau} enregistré.` : choix.detail, !choix.ok);
  });
  garder.addEventListener("click", fermer);
  zoneTest.replaceChildren(
    element("p", {}, `Niveau estimé : ${niveau}. C'est une estimation, à ajuster si besoin.`),
    choisir,
    garder,
  );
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

actualiser();
