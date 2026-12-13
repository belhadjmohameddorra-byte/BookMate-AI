/* Kids Mode : mêmes vraies fonctions (…_kids de bookmate.py), autre univers */
const Kid = {
  name: () => localStorage.getItem("bm_kid_name") || "",
  setName: n => { try { localStorage.setItem("bm_kid_name", n.trim().slice(0, 20)); } catch {} },
};
const KMOODS = { aventure: "aventure", conte: "conte", fantaisie: "fantaisie", animaux: "animaux" };

const BADGES = [
  { id: "q1", e: "⭐", t: "Premier quiz", d: "Tu as fait ton premier quiz.", ok: p => p.quiz.length >= 1 },
  { id: "perfect", e: "🏆", t: "Sans faute", d: "Un quiz avec toutes les bonnes réponses.", ok: p => p.quiz.some(q => q.total > 0 && q.score === q.total) },
  { id: "q5", e: "🎯", t: "Champion des quiz", d: "5 quiz terminés.", ok: p => p.quiz.length >= 5 },
  { id: "perso", e: "🎭", t: "Mon personnage", d: "Tu as trouvé ton personnage mystère.", ok: p => p.personnages.length >= 1 },
  { id: "mots", e: "🌍", t: "Petit polyglotte", d: "3 mots appris.", ok: p => p.vocabulaire.length >= 3 },
  { id: "explo", e: "📚", t: "Grand curieux", d: "3 histoires explorées.", ok: p => storiesDone(p).size >= 3 },
];
const storiesDone = p => new Set([...p.quiz.map(q => q.livre), ...p.personnages.map(x => x.livre)].filter(Boolean));
const normProg = p => ({ quiz: [], personnages: [], vocabulaire: [], livres_termines: [], ...p });
const earned = p => new Set(BADGES.filter(b => b.ok(p)).map(b => b.id));
async function loadProg() { return normProg(await api("/api/kids/progress").catch(() => ({}))); }
async function announceBadges(before) {   // compare avec la progression réellement sauvegardée
  const after = earned(await loadProg());
  const fresh = BADGES.filter(b => after.has(b.id) && !before.has(b.id));
  if (fresh.length) { confetti(110); fresh.forEach((b, i) => setTimeout(() => toast(`${b.e} Nouveau badge : ${b.t} !`, "kids"), i * 900)); }
}
const kBookOpts = () => App.data.kids_livres.map(b => ({ v: String(b.n), t: `${b.titre} (${b.auteur})` }));
const kBookField = (def) => ({ k: "n", label: "Choisis ton histoire", type: "select", options: kBookOpts(), def });
const kHead = (icon, title, sub) => pageHead({ kids: true, title, sub });

