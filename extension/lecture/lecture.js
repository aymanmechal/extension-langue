// Vue de lecture de F07. Le texte vient de Claude : affiché avec textContent seulement.

const $ = (id) => document.getElementById(id);
const { lecture } = await chrome.storage.session.get("lecture");

if (lecture) {
  $("article").lang = lecture.langue;
  $("titre").textContent = lecture.titre;
  $("pourcentages").textContent =
    `Mots connus : ${lecture.connus_avant} % dans l'article, ${lecture.connus_apres} % ici.`;
  for (const texte of lecture.paragraphes) {
    const p = document.createElement("p");
    p.textContent = texte;
    $("article").append(p);
  }
} else {
  $("pourcentages").textContent = "Aucune réécriture à afficher.";
}

$("revenir").addEventListener("click", async () => {
  if (lecture) await chrome.tabs.update(lecture.onglet, { active: true }).catch(() => {});
  const onglet = await chrome.tabs.getCurrent();
  await chrome.tabs.remove(onglet.id);
});
