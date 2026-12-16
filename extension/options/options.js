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
  const { name: langue, value: niveau } = target;
  const resultat = await chrome.runtime.sendMessage({ action: "choisirNiveau", langue, niveau });
  if (resultat.ok) return annoncer(`${LANGUES[langue].nom} : niveau ${niveau} enregistré.`);
  // Revenir au niveau réellement enregistré, puis expliquer l'échec.
  await actualiser();
  if (resultat.code !== 401) annoncer(resultat.detail, true);
});
reessayer.addEventListener("click", actualiser);

actualiser();
