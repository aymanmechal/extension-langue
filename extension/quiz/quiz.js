// Quiz de F09 : une partie préparée par l'API, jouée ici, puis renvoyée en une fois.

import { LANGUES } from "../langues.js";

const $ = (id) => document.getElementById(id);
const langue = new URLSearchParams(location.search).get("langue");
const CONSIGNES = {
  traduction: "Quelle est la traduction ?",
  mot: "Quel est le mot ?",
  ecoute: "Écoute : quelle est la traduction ?",
};

let partie; // { questions, bareme, meilleur_score } reçu de l'API.
let numero = 0;
let score = 0;
let serie = 0;
let reponses = []; // { mot_id, reussie }, dans l'ordre joué.

const points = (n) => `${n} point${n > 1 ? "s" : ""}`;

// Synthèse vocale du navigateur : rien à installer, la voix dépend du système.
function dire(texte) {
  speechSynthesis.cancel();
  const enonce = new SpeechSynthesisUtterance(texte);
  enonce.lang = LANGUES[langue].voix;
  speechSynthesis.speak(enonce);
}

function erreur(detail, relancer) {
  $("message").textContent = detail;
  $("reessayer").hidden = !relancer;
  $("reessayer").onclick = relancer;
}

async function commencer() {
  erreur("");
  $("fin").hidden = true;
  const resultat = await chrome.runtime.sendMessage({ action: "quiz", langue });
  if (!resultat.ok) {
    if (resultat.code === 401) return erreur("Connecte-toi depuis le popup pour jouer.");
    // 409 : pas assez de mots, réessayer ne changerait rien.
    return erreur(resultat.detail, resultat.code === 409 ? null : commencer);
  }
  partie = resultat.donnees;
  numero = score = serie = 0;
  reponses = [];
  $("jeu").hidden = false;
  afficherQuestion();
}

function afficherTableau() {
  const total = partie.questions.length;
  $("avancement").textContent = `Question ${Math.min(numero + 1, total)} sur ${total}`;
  $("barre").style.width = `${(reponses.length / total) * 100}%`;
  $("score").textContent = points(score);
  $("serie").textContent = `Série : ${serie}`;
  $("serie").classList.toggle("chaude", serie >= 2);
}

function afficherQuestion() {
  const q = partie.questions[numero];
  // Ces textes viennent de pages web et de Claude : textContent seulement.
  $("consigne").textContent = CONSIGNES[q.type];
  $("invite").textContent = q.type === "mot" ? q.traduction : q.lemme;
  $("invite").lang = q.type === "mot" ? "fr" : langue;
  $("invite").hidden = q.type === "ecoute";
  $("phrase").textContent = q.phrase ?? "";
  $("phrase").hidden = q.type !== "traduction";
  // Pour « mot », écouter donnerait la réponse : le bouton vient après.
  $("ecouter").hidden = q.type === "mot";
  $("retour").textContent = "";
  $("retour").className = "";
  $("suivant").hidden = true;
  $("choix").replaceChildren(
    ...q.choix.map((texte, i) => {
      const bouton = document.createElement("button");
      bouton.type = "button";
      bouton.textContent = texte;
      bouton.lang = q.type === "mot" ? langue : "fr";
      bouton.dataset.touche = String(i + 1);
      bouton.addEventListener("click", () => repondre(bouton));
      return bouton;
    }),
  );
  afficherTableau();
  if (q.type === "ecoute") dire(q.lemme);
  $("choix").firstElementChild.focus();
}

function repondre(choisi) {
  const q = partie.questions[numero];
  const reussie = choisi.textContent === q.reponse;
  let gagne = 0;
  if (reussie) {
    const { bonne, serie: parSerie, bonus_max } = partie.bareme;
    gagne = bonne + Math.min(serie * parSerie, bonus_max);
    serie += 1;
  } else {
    serie = 0;
  }
  score += gagne;
  reponses.push({ mot_id: q.mot_id, reussie });

  for (const bouton of $("choix").children) {
    bouton.disabled = true;
    if (bouton.textContent === q.reponse) bouton.classList.add("juste");
  }
  if (!reussie) choisi.classList.add("faux");
  $("retour").className = reussie ? "juste" : "faux";
  $("retour").textContent = reussie
    ? `Juste ! +${gagne}${serie >= 2 ? ` (série de ${serie})` : ""}`
    : `Raté. La bonne réponse : ${q.reponse}`;
  // La réponse donnée, on peut tout montrer : le mot, sa phrase et sa prononciation.
  $("invite").hidden = false;
  $("phrase").hidden = false;
  $("ecouter").hidden = false;
  afficherTableau();

  const dernier = numero === partie.questions.length - 1;
  $("suivant").textContent = dernier ? "Voir mon score" : "Suivant";
  $("suivant").hidden = false;
  $("suivant").focus();
}

async function suivant() {
  numero += 1;
  if (numero < partie.questions.length) return afficherQuestion();
  $("suivant").disabled = true;
  await terminer();
  $("suivant").disabled = false;
}

let envoiEnCours = false; // Une partie n'est envoyée qu'une fois à la fois : le POST n'est pas idempotent.

async function terminer() {
  if (envoiEnCours) return;
  envoiEnCours = true;
  erreur("");
  const resultat = await chrome.runtime.sendMessage({ action: "finirQuiz", langue, reponses });
  envoiEnCours = false;
  if (!resultat.ok) {
    if (resultat.code === 401) return erreur("Connecte-toi depuis le popup pour jouer.");
    return erreur(resultat.detail, resultat.code === 404 ? null : terminer);
  }
  const { score: final, meilleur_score, record } = resultat.donnees;
  $("jeu").hidden = true;
  $("score-final").textContent = points(final);
  $("record").textContent = record ? "Nouveau record !" : "";
  $("record").hidden = !record;
  $("meilleur").textContent = `Meilleur score : ${points(meilleur_score)}`;
  const rates = partie.questions.filter((_, i) => !reponses[i].reussie);
  $("rates").replaceChildren(
    ...rates.flatMap((q) => {
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = q.lemme;
      dt.lang = langue;
      dd.textContent = q.traduction;
      return [dt, dd];
    }),
  );
  if (!rates.length) {
    const dt = document.createElement("dt");
    dt.textContent = "Aucun, bravo !";
    $("rates").replaceChildren(dt);
  }
  $("fin").hidden = false;
  $("rejouer").focus();
}

$("ecouter").addEventListener("click", () => dire(partie.questions[numero].lemme));
$("suivant").addEventListener("click", suivant);
$("rejouer").addEventListener("click", commencer);
// Touches 1 à 4 pour répondre sans souris.
document.addEventListener("keydown", (evenement) => {
  const bouton = $("choix").querySelector(`[data-touche="${evenement.key}"]`);
  if (!$("jeu").hidden && bouton && !bouton.disabled) repondre(bouton);
});

if (!Object.hasOwn(LANGUES, langue)) {
  erreur("Cette langue n'est pas gérée.");
} else {
  $("langue").textContent = `Quiz · ${LANGUES[langue].nom}`;
  document.title = `Quiz · ${LANGUES[langue].nom}`;
  commencer();
}