/* ---------- ACCUEIL KIDS ---------- */
const KTILES = [
  ["📚", "Découvrir des livres", "/kids/livres", "pink"], ["❓", "Poser une question", "/kids/questions", "sky"], ["📖", "Résumer une histoire", "/kids/resume", "mint"],
  ["🎯", "Faire un quiz", "/kids/quiz", "sun"], ["🎭", "Quel personnage es-tu ?", "/kids/perso", "lav"], ["🌈", "Idées de livres", "/kids/reco", "pink"],
  ["🔤", "Apprendre un mot", "/kids/vocab", "sky"], ["🧺", "Mes mots", "/kids/mots", "mint"], ["📚", "Ma bibliothèque", "/kids/bibliotheque", "sun"],
  ["📕", "Lire un livre PDF", "/kids/pdf", "mint"], ["🐾", "Mon espace", "/kids/espace", "pink"],
];
async function pageKidsHome(view) {
  const P = await loadProg(), books = App.data.kids_livres, day = hash(new Date().toISOString().slice(0, 10));
  const daily = books[day % books.length], recs = [1, 2, 3].map(i => books[(day + i * 3) % books.length]);
  const scores = P.quiz.filter(q => q.total > 0).map(q => q.score / q.total), avg = scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length * 100) : null;
  const explored = storiesDone(P).size, have = earned(P), name = Kid.name();
  view.innerHTML = `
  <section class="k-hero">
    <div class="k-mascot" id="kmascot" title="Clique sur Livri !">${Art.mascot("happy", 190)}</div>
    <div class="k-bubble"><h1>${name ? `Coucou ${esc(name)} !` : "Coucou, petit lecteur !"}</h1>
      <p>Je suis <b>Livri</b>, ton livre magique. On lit, on joue et on apprend ensemble ?</p>
      ${name ? "" : `<form id="kname" class="k-name"><input aria-label="Ton prénom" placeholder="Comment tu t'appelles ?" maxlength="20" required><button class="btn kidbtn sm" type="submit">C'est moi !</button></form>`}</div>
  </section>
  <section class="k-tiles" aria-label="Activités">${KTILES.map(([e, t, h, c]) => `<a class="k-tile ${c}" href="#${h}"><span class="k-emoji">${e}</span><b>${t}</b></a>`).join("")}</section>
  <section class="k-row">
    <a class="k-card sun" href="#/kids/quiz?n=${daily.n}"><span class="k-badge-top">Quiz du jour</span>${cover(daily.titre, daily.auteur, "sm")}<div><h3>${esc(daily.titre)}</h3><p>5 questions faciles sur cette histoire.</p><span class="btn kidbtn sm">Jouer !</span></div></a>
    <div class="k-card mint"><span class="k-badge-top">Livres pour toi</span><div class="k-recs">${recs.map(b => `<a href="#/kids/questions?n=${b.n}" title="${esc(b.titre)}">${cover(b.titre, "", "xs")}</a>`).join("")}</div><a class="btn kidbtn sm" href="#/kids/reco">Plus d'idées</a></div>
  </section>
  <section class="k-stats" aria-label="Ma progression">
    <div class="k-stat pink"><b>${P.quiz.length}</b><span>quiz</span></div><div class="k-stat sky"><b>${P.vocabulaire.length}</b><span>mots appris</span></div>
    <div class="k-stat mint"><b>${P.personnages.length}</b><span>personnages</span></div><div class="k-stat sun"><b>${avg === null ? "–" : avg + "%"}</b><span>de réussite</span></div></section>
  <section class="k-card lav wide"><h2>Ma progression de lecture</h2><p>${explored} histoire${explored > 1 ? "s" : ""} explorée${explored > 1 ? "s" : ""} sur ${books.length}${P.livres_termines.length ? ` · ${P.livres_termines.length} terminée(s)` : ""}</p>
    <div class="k-progress" role="progressbar" aria-valuemin="0" aria-valuemax="${books.length}" aria-valuenow="${explored}"><i style="width:${(explored / books.length) * 100}%"></i></div></section>
  <section class="k-card pink wide"><h2>Mes badges</h2><div class="k-badges">${BADGES.map(b => `<div class="k-b ${have.has(b.id) ? "on" : ""}" title="${esc(b.d)}"><span>${b.e}</span><b>${b.t}</b></div>`).join("")}</div></section>`;
  const m = $("#kmascot", view); m.onclick = () => { m.classList.remove("hop"); void m.offsetWidth; m.classList.add("hop"); };
  const f = $("#kname", view); if (f) f.onsubmit = e => { e.preventDefault(); Kid.setName($("input", f).value); confetti(40); pageKidsHome(view); };
}

/* ---------- Pages d'activités ---------- */
function pageKidsLivres(view) {
  view.innerHTML = kHead("book", "Les livres magiques", "Catalogue LLM Kids : les résumés et quiz utilisent cette liste. Pour les questions et la lecture, choisis un PDF dans le catalogue dédié.") +
    `<div class="k-books">${App.data.kids_livres.map(b => `<article class="k-card ${["pink", "sky", "mint", "sun", "lav"][b.n % 5]} k-book">${cover(b.titre, b.auteur)}<div><h3>${esc(b.titre)}</h3><p class="muted">${esc(b.auteur)}</p><span class="chip">${esc(b.categorie)}</span>
    <div class="row"><a class="btn kidbtn sm" href="#/kids/resume?n=${b.n}">Résumé</a><a class="btn kidbtn sm" href="#/kids/quiz?n=${b.n}">Quiz</a></div></div></article>`).join("")}</div><p class="hint">Questions sur un PDF : utilise « Poser une question ». Lecture PDF : utilise « Lire un livre PDF ».</p>`;
}
async function pageKidsQuestions(view, p) {
  const books = await kapi("/api/kids/pdf/books");
  view.innerHTML = kHead("chat", "Une question sur l'histoire ?", "Choisis un PDF de livres_enfants. Livri répond uniquement à partir de cette histoire.") +
    `<form class="card form kids" id="kqform" novalidate>
      <div class="field"><label for="kqpdf">Histoire PDF</label><select id="kqpdf" name="fichier" required><option value="">Choisis un PDF…</option>${books.map(b => `<option value="${esc(b.fichier)}">${esc(b.titre)} · ${esc(b.fichier)}</option>`).join("")}</select><span class="err" data-for="fichier" role="alert"></span></div>
      <div class="field"><label for="kqtext">Ta question</label><textarea id="kqtext" name="q" rows="3" placeholder="Que se passe-t-il dans cette histoire ?" required></textarea><span class="err" data-for="q" role="alert"></span></div>
      <button class="btn kidbtn" type="submit">Demander à Livri</button>
    </form><section class="out" id="kqout" aria-live="polite"></section>`;
  const form = $("#kqform", view), out = $("#kqout", view);
  if (p.f && books.some(b => b.fichier === p.f)) form.elements.fichier.value = p.f;
  form.onsubmit = async e => {
    e.preventDefault();
    const fichier = form.elements.fichier.value, question = form.elements.q.value.trim();
    $(".err[data-for=fichier]", form).textContent = fichier ? "" : "Choisis une histoire PDF.";
    $(".err[data-for=q]", form).textContent = question ? "" : "Écris ta question.";
    if (!fichier || !question) return;
    if (!books.some(b => b.fichier === fichier)) return toast("Ce PDF n'appartient pas à la liste Kids.", "warn");
    const btn = $("button[type=submit]", form); btn.disabled = true;
    out.replaceChildren(thinking("Livri ouvre le PDF sélectionné…", true));
    let live = null;
    try {
      live = await beginPdfQuestions("questions_kids", fichier, true);
      const from = live.events.length;
      await live.send(question);
      const answer = live.text(from);
      const err = live.error();
      out.replaceChildren(err ? errorCard(err, true) : resultCard(answer || "Aucune réponse n'a été produite.", { kids: true }));
      if (!err) Activity.add(`Question sur ${fichier}`, "chat");
    } catch (er) { out.replaceChildren(errorCard(er.message, true)); }
    finally { if (live) live.close(); btn.disabled = false; }
  };
}
const pageKidsResume = (view, p) => toolPage(view, { kids: true, title: "Le résumé magique", sub: "L'histoire racontée en petit.", fn: "resume_kids", submit: "Raconte-moi !", loading: "Livri prépare l'histoire…",
  fields: [kBookField()], build: v => [v.n], activity: () => "Résumé d'une histoire" }, p);
const pageKidsReco = (view, p) => toolPage(view, { kids: true, title: "Des idées de livres", sub: "Dis-moi ce que tu aimes !", fn: "recommandations_kids", submit: "Trouve-moi un livre", loading: "Livri cherche dans sa bibliothèque…",
  fields: [{ k: "genre", label: "Quel genre ?", type: "select", options: App.data.kids_genres.map(g => ({ v: g, t: cap(g) })) }, { k: "humeur", label: "Quelle ambiance ?", type: "select", options: Object.keys(KMOODS).map(g => ({ v: g, t: cap(g) })) }],
  build: v => [v.genre, v.humeur], activity: () => "Recommandation de livres" }, p);
async function pageKidsVocab(view, p) {
  const before = earned(await loadProg());
  toolPage(view, { kids: true, title: "Apprendre un mot", sub: "Écris un mot, Livri te l'explique ou le traduit.", fn: "vocabulaire_kids", submit: "Apprendre !", loading: "Livri cherche le mot…",
    fields: [{ k: "mot", label: "Ton mot", ph: "courage", required: "Écris un mot !" }, { k: "langue", label: "Dans quelle langue ?", type: "select", options: [{ v: "1", t: "Français" }, { v: "2", t: "Anglais" }, { v: "3", t: "Arabe" }] }],
    build: v => [v.mot, v.langue], activity: v => `Nouveau mot : ${v.mot}`, after: async () => { toast("Mot enregistré dans ton carnet !", "kids"); announceBadges(before); } }, p);
}
function pageKidsGame(view, p, cfg) {   // quiz et personnage : même mécanique
  view.innerHTML = kHead("quiz", cfg.title, cfg.sub) + `<div class="tool"><form class="card form kids" novalidate>${fieldHTML(cfg.field)}<button class="btn kidbtn" type="submit">${cfg.go}</button></form><section class="out"></section></div>`;
  const form = $("form", view), out = $(".out", view); if (p.n) form.elements.n.value = p.n;
  const start = async () => {
    const before = earned(await loadProg());
    runQuiz(out, new Live(cfg.fn, [form.elements.n.value], false), { kids: true, loading: cfg.loading, retry: start, onQuit: () => out.replaceChildren(),
      onFinish: r => { Activity.add(cfg.log(r), "star"); announceBadges(before); } });
  };
  form.onsubmit = e => { e.preventDefault(); start(); };
}
const pageKidsQuiz = (view, p) => pageKidsGame(view, p, { title: "Le grand quiz", sub: "5 questions, 3 choix. Prêt ?", fn: "quiz_kids", go: "C'est parti !", loading: "Livri prépare ton quiz…", field: kBookField(), log: r => `Quiz Kids : ${r.score}/${r.total}` });
const pageKidsPerso = (view, p) => pageKidsGame(view, p, { title: "Quel personnage es-tu ?", sub: "Réponds à 5 questions et découvre qui te ressemble.", fn: "test_personnalite_kids", go: "Je découvre !", loading: "Livri cherche ton personnage…",
  field: { k: "n", label: "Ton histoire préférée", type: "select", options: App.data.kids_personnages.map(b => ({ v: String(b.n), t: b.titre })) }, log: () => "Personnage mystère trouvé" });

async function pageKidsMots(view) {
  const P = await loadProg();
  view.innerHTML = kHead("book", "Mon carnet de mots", `${P.vocabulaire.length} mot${P.vocabulaire.length > 1 ? "s" : ""} appris`) +
    (P.vocabulaire.length ? `<div class="k-words">${[...P.vocabulaire].reverse().map((w, i) => `<article class="k-card ${["pink", "sky", "mint", "sun", "lav"][i % 5]}"><h3>${esc(w.mot)}</h3>${w.langue_traduction ? `<span class="chip">${esc(w.langue_traduction)}</span>` : ""}<div class="md">${md(w.resultat || w.explication || "")}</div></article>`).join("")}</div>`
      : `<div class="k-card sky empty"><div>${Art.mascot("happy", 110)}</div><p>Ton carnet est vide… Apprends ton premier mot !</p><a class="btn kidbtn" href="#/kids/vocab">Apprendre un mot</a></div>`);
}
/* ---------- Bibliothèque personnelle de l'enfant ---------- */
async function pageKidsBibliotheque(view) {
  let livres = await kapi("/api/kids/library");
  const draw = () => {
    view.innerHTML = kHead("library", "Ma bibliothèque", "Ajoute tes livres et garde ta collection à toi !") +
      `<section class="k-card sky wide">
        <h2>Ajouter un livre</h2>
        <form id="kidBookAdd" class="form kids" novalidate>
          <label>Titre du livre<input name="titre" maxlength="120" required placeholder="Le Petit Prince"></label>
          <label>Auteur<input name="auteur" maxlength="100" required placeholder="Antoine de Saint-Exupéry"></label>
          <label>Genre<input name="genre" maxlength="60" required placeholder="Aventure, conte…"></label>
          <button class="btn kidbtn" type="submit">Ajouter à ma bibliothèque</button>
        </form>
      </section>
      <section class="k-books" id="kidBookList" aria-live="polite">
        ${livres.length ? livres.map((b, i) => `<article class="k-card ${KCOL[i % KCOL.length]} k-book" data-book="${i}">
          <div><h3>${esc(b.titre || "Livre sans titre")}</h3><p class="muted">${esc(b.auteur || "Auteur inconnu")}</p><span class="chip">${esc(b.genre || "Sans genre")}</span>
          <div class="row"><button class="btn kidbtn sm" type="button" data-edit="${i}">Modifier</button><button class="btn ghost sm" type="button" data-delete="${i}">Supprimer</button></div>
          <form class="form kids" data-edit-form="${i}" hidden novalidate>
            <label>Titre<input name="titre" maxlength="120" required value="${esc(b.titre || "")}"></label>
            <label>Auteur<input name="auteur" maxlength="100" required value="${esc(b.auteur || "")}"></label>
            <label>Genre<input name="genre" maxlength="60" required value="${esc(b.genre || "")}"></label>
            <div class="row"><button class="btn kidbtn sm" type="submit">Enregistrer</button><button class="btn ghost sm" type="button" data-cancel="${i}">Annuler</button></div>
          </form></div></article>`).join("") : `<div class="k-card lav wide empty"><p>Ta bibliothèque est vide pour le moment.</p><p>Ajoute ton premier livre avec le formulaire ci-dessus !</p></div>`}
      </section>`;

    const add = $("#kidBookAdd", view);
    add.onsubmit = async e => {
      e.preventDefault();
      const v = Object.fromEntries(new FormData(add).entries());
      if (!v.titre.trim() || !v.auteur.trim() || !v.genre.trim()) return toast("Remplis les trois champs.", "warn");
      const btn = $("button[type=submit]", add); btn.disabled = true;
      try { livres = await kapi("/api/kids/library", v, "POST"); toast("Livre ajouté à ta bibliothèque !", "kids"); draw(); }
      catch (er) { toast(er.message, "warn"); btn.disabled = false; }
    };

    $("#kidBookList", view).onclick = async e => {
      const edit = e.target.closest("[data-edit]");
      const cancel = e.target.closest("[data-cancel]");
      const del = e.target.closest("[data-delete]");
      if (edit) { const f = $(`[data-edit-form="${edit.dataset.edit}"]`, view); f.hidden = !f.hidden; return; }
      if (cancel) { $(`[data-edit-form="${cancel.dataset.cancel}"]`, view).hidden = true; return; }
      if (del) {
        const i = Number(del.dataset.delete), b = livres[i];
        if (!b || !confirm(`Supprimer « ${b.titre} » de ta bibliothèque ?`)) return;
        del.disabled = true;
        try { livres = await kapi(`/api/kids/library/${i}`, undefined, "DELETE"); toast("Livre supprimé.", "kids"); draw(); }
        catch (er) { toast(er.message, "warn"); del.disabled = false; }
      }
    };

    $("#kidBookList", view).onsubmit = async e => {
      const f = e.target.closest("[data-edit-form]"); if (!f) return;
      e.preventDefault();
      const i = Number(f.dataset.editForm), old = livres[i];
      const v = Object.fromEntries(new FormData(f).entries());
      if (!old || !v.titre.trim() || !v.auteur.trim() || !v.genre.trim()) return toast("Remplis les trois champs.", "warn");
      const btn = $("button[type=submit]", f); btn.disabled = true;
      try { livres = await kapi(`/api/kids/library/${i}`, { titre_actuel: old.titre, ...v }, "PUT"); toast("Livre modifié !", "kids"); draw(); }
      catch (er) { toast(er.message, "warn"); btn.disabled = false; }
    };
  };
  draw();
}

async function pageKidsProgres(view) {
  const P = await loadProg(), have = earned(P);
  view.innerHTML = kHead("star", "Mes trophées", "Tout ce que tu as accompli !") +
    `<section class="k-card pink wide"><h2>Badges</h2><div class="k-badges">${BADGES.map(b => `<div class="k-b ${have.has(b.id) ? "on" : ""}"><span>${b.e}</span><b>${b.t}</b><small>${esc(b.d)}</small></div>`).join("")}</div></section>
    <section class="k-hist"><div class="k-card sun"><h2>Mes quiz</h2>${P.quiz.length ? `<ul>${[...P.quiz].reverse().slice(0, 8).map(q => `<li><span>${esc(q.livre)}</span><b>${"⭐".repeat(Math.round((q.score / (q.total || 1)) * 5)) || "•"} ${q.score}/${q.total}</b></li>`).join("")}</ul>` : `<p>Pas encore de quiz.</p>`}</div>
    <div class="k-card lav"><h2>Mes personnages</h2>${P.personnages.length ? `<ul>${[...P.personnages].reverse().slice(0, 8).map(x => `<li><span>${esc(x.livre)}</span><b>${esc((x.resultat.match(/Ton personnage est\s*:\s*([^\n]+)/) || [, "🎭"])[1].replace(/[*]/g, ""))}</b></li>`).join("")}</ul>` : `<p>Pas encore de personnage.</p>`}</div></section>`;
}


/* =========================================================
   PROFILS ENFANTS (PIN) · COMPAGNONS · ESPACE PERSONNEL · LECTURE PDF
   Ces pages utilisent les mêmes fichiers que la console (profils_enfants,
   recompenses_enfants, progressions_enfants, livres_enfants).
   ========================================================= */
const KS = {
  set(t, n) { try { sessionStorage.setItem("bm_kid_token", t); sessionStorage.setItem("bm_kid_nom", n); } catch {} Kid.setName(n); },
  clear() {
    const t = kidToken();
    try { sessionStorage.removeItem("bm_kid_token"); sessionStorage.removeItem("bm_kid_nom"); } catch {}
    if (t) fetch("/api/kids/session", { method: "DELETE", headers: { "X-Kid-Token": t } }).catch(() => {});
  },
};
async function kapi(path, body, method) {
  const t = kidToken(), h = { "Content-Type": "application/json" };
  if (t) h["X-Kid-Token"] = t;
  const r = await fetch(path, { method: method || (body === undefined ? "GET" : "POST"), headers: h, body: body === undefined ? undefined : JSON.stringify(body) });
  let j = null; try { j = await r.json(); } catch {}
  if (r.status === 401 && t && j && j.detail === "Session enfant expirée") { kidExpired(); throw new Error("Ta session a expiré : choisis de nouveau ton profil."); }
  if (!r.ok) throw Object.assign(new Error(j && typeof j.detail === "string" ? j.detail : `Erreur serveur (${r.status})`), { status: r.status });
  return j;
}
const kgo = p => (location.hash.slice(1) === p ? render() : (location.hash = p));
const KCOL = ["pink", "sky", "mint", "sun", "lav"];
const encU = encodeURIComponent;

/* Petite animation d'un compagnon (le mouvement dépend de l'animal : voir kids.css) */
function playAct(svg) {
  if (!svg) return;
  svg.classList.remove("act"); void svg.getBoundingClientRect(); svg.classList.add("act");
  clearTimeout(svg._t); svg._t = setTimeout(() => svg.classList.remove("act"), 2200);
}

/* ---------- « Qui veut lire ? » : choix du profil + PIN ---------- */
async function pageKidsLogin(view) {
  let list = await kapi("/api/kids/profiles");
  const finish = async (r, nom) => {
    KS.set(r.token, nom); confetti(50);
    const me = await kapi("/api/kids/me");
    kgo(me.compagnon ? "/kids" : "/kids/compagnon");   // pas encore de compagnon : l'enfant en choisit un
  };
  const pinField = (k, label) => fieldHTML({ k, label, type: "password", attrs: 'inputmode="numeric" maxlength="4" pattern="[0-9]*"', required: "Entre 4 chiffres." });
  const panel = html => { const p = $("#kpanel", view); p.innerHTML = html; const f = $("form", p); $("input", f).focus(); return f; };
  const show = (f, msg) => { $(".err", f).textContent = msg; };
  const pin4 = v => /^\d{4}$/.test(v);

  const askPin = nom => {
    const f = panel(`<form class="card form kids k-pin" novalidate><h2>Bonjour ${esc(nom)} !</h2>${pinField("pin", "Ton PIN (4 chiffres)")}<div class="row"><button class="btn kidbtn" type="submit">C'est parti !</button></div></form>`);
    f.onsubmit = async e => {
      e.preventDefault(); const v = readForm(f, [{ k: "pin", required: "Entre ton PIN." }]); if (!v) return;
      try { const r = await kapi("/api/kids/login", { nom, pin: v.pin }); if (r.needs_pin) return createPin(nom); await finish(r, nom); }
      catch (er) { show(f, er.message); f.elements.pin.value = ""; f.elements.pin.focus(); }
    };
  };
  const createPin = nom => {
    const f = panel(`<form class="card form kids k-pin" novalidate><h2>Salut ${esc(nom)} ! Crée ton PIN</h2><p>Choisis 4 chiffres que tu retiendras. Ils protègent ton profil.</p>${pinField("pin", "Ton nouveau PIN")}${pinField("pin2", "Écris-le encore une fois")}<div class="row"><button class="btn kidbtn" type="submit">Valider mon PIN</button></div></form>`);
    f.onsubmit = async e => {
      e.preventDefault(); const v = readForm(f, [{ k: "pin", required: "Entre 4 chiffres." }, { k: "pin2", required: "Écris-le encore." }]); if (!v) return;
      if (!pin4(v.pin)) return $(`.err[data-for="pin"]`, f).textContent = "Le PIN doit contenir exactement 4 chiffres.";
      if (v.pin !== v.pin2) return $(`.err[data-for="pin2"]`, f).textContent = "Les deux PIN sont différents.";
      try { await finish(await kapi("/api/kids/pin", { nom, pin: v.pin }), nom); } catch (er) { $(`.err[data-for="pin2"]`, f).textContent = er.message; }
    };
  };
  const newProfile = () => {
    const f = panel(`<form class="card form kids k-pin" novalidate><h2>Nouveau profil</h2>${fieldHTML({ k: "nom", label: "Ton prénom", attrs: 'maxlength="20"', required: "Écris ton prénom." })}${pinField("pin", "Choisis un PIN (4 chiffres)")}${pinField("pin2", "Écris-le encore une fois")}<div class="row"><button class="btn kidbtn" type="submit">Créer mon profil</button></div></form>`);
    f.onsubmit = async e => {
      e.preventDefault(); const v = readForm(f, [{ k: "nom", required: "Écris ton prénom." }, { k: "pin", required: "Entre 4 chiffres." }, { k: "pin2", required: "Écris-le encore." }]); if (!v) return;
      if (!pin4(v.pin)) return $(`.err[data-for="pin"]`, f).textContent = "Le PIN doit contenir exactement 4 chiffres.";
      if (v.pin !== v.pin2) return $(`.err[data-for="pin2"]`, f).textContent = "Les deux PIN sont différents.";
      try { const r = await kapi("/api/kids/profiles", { nom: v.nom, pin: v.pin }); await finish(r, r.nom); }
      catch (er) { $(`.err[data-for="nom"]`, f).textContent = er.message; }
    };
  };

  view.innerHTML = `<section class="k-hero"><div class="k-mascot" id="kmascot">${Art.mascot("happy", 150)}</div>
    <div class="k-bubble"><h1>Qui veut lire ?</h1><p>Choisis ton profil pour retrouver tes livres et ton compagnon.</p></div></section>
    <section class="k-tiles k-profiles" aria-label="Profils">${list.map((p, i) => `<button class="k-tile ${KCOL[i % 5]}" data-p="${esc(p.nom)}" type="button"><span class="k-emoji">${p.emoji || "🙂"}</span><b>${esc(p.nom)}</b></button>`).join("")}<button class="k-tile lav" data-new="1" type="button"><span class="k-emoji">➕</span><b>Nouveau profil</b></button></section>
    <div id="kpanel"></div>`;
  $(".k-profiles", view).onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.new) newProfile(); else askPin(b.dataset.p);
  };
}

