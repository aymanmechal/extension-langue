// Vue de lecture de F07 : affiche une réécriture préparée par le service worker.

const $ = (id) => document.getElementById(id);

$("revenir").addEventListener("click", async () => {
  // L'onglet a été ouvert depuis l'article : le fermer y ramène.
  const onglet = await chrome.tabs.getCurrent();
  chrome.tabs.remove(onglet.id);
});

const cle = `lecture-${new URLSearchParams(location.search).get("id")}`;
const { [cle]: lecture } = await chrome.storage.session.get(cle);

if (!lecture) {
  $("message").textContent =
    "Cette réécriture n'est plus disponible. Relance « À mon niveau » depuis l'article.";
} else {
  // Ce texte vient de la page et de Claude : textContent seulement.
  const titre = lecture.titre.trim() || "Article";
  $("titre").textContent = titre;
  document.title = `${titre} · À mon niveau`;
  for (const [moment, part] of [["avant", lecture.connus_avant], ["apres", lecture.connus_apres]]) {
    $(moment).textContent = `${part}\u202f%`;
    $(`barre-${moment}`).style.width = `${part}%`;
  }
  $("texte").lang = lecture.langue;
  $("texte").replaceChildren(
    ...lecture.paragraphes.map((texte) => {
      const p = document.createElement("p");
      p.textContent = texte;
      return p;
    }),
  );
  $("lecture").hidden = false;
}
