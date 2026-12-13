/* Routeur, navigation, état d'Ollama */
const ROUTES = {
  "/": pageHome, "/chat": pageChat, "/reco": pageReco, "/catalogue": pageCatalogue, "/auteur": pageAuteur,
  "/questions": pageQuestions, "/resume": pageResume, "/passage": pagePassage, "/traduction": pageTraduction, "/quiz": pageQuiz,
  "/biblio": pageBiblio, "/profil": pageProfil, "/conseils": pageConseils, "/detective": pageDetective, "/rappels": pageRappels, "/lire-pdf": pageLirePdf,
  "/kids": pageKidsHome, "/kids/livres": pageKidsLivres, "/kids/questions": pageKidsQuestions, "/kids/resume": pageKidsResume, "/kids/quiz": pageKidsQuiz,
  "/kids/perso": pageKidsPerso, "/kids/reco": pageKidsReco, "/kids/vocab": pageKidsVocab, "/kids/mots": pageKidsMots, "/kids/bibliotheque": pageKidsBibliotheque, "/kids/progres": pageKidsProgres,
  "/kids/espace": pageKidsEspace, "/kids/compagnon": pageKidsCompagnon, "/kids/pdf": pageKidsPdf,
  "/profiles": pageProfilsAdultes,
};
const NAV = [
  [null, [["home", "Accueil", "/"], ["chat", "Discuter", "/chat"]]],
  ["Découvrir", [["compass", "Recommandations", "/reco"], ["book", "Catalogue", "/catalogue"], ["user", "Auteurs", "/auteur"]]],
  ["Apprendre", [["chat", "Questions sur un livre", "/questions"], ["file", "Résumés", "/resume"], ["quote", "Passages difficiles", "/passage"], ["lang", "Traduction", "/traduction"], ["quiz", "Quiz littéraires", "/quiz"]]],
  ["Ma bibliothèque", [
  ["library", "Mes livres", "/biblio"],
  ["book-open", "Lire mes PDF", "/lire-pdf"]
]],
  ["Mon espace", [["user", "Profil de lecteur", "/profil"], ["bulb", "Conseils de lecture", "/conseils"], ["eye", "Détective littéraire", "/detective"], ["bell", "Rappels quotidiens", "/rappels"]]],
];

function buildShell() {
  $("#side").innerHTML = `<a class="brand" href="#/">${Art.logo(38)}<span>BookMate <em>AI</em></span></a>
    <nav>${NAV.map(([g, items]) => `${g ? `<p class="nav-g">${g}</p>` : ""}${items.map(([i, t, h]) => `<a class="nav-i" data-p="${h}" href="#${h}">${ico(i, 19)}<span>${t}</span></a>`).join("")}`).join("")}</nav>
    <a class="side-kids" href="#/kids"><span>${Art.mascot("happy", 52)}</span><b>Kids Mode</b><small>L'univers des petits lecteurs</small></a>
    <div id="status" class="status" title="État d'Ollama"><i></i><span>Vérification…</span></div>`;
  $(".brand-s").innerHTML = Art.logo(28) + "<span>BookMate AI</span>";
  $("#kidsbar").innerHTML = `<a class="kb-brand" href="#/kids"><span class="kb-m">${Art.mascot("happy", 46)}</span><span>BookMate Kids</span></a><div class="kb-act"><a class="btn kidbtn sm" href="#/kids">Accueil</a><a class="btn white sm" href="#/">Espace grands</a></div>`;
  $("#kdeco").innerHTML = `<span class="d cloud c1">${Art.cloud(130)}</span><span class="d cloud c2">${Art.cloud(90)}</span><span class="d cloud c3">${Art.cloud(110)}</span><span class="d rb">${Art.rainbow(170)}</span>` +
    [[8, 18], [22, 62], [38, 12], [58, 70], [76, 20], [90, 54], [48, 40], [14, 84]].map(([x, y], i) => `<svg class="d st s${i % 3}" style="left:${x}%;top:${y}%;animation-delay:${i * .6}s" width="${14 + (i % 3) * 6}" height="${14 + (i % 3) * 6}" viewBox="-12 -12 24 24"><path d="M0-10 2.6-2.6 10 0 2.6 2.6 0 10-2.6 2.6-10 0-2.6-2.6z" fill="${["#FFC94D", "#FF9EBB", "#8CCBF5"][i % 3]}"/></svg>`).join("");
  $("#burger").onclick = () => document.body.classList.toggle("nav-open");
  $("#scrim").onclick = () => document.body.classList.remove("nav-open");
}