/* ---------- Choix ou changement du compagnon puis scène de bienvenue ---------- */
function welcomeScene(view, me) {
  const c = me.compagnon;
  view.innerHTML = `<section class="k-hero k-welcome"><div class="k-stage" id="wstage" title="Touche-moi !">${Art.companion(c.id, 150, { name: c.nom, cls: "welcome" })}</div>
    <div class="k-bubble"><h1>Bienvenue, ${esc(me.nom)} !</h1><p>Je suis <b>${esc(c.nom)}</b> ${c.emoji}. Je serai ton compagnon de lecture : on va lire plein d'histoires ensemble !</p><a class="btn kidbtn" href="#/kids/espace">Voir mon espace</a></div></section>`;
  const svg = $(".comp", view); confetti(80); setTimeout(() => playAct(svg), 900);
  $("#wstage", view).onclick = () => playAct(svg);
}
async function pageKidsCompagnon(view) {
  const [me, comps] = await Promise.all([kapi("/api/kids/me"), kapi("/api/kids/companions")]);
  view.innerHTML = kHead("", me.compagnon ? "Change ton compagnon !" : "Choisis ton compagnon !", "Tu peux choisir un compagnon différent quand tu le souhaites. Touche-les pour les voir bouger !") +
    `<section class="k-comp-grid" id="cgrid">${comps.map((c, i) => `<article class="k-card ${KCOL[i % 5]} k-comp ${me.compagnon && me.compagnon.id === c.id ? "current-companion" : ""}"><div class="k-stage" data-prev>${Art.companion(c.id, 140, { name: c.nom })}</div><h3>${esc(c.nom)}</h3>${me.compagnon && me.compagnon.id === c.id ? '<span class="chip">Ton compagnon actuel</span>' : ""}<button class="btn kidbtn sm" type="button" data-pick="${c.id}">${me.compagnon && me.compagnon.id === c.id ? "Garder ce compagnon" : "Je te choisis !"}</button></article>`).join("")}</section>`;
  $("#cgrid", view).onclick = async e => {
    const pv = e.target.closest("[data-prev]"); if (pv) return playAct($(".comp", pv));
    const b = e.target.closest("[data-pick]"); if (!b) return;
    const c = comps.find(x => x.id === b.dataset.pick);
    if (!confirm(`Veux-tu choisir ${c.nom} comme compagnon ?`)) return;
    b.disabled = true;
    try { welcomeScene(view, await kapi("/api/kids/companion", { id: c.id })); }
    catch (er) { toast(er.message, "warn"); b.disabled = false; }
  };
}

/* ---------- Mon espace : le compagnon enregistré dans le profil ---------- */
async function pageKidsEspace(view) {
  const me = await kapi("/api/kids/me"), c = me.compagnon;
  if (!c) { view.innerHTML = kHead("", "Mon espace", "Ton coin à toi.") + `<section class="k-card pink wide"><h2>Choisis ton compagnon !</h2><p>Il t'accompagnera dans toutes tes lectures.</p><a class="btn kidbtn" href="#/kids/compagnon">Choisir mon compagnon</a></section>`; return; }
  const n = a => a.length;
  // Le compagnon commence petit et grandit progressivement avec les pages réellement parcourues.
  const pagesLues = Math.max(0, Number(me.pages_lues || 0));
  const tailleCompagnon = Math.min(270, 105 + Math.floor(pagesLues / 2) * 5);
  const niveauCompagnon = Math.min(5, Math.floor(pagesLues / 5));
  const livreAssocie = me.livre_recent ? ` Je grandis avec ${esc(me.livre_recent.replace(/\.pdf$/i, "").replace(/[_-]/g, " "))} !` : " Lis ton premier livre avec moi pour me faire grandir !";
  view.innerHTML = `<section class="k-hero"><div class="k-stage" id="cstage" title="Touche ${esc(c.nom)} !">${Art.companion(c.id, tailleCompagnon, { name: c.nom, cls: "welcome" })}</div>
    <div class="k-bubble"><h1>Coucou ${esc(me.nom)} !</h1><p class="k-say" id="csay" aria-live="polite">Je suis <b>${esc(c.nom)}</b>, ton compagnon. ${livreAssocie}</p><p class="hint">Niveau ${niveauCompagnon + 1} · ${Number(me.pages_lues || 0)} page(s) lue(s)</p><div class="row"><a class="btn kidbtn sm" href="#/kids/pdf">Lire un livre</a><a class="btn kidbtn sm" href="#/kids/compagnon">Changer mon compagnon</a></div></div></section>
    <section class="k-stats" aria-label="Ma progression"><div class="k-stat sun"><b>${me.etoiles}</b><span>étoiles ⭐</span></div><div class="k-stat mint"><b>${n(me.livres_termines)}</b><span>livres terminés</span></div><div class="k-stat sky"><b>${me.quiz_termines}</b><span>quiz</span></div><div class="k-stat pink"><b>${n(me.badges)}</b><span>badges</span></div></section>
    <section class="k-card lav wide"><h2>Mes livres terminés</h2>${n(me.livres_termines) ? `<div class="k-mine">${me.livres_termines.map(t => `<span class="chip">${esc(t)}</span>`).join("")}</div>` : `<p>Pas encore de livre terminé. Lis-en un avec ${esc(c.nom)} !</p>`}</section>
    <section class="k-card pink wide"><h2>Mes badges</h2>${n(me.badges) ? `<div class="k-badges">${me.badges.map(b => `<div class="k-b on"><span>🏅</span><b>${esc(b)}</b></div>`).join("")}</div>` : `<p>Tes badges apparaîtront ici.</p>`}</section>`;
  const svg = $(".comp", view), say = $("#csay", view); let i = 0;
  setTimeout(() => playAct(svg), 900);
  $("#cstage", view).onclick = () => { playAct(svg); const L = Art.companionSay(c.id); say.textContent = L[i++ % L.length]; };
  const iv = setInterval(() => playAct(svg), 10000); onLeave(() => clearInterval(iv));
}