async function refreshStatus() {
  const s = $("#status"); if (!s) return;
  try {
    const h = await api("/api/health"), lab = $("span", s);
    s.className = "status " + (!h.ollama ? "bad" : h.model_ok ? "ok" : "warn");
    lab.textContent = !h.ollama ? "Ollama injoignable" : h.model_ok ? `Ollama prêt · ${h.model}` : `Modèle ${h.model} introuvable`;
  } catch { s.className = "status bad"; $("span", s).textContent = "Serveur injoignable"; }
}

/* Barre Kids : « Mon espace » et « Changer de profil » apparaissent quand un enfant est connecté */
function refreshKidsBar() {
  const box = $("#kidsbar .kb-act"); if (!box) return;
  $$(".kb-extra", box).forEach(x => x.remove());
  if (!kidToken()) return;
  box.firstElementChild.insertAdjacentHTML("afterend", `<a class="btn kidbtn sm kb-extra" href="#/kids/espace">Mon espace</a><button class="btn ghost sm kb-extra" id="kb-switch" type="button">Changer de profil</button>`);
  $("#kb-switch", box).onclick = () => { KS.clear(); if (location.hash === "#/kids") render(); else location.hash = "/kids"; };
}


let tok = 0;

async function render() {
  const raw = location.hash.slice(1) || "/";
  let [path, qs] = raw.split("?");
  const params = Object.fromEntries(new URLSearchParams(qs || ""));

  App.cleanups.splice(0).forEach(f => {
    try { f(); } catch {}
  });

  const kids = path.startsWith("/kids");
  const mine = ++tok;
  const view = $("#view");

  // Quitter Kids ferme la session enfant
  if (!kids && kidToken()) KS.clear();

  // Vérifier la session adulte
  const adultToken = localStorage.getItem("bm_adult_token");

  if (!kids && path !== "/profiles" && !adultToken) {
    location.hash = "#/profiles";
    return;
  }

  document.body.dataset.mode = kids ? "kids" : "adult";
  document.body.classList.remove("nav-open");

  $$(".nav-i").forEach(a =>
    a.classList.toggle("on", a.dataset.p === path)
  );

  view.className = "enter";
  view.replaceChildren();
  view.dataset.page = path;

  if (kids) refreshKidsBar();

  try {
    await (
      kids && !kidToken()
        ? pageKidsLogin
        : ROUTES[path] || pageHome
    )(view, params);
  } catch (e) {
    if (mine === tok) {
      view.replaceChildren(errorCard(e.message || String(e), kids));
    }
  }

  if (mine === tok) scrollTo({ top: 0 });
}


(async function init() {
  buildShell();
  try { App.data = await api("/api/data"); }
  catch { $("#view").innerHTML = `<div class="card result error"><strong>Le serveur BookMate ne répond pas.</strong><p>Lance <code>python server.py</code> dans le dossier du projet.</p></div>`; return; }
  $("#dl-titres").innerHTML = [...new Set(allBooks().map(b => b.titre))].map(t => `<option value="${esc(t)}">`).join("");
  addEventListener("hashchange", render);
  refreshStatus(); setInterval(refreshStatus, 30000);
  location.hash = "#/profiles";
  render();
})();