/* ---------- Lecture des livres PDF ---------- */
async function pageKidsPdf(view, p) {
  if (!p.f) return pdfBooks(view);
  if (!p.s) return pdfSections(view, p.f);
  return pdfReader(view, p.f, p.s);
}
const shortT = t => (t.length > 60 ? t.slice(0, 57) + "…" : t);
async function pdfBooks(view) {
  const books = await kapi("/api/kids/pdf/books");
  view.innerHTML = kHead("", "Lire un livre", "Choisis un livre et lis-le page par page.") +
    (books.length ? `<section class="k-comp-grid k-books">${books.map((b, i) => `<a class="k-card ${KCOL[i % 5]} k-comp" href="#/kids/pdf?f=${encU(b.fichier)}">${cover(b.titre, "", "sm")}<h3 title="${esc(b.titre)}">${esc(shortT(b.titre))}</h3><p><span class="chip">${b.pages} page${b.pages > 1 ? "s" : ""}</span>${b.termine ? '<span class="chip">✅ Terminé</span>' : ""}</p><span class="btn kidbtn sm">Lire</span></a>`).join("")}</section>`
      : `<section class="k-card sun wide"><p>Aucun livre PDF pour le moment. Ajoute des fichiers PDF dans le dossier <code>livres_enfants</code>.</p></section>`);
}
async function pdfSections(view, f) {
  const d = await kapi(`/api/kids/pdf/sections?fichier=${encU(f)}`);
  if (d.sections.length === 1) { location.replace(`#/kids/pdf?f=${encU(f)}&s=${encU(d.sections[0].id)}`); return; }   // un seul chapitre : on ouvre directement
  view.innerHTML = kHead("", d.titre, `${d.pages} pages · choisis la partie à lire.`) +
    `<p><a class="btn ghost sm" href="#/kids/pdf">← Mes livres</a></p><section class="k-sections">${d.sections.map((s, i) => `<article class="k-card ${KCOL[i % 5]} k-section"><div><h3>${esc(s.titre)}</h3><p>Pages ${s.debut} à ${s.fin}${s.terminee ? " · ✅ terminée" : s.derniere_page ? ` · tu en es à la page ${s.derniere_page} sur ${s.total}` : ""}</p></div><a class="btn kidbtn sm" href="#/kids/pdf?f=${encU(f)}&s=${encU(s.id)}">${s.derniere_page && !s.terminee ? "Continuer" : "Lire cette partie"}</a></article>`).join("")}</section>`;
}
async function pdfReader(view, f, sid) {
  const meta = await kapi(`/api/kids/pdf/sections?fichier=${encU(f)}`);
  const back = meta.sections.length > 1 ? `#/kids/pdf?f=${encU(f)}` : "#/kids/pdf";
  const qs = pg => `fichier=${encU(f)}&section=${encU(sid)}${pg ? `&page=${pg}` : ""}`;
  let st = null, mode = "texte", busy = false, started = false, url = "", seq = 0;
  const profilInitial = await kapi("/api/kids/me").catch(() => null);
  const compagnonInitial = profilInitial && profilInitial.compagnon;
  const tailleInitiale = compagnonInitial ? Math.min(270, 105 + Math.floor(Math.max(0, Number(profilInitial.pages_lues || 0)) / 2) * 5) : 0;
  view.innerHTML = kHead("", meta.titre, "Lis à ton rythme. Tu peux aussi utiliser les flèches ← et → du clavier.") +
    (compagnonInitial ? `<section class="k-card pink wide k-reading-companion"><div class="row" style="align-items:center;gap:16px"><div id="reading-companion-stage">${Art.companion(compagnonInitial.id, tailleInitiale, { name: compagnonInitial.nom })}</div><div><h3>${esc(compagnonInitial.nom)} grandit avec toi !</h3><p id="reading-companion-message">Continue ta lecture pour me voir grandir.</p></div></div></section>` : "") + `<section class="k-card lav k-reader">
    <div class="k-r-top"><b id="rnum">Page …</b><span class="chip" id="rsec"></span></div>
    <div class="k-r-page" id="rpage" tabindex="0" aria-live="polite">Chargement…</div><p class="k-r-hint" id="rhint"></p>
    <div class="k-r-nav"><button class="btn kidbtn" id="rprev" type="button">◀ Page précédente</button><button class="btn kidbtn" id="rnext" type="button">Page suivante ▶</button></div>
    <div class="k-r-foot"><button class="btn ghost sm" id="rmode" type="button">Voir la page en image</button><a class="btn ghost sm" href="${back}">Quitter la lecture</a></div></section>`;
  const page = $("#rpage", view), prev = $("#rprev", view), next = $("#rnext", view);
  const buttons = () => { prev.disabled = busy || !st || st.premiere; next.disabled = busy || !st || st.derniere; prev.title = st && st.premiere ? "C'est la première page" : ""; next.title = st && st.derniere ? "C'est la dernière page de cette partie" : ""; };
  const fade = () => { page.style.animation = "none"; void page.offsetWidth; page.style.animation = ""; };
  const draw = async () => {
    const mine = ++seq; if (!st) return;
    $("#rnum", view).textContent = `Page ${st.numero} / ${st.total_livre}`;
    $("#rsec", view).textContent = `${st.section} · page ${st.page} sur ${st.total_section}`;
    $("#rhint", view).textContent = st.derniere ? "🎉 Tu es à la dernière page de cette partie !" : "";
    const noText = !st.texte.trim(), asImg = mode === "image" || noText;
    $("#rmode", view).textContent = mode === "image" ? "Voir le texte" : "Voir la page en image";
    $("#rmode", view).hidden = noText;
    fade();
    if (!asImg) { page.className = "k-r-page"; page.textContent = st.texte.trim(); page.scrollTop = 0; return; }
    try {
      const r = await fetch(`/api/kids/pdf/image?${qs(st.page)}`, { headers: { "X-Kid-Token": kidToken() } });
      if (!r.ok) throw new Error("image");
      const u = URL.createObjectURL(await r.blob());
      if (mine !== seq) return URL.revokeObjectURL(u);
      if (url) URL.revokeObjectURL(url); url = u;
      page.className = "k-r-page img"; page.innerHTML = `<img class="k-r-img" alt="Page ${st.numero}" src="${u}">`; page.scrollTop = 0;
    } catch { page.className = "k-r-page"; page.textContent = st.texte.trim() || "Cette page ne peut pas être affichée."; }
  };
  let saving = Promise.resolve();   // les sauvegardes partent dans l'ordre, sans bloquer la lecture
  const save = pg => { saving = saving.then(async () => {
    try {
      if (!started) { started = true; await kapi("/api/kids/pdf/start", { fichier: f }).catch(() => {}); }
      const r = await kapi("/api/kids/pdf/progress", { fichier: f, section: sid, page: pg });
      // Rafraîchir la taille depuis la progression sauvegardée du profil actif.
      if (compagnonInitial) {
        const profil = await kapi("/api/kids/me").catch(() => null);
        if (profil) {
          const pages = Math.max(0, Number(profil.pages_lues || 0));
          const taille = Math.min(270, 105 + Math.floor(pages / 2) * 5);
          const stage = $("#reading-companion-stage", view);
          if (stage) stage.innerHTML = Art.companion(compagnonInitial.id, taille, { name: compagnonInitial.nom });
          const msg = $("#reading-companion-message", view);
          if (msg) msg.textContent = `J'ai grandi avec ${pages} page(s) lue(s) ! Continuons ensemble.`;
        }
      }
      if (r.etoiles > 0) toast(`⭐ Bravo ! Partie terminée : +${r.etoiles} étoile${r.etoiles > 1 ? "s" : ""}`, "kids");
      if (r.livre_termine) { confetti(120); setTimeout(() => toast("🏆 Félicitations ! Tu as terminé tout le livre !", "kids"), 600); }
      (r.badges || []).forEach((b, i) => setTimeout(() => toast(`🏅 Nouveau badge : ${b}`, "kids"), 1200 + i * 900));
    } catch (e) { toast(e.message, "warn"); }
  }); };
  const load = async pg => {
    busy = true; buttons();
    try { st = await kapi(`/api/kids/pdf/page?${qs(pg)}`); await draw(); save(st.page); }
    catch (e) { toast(e.message, "warn"); if (!st) page.textContent = e.message; }
    busy = false; buttons();
  };
  const go = d => { if (!busy && st && (d < 0 ? !st.premiere : !st.derniere)) load(st.page + d); };
  prev.onclick = () => go(-1); next.onclick = () => go(1);
  $("#rmode", view).onclick = () => { mode = mode === "image" ? "texte" : "image"; draw(); };
  const key = e => { if (e.key === "ArrowLeft") go(-1); else if (e.key === "ArrowRight") go(1); };
  document.addEventListener("keydown", key);
  onLeave(() => { document.removeEventListener("keydown", key); seq++; if (url) URL.revokeObjectURL(url); });
  buttons(); await load();
}
