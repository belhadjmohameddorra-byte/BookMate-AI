/* Espace lecteur : chaque page appelle de VRAIES fonctions de bookmate.py via Live */
const go = p => { location.hash = p; };
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const norm = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const allBooks = () => Object.entries(App.data.catalogue).flatMap(([genre, l]) => l.map(b => ({ ...b, genre })));
const pageHead = ({ icon, title, sub, kids }) => `<header class="page-head"><span class="ph-ico">${kids ? `<span class="ph-mascot">${Art.mascot("happy", 64)}</span>` : ico(icon, 26)}</span><div><h1>${title}</h1><p>${sub || ""}</p></div></header>`;

/* ---------- formulaires génériques ---------- */
function fieldHTML(f) {
  const id = "f-" + f.k;
  const a = `id="${id}" name="${f.k}"`;
  let inp;
  if (f.type === "select") inp = `<select ${a}>${f.options.map(o => `<option value="${esc(o.v)}">${esc(o.t)}</option>`).join("")}</select>`;
  else if (f.type === "textarea") inp = `<textarea ${a} rows="${f.rows || 5}" placeholder="${esc(f.ph || "")}"></textarea>`;
  else inp = `<input ${a} type="${f.type || "text"}" ${f.list ? `list="${f.list}"` : ""} ${f.attrs || ""} placeholder="${esc(f.ph || "")}" autocomplete="off">`;
  return `<div class="field"><label for="${id}">${f.label}</label>${inp}${f.hint ? `<small class="hint">${f.hint}</small>` : ""}<span class="err" data-for="${f.k}" role="alert"></span></div>`;
}
function readForm(form, fields) {
  const vals = {}; let ok = true;
  for (const f of fields) {
    const v = (form.elements[f.k].value || "").trim();
    vals[f.k] = v;
    const e = $(`.err[data-for="${f.k}"]`, form);
    if (f.required && !v) { e.textContent = f.required === true ? "Ce champ est obligatoire." : f.required; ok = false; } else e.textContent = "";
  }
  return ok ? vals : null;
}
const titleField = (extra = {}) => ({ k: "titre", label: "Titre du livre", list: "dl-titres", ph: "Ex. Le Hobbit", required: "Indique un titre.", ...extra });

function errorCard(text, kids) {
  const hint = isOllamaError(text) ? `<p class="hint">Vérifie qu'Ollama est lancé (<code>ollama serve</code>) et que le modèle <code>${esc(App.data.model)}</code> est installé.</p>` : "";
  return el(`<article class="card result error ${kids ? "kids" : ""}"><strong>${kids ? "Oups, ça n'a pas marché." : "Une erreur est survenue"}</strong><div class="md">${md(text)}</div>${hint}</article>`);
}
function resultCard(text, { kids, mood = "happy" } = {}) {
  const c = el(`<article class="card result ${kids ? "kids" : ""}">${kids ? `<div class="res-mascot">${Art.mascot(mood, 84)}</div>` : ""}<div class="md">${md(text)}</div><div class="res-tools"></div></article>`);
  $(".res-tools", c).append(copyBtn(() => text));
  return c;
}

/* Page « outil » : formulaire -> fonction réelle -> résultat */
function toolPage(view, cfg, params = {}) {
  const kids = !!cfg.kids, fields = cfg.fields || [];
  view.innerHTML = pageHead(cfg) + `<div class="tool ${fields.length ? "" : "solo"}"><form class="card form" novalidate>${cfg.intro ? `<p class="intro">${cfg.intro}</p>` : ""}${fields.map(fieldHTML).join("")}<button class="btn ${kids ? "kidbtn" : "primary"}" type="submit">${cfg.submit || "Lancer"}</button></form><section class="out" aria-live="polite"></section></div>`;
  const form = $("form", view), out = $(".out", view);
  for (const f of fields) if (params[f.k] && form.elements[f.k]) form.elements[f.k].value = params[f.k];
  form.onsubmit = async ev => {
    ev.preventDefault();
    const vals = readForm(form, fields); if (!vals) return;
    const btn = $("button[type=submit]", form); btn.disabled = true;
    out.replaceChildren(thinking(cfg.loading || "BookMate réfléchit…", kids));
    try {
      const live = new Live(cfg.fn, cfg.build(vals), true);
      await live.start();
      const text = live.result(), err = live.error();
      out.replaceChildren(err || isOllamaError(text) ? errorCard(err || text, kids) : resultCard(text || "(aucune réponse)", { kids }));
      if (!err && !isOllamaError(text)) { Activity.add(cfg.activity ? cfg.activity(vals) : cfg.title, cfg.icon); cfg.after && cfg.after(live, vals, out); }
    } catch (e) { out.replaceChildren(errorCard(e.message, kids)); }
    btn.disabled = false;
    out.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  return form;
}

/* ---------- quiz interactif (adulte ET kids) : pilote la vraie fonction question par question ---------- */
function parseStep(live) {
  const ev = live.events; let end = ev.length - 1;
  while (end >= 0 && ev[end].k !== "ask") end--;
  let start = end - 1; while (start >= 0 && ev[start].k !== "ask") start--;
  const block = ev.slice(start + 1, Math.max(end, 0)).filter(e => e.k === "out").map(e => e.t.trim()).filter(Boolean);
  const optRe = /^([A-D])\.\s+(.*)$/s, first = block.findIndex(t => optRe.test(t));
  if (first < 1) return { free: true, prompt: ev[end] ? ev[end].t.trim() : "", text: block.join("\n") };
  const options = block.slice(first).map(t => t.match(optRe)).filter(Boolean).map(m => ({ l: m[1], t: m[2] }));
  const feedback = block.slice(0, first - 1).filter(t => !/={3,}|prépare|cherche ton/i.test(t)).join("\n");
  return { question: block[first - 1], options, feedback };
}

async function runQuiz(host, live, o = {}) {
  const kids = !!o.kids; let n = 0, quit = false;
  const fail = (t) => { host.replaceChildren(errorCard(t, kids)); const b = el(`<button class="btn ${kids ? "kidbtn" : "primary"}" type="button">Réessayer</button>`); b.onclick = () => o.retry && o.retry(); host.append(b); };
  host.replaceChildren(thinking(o.loading || "BookMate prépare ton quiz…", kids));
  try { await live.start(); } catch (e) { return fail(e.message); }
  onLeave(() => { quit = true; live.close(); });
  while (live.status === "waiting" && !quit) {
    const st = parseStep(live);
    if (st.free) { host.replaceChildren(errorCard(st.text || "La fonction attend une saisie inattendue.", kids)); live.close(); return; }
    n++;
    const letter = await new Promise(res => {
      const good = /bonne réponse !|bravo|super/i.test(st.feedback) && !/mauvaise|pas grave/i.test(st.feedback);
      const card = el(`<section class="card quiz-card ${kids ? "kids" : ""}">
        <div class="q-top"><span class="q-n">Question ${Math.min(n, 5)} sur 5</span><span class="q-bar"><i style="width:${Math.min(n, 5) * 20}%"></i></span><button class="linkbtn" type="button" data-quit>Quitter</button></div>
        ${st.feedback ? `<div class="feedback ${good ? "good" : "bad"}">${md(st.feedback)}</div>` : ""}
        ${kids ? `<div class="q-mascot">${Art.mascot(st.feedback ? (good ? "wow" : "oops") : "happy", 90)}</div>` : ""}
        <h2 class="q-text">${esc(st.question.replace(/^\s*(question|QUESTION)\s*\d+(\s*\/\s*\d+)?\s*:\s*/, ""))}</h2>
        <div class="opts">${st.options.map(p => `<button class="opt opt-${p.l}" type="button" data-l="${p.l}"><b>${p.l}</b><span>${esc(p.t)}</span></button>`).join("")}</div></section>`);
      const keyh = e => { const k = e.key.toUpperCase(); const b = $(`[data-l="${k}"]`, card); if (b && !e.ctrlKey && !e.metaKey && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) b.click(); };
      const done = v => { document.removeEventListener("keydown", keyh); res(v); };
      $$("[data-l]", card).forEach(b => b.onclick = () => done(b.dataset.l));
      $("[data-quit]", card).onclick = () => done(null);
      document.addEventListener("keydown", keyh);
      host.replaceChildren(card);
    });
    if (letter === null) { live.close(); o.onQuit && o.onQuit(); return; }
    host.append(thinking(kids ? "Livri vérifie…" : "Correction…", kids));
    try { await live.send(letter); } catch (e) { return fail(e.message); }
  }
  if (quit) return;
  // fin : tout ce que la fonction a affiché après la dernière question
  let lastAsk = live.events.length - 1; while (lastAsk >= 0 && live.events[lastAsk].k !== "ask") lastAsk--;
  const text = live.text(lastAsk + 1), err = live.error();
  if (err || n === 0 || isOllamaError(text)) return fail(err || text || "Le quiz n'a pas pu être créé.");
  const m = (text.match(/score[^\d]*(\d+)\s*\/\s*(\d+)/i) || []), score = +m[1], total = +m[2];
  const ratio = total ? score / total : 0;
  const card = el(`<section class="card quiz-final ${kids ? "kids" : ""}">
    ${kids ? `<div class="res-mascot">${Art.mascot(ratio >= .6 ? "wow" : "happy", 120)}</div>` : ""}
    ${total ? `<div class="score-ring" style="--p:${ratio * 100}"><b>${score}</b><span>sur ${total}</span></div>` : ""}
    <div class="md">${md(text)}</div><div class="res-tools"></div></section>`);
  $(".res-tools", card).append(copyBtn(() => text));
  const again = el(`<button class="btn ${kids ? "kidbtn" : "primary"}" type="button">Refaire un quiz</button>`); again.onclick = () => o.retry && o.retry();
  $(".res-tools", card).append(again);
  host.replaceChildren(card);
  if (ratio >= (kids ? .6 : .8)) confetti(ratio === 1 ? 110 : 70);
  o.onFinish && o.onFinish({ score, total, text });
}

/* ---------- ACCUEIL ---------- */
function searchBox(host) {
  host.innerHTML = `<form class="searchbar" role="search"><span class="s-ico">${ico("search", 20)}</span><input type="search" placeholder="Un titre, un auteur, une envie de lecture…" aria-label="Rechercher un livre" autocomplete="off"><button class="btn primary sm" type="submit">Chercher</button><ul class="s-drop" hidden></ul></form>`;
  const f = $("form", host), i = $("input", host), d = $(".s-drop", host);
  const books = allBooks();
  const hits = () => { const q = norm(i.value.trim()); return q.length < 2 ? [] : books.filter(b => norm(b.titre).includes(q) || norm(b.auteur).includes(q)).slice(0, 6); };
  i.oninput = () => { const h = hits(); d.hidden = !h.length; d.innerHTML = h.map(b => `<li><a href="#/catalogue?q=${encodeURIComponent(b.titre)}"><b>${esc(b.titre)}</b><span>${esc(b.auteur)} · ${esc(cap(b.genre))}</span></a></li>`).join(""); };
  i.onblur = () => setTimeout(() => (d.hidden = true), 150);
  f.onsubmit = e => { e.preventDefault(); const q = i.value.trim(); if (!q) return; go(hits().length ? `/catalogue?q=${encodeURIComponent(q)}` : `/chat?q=${encodeURIComponent(q)}`); };
}

const FEATURES = [
  ["compass", "Recommandations", "Des idées selon ton genre et ton humeur.", "/reco"],
  ["quiz", "Quiz littéraires", "Teste-toi, 5 questions générées par l'IA.", "/quiz"],
  ["file", "Résumés", "Court, moyen ou détaillé.", "/resume"],
  ["quote", "Passages difficiles", "Colle un extrait, BookMate l'explique.", "/passage"],
  ["lang", "Traduction", "Français, anglais, arabe.", "/traduction"],
  ["library", "Ma bibliothèque", "Statuts, notes, livres terminés.", "/biblio"],
  ["eye", "Détective littéraire", "Retrouve un livre dont tu te souviens à moitié.", "/detective"],
  ["bell", "Rappels de lecture", "Un e-mail quotidien via Gmail.", "/rappels"],
  ["book-open", "Lire mes PDF", "Ouvre et lis tes livres PDF.", "/lire-pdf"],
];

async function pageHome(view) {
  const lib = await api("/api/library").catch(() => []);
  const all = allBooks(), seed = hash(new Date().toISOString().slice(0, 10));
  const picks = [...all].sort((a, b) => hash(a.titre + seed) - hash(b.titre + seed)).slice(0, 8);
  const reading = lib.filter(b => b.statut === "En cours");
  const next = reading.length ? reading : lib.filter(b => b.statut === "À lire").slice(0, 3);
  const done = lib.filter(b => b.statut === "Terminé").slice(-3).reverse();
  const acts = Activity.all().slice(0, 4);
  view.innerHTML = `
  <section class="hero">
    <div class="hero-copy"><h1>Bienvenue dans ton univers littéraire !</h1>
      <p>Un compagnon de lecture qui connaît les livres, répond à tes questions et t'aide à choisir la prochaine histoire.</p>
      <div id="home-search"></div>
      <div class="hero-cta"><a class="btn primary lg" href="#/chat">${ico("chat", 20)} Discuter avec BookMate AI</a></div></div>
    <div class="hero-art-wrap">${Art.hero()}</div>
  </section>
  <a class="kids-banner" href="#/kids"><span class="kb-m">${Art.mascot("happy", 86)}</span><span class="kb-t"><b>Kids Mode</b><span>L'espace magique des petits lecteurs : quiz, personnages, vocabulaire…</span></span><span class="kb-go">${ico("arrow", 22)}</span></a>
  <section class="block"><div class="block-head"><h2>${reading.length ? "Continuer ma lecture" : "Ma prochaine lecture"}</h2><a href="#/biblio">Ma bibliothèque</a></div>
    ${next.length ? `<div class="reading">${next.map(b => `<article class="card read-card">${cover(b.titre, b.auteur, "sm")}<div><h3>${esc(b.titre)}</h3><p class="muted">${esc(b.auteur)}</p><span class="pill ${b.statut === "En cours" ? "on" : ""}">${esc(b.statut)}</span><div class="row"><a class="btn ghost sm" href="#/questions?titre=${encodeURIComponent(b.titre)}">Poser une question</a><a class="btn ghost sm" href="#/resume?titre=${encodeURIComponent(b.titre)}">Résumé</a></div></div></article>`).join("")}</div>`
      : `<div class="card empty"><p>Aucun livre en cours pour l'instant.</p><a class="btn ghost" href="#/biblio">Ajouter un livre à ma bibliothèque</a></div>`}</section>
  <section class="block"><div class="block-head"><h2>Découvrir les livres</h2><a href="#/catalogue">Tout le catalogue (${all.length})</a></div>
    <div class="shelf">${picks.map(b => `<a class="shelf-item" href="#/catalogue?q=${encodeURIComponent(b.titre)}">${cover(b.titre, b.auteur)}<span class="chip">${esc(cap(b.genre))}</span></a>`).join("")}</div></section>
  <section class="block"><div class="block-head"><h2>Ce que BookMate sait faire</h2></div>
    <div class="feat-grid">${FEATURES.map(([i, t, d, h]) => `<a class="card feat" href="#${h}"><span class="f-ico">${ico(i, 24)}</span><h3>${t}</h3><p>${d}</p></a>`).join("")}</div></section>
  <section class="block"><div class="block-head"><h2>Mes activités récentes</h2></div>
    ${acts.length || done.length ? `<ul class="acts card">${acts.map(a => `<li><span class="a-ico">${ico(a.icon, 18)}</span><span>${esc(a.text)}</span><time>${rel(a.t)}</time></li>`).join("")}${done.map(b => `<li><span class="a-ico">${ico("check", 18)}</span><span>Terminé : ${esc(b.titre)}${b.note != null ? ` · note ${b.note}/10` : ""}</span><time>bibliothèque</time></li>`).join("")}</ul>` : `<div class="card empty"><p>Tes quiz, résumés et lectures terminées apparaîtront ici.</p></div>`}</section>`;
  searchBox($("#home-search", view));
}

/* ---------- CHAT ---------- */
const Convs = {
  k: "bm_convs",
  all() { try { return JSON.parse(localStorage.getItem(this.k)) || []; } catch { return []; } },
  save(a) { try { localStorage.setItem(this.k, JSON.stringify(a.slice(0, 40))); } catch {} },
};
function bubble(role, text) {
  const b = el(`<div class="msg ${role}"><span class="avatar">${role === "bot" ? Art.logo(26) : ico("user", 18)}</span><div class="bub"><div class="md"></div></div></div>`);
  const body = $(".md", b);
  if (role === "bot") { body.innerHTML = md(text); $(".bub", b).append(copyBtn(() => text)); } else body.innerHTML = `<p>${esc(text).replace(/\n/g, "<br>")}</p>`;
  return b;
}
const typing = () => el(`<div class="msg bot typing"><span class="avatar">${Art.logo(26)}</span><div class="bub"><b>BookMate réfléchit</b><span class="dots"><i></i><i></i><i></i></span></div></div>`);

function pageChat(view, params) {
  let convs = Convs.all(), cur = null, busy = false;
  const SUGG = [["Résume-moi Le Hobbit.", null], ["Explique-moi un personnage.", null], ["Génère un quiz littéraire.", "/quiz"], ["Recommande-moi un livre.", "/reco"]];
  view.innerHTML = `<div class="chatpage"><aside class="hist" id="hist"><button class="btn ghost" id="newchat" type="button">${ico("plus", 18)} Nouvelle conversation</button><ul id="hist-list"></ul></aside>
    <section class="conv"><header class="conv-head"><button class="btn-mini only-m" id="hist-toggle" type="button">${ico("clock", 16)}<span>Historique</span></button><strong>Discuter avec BookMate AI</strong></header>
    <div class="msgs" id="msgs" aria-live="polite"></div>
    <form class="composer" id="composer"><textarea id="inp" rows="1" placeholder="Pose ta question sur un livre, un auteur, une lecture…" aria-label="Ton message"></textarea><button class="send" type="submit" aria-label="Envoyer">${ico("send", 20)}</button></form></section></div>`;
  const msgs = $("#msgs"), inp = $("#inp"), list = $("#hist-list");
  const drawHist = () => { list.innerHTML = convs.map(c => `<li class="${cur && c.id === cur.id ? "on" : ""}"><button type="button" data-id="${c.id}">${esc(c.title)}</button><button class="x" type="button" data-del="${c.id}" aria-label="Supprimer">${ico("x", 14)}</button></li>`).join("") || `<li class="muted small">Aucune conversation.</li>`; };
  const empty = () => { msgs.innerHTML = `<div class="chat-empty">${Art.logo(54)}<h2>Que veux-tu lire aujourd'hui ?</h2><div class="sugg">${SUGG.map(([t, r], i) => `<button class="chip-btn" type="button" data-s="${i}">${esc(t)}${r ? ico("arrow", 14) : ""}</button>`).join("")}</div></div>`; };
  const open = c => { cur = c; msgs.replaceChildren(); if (!c || !c.messages.length) empty(); else c.messages.forEach(m => msgs.append(bubble(m.role, m.text))); msgs.scrollTop = msgs.scrollHeight; drawHist(); $("#hist").classList.remove("open"); };
  const fresh = () => { cur = { id: "c" + Date.now(), title: "Nouvelle conversation", messages: [] }; open(cur); };
  async function send(text) {
    text = text.trim(); if (!text || busy) return;
    if (!cur) fresh();
    if (!convs.includes(cur)) convs.unshift(cur);
    if (cur.messages.length === 0) cur.title = text.length > 38 ? text.slice(0, 38) + "…" : text;
    $(".chat-empty", msgs)?.remove();
    cur.messages.push({ role: "user", text }); msgs.append(bubble("user", text)); inp.value = ""; inp.style.height = "";
    const t = typing(); msgs.append(t); msgs.scrollTop = msgs.scrollHeight; busy = true; drawHist();
    try {
      const r = await api("/api/chat", { messages: cur.messages });
      t.remove();
      if (r.ok) { cur.messages.push({ role: "bot", text: r.text }); msgs.append(bubble("bot", r.text)); Activity.add("Discussion : " + cur.title, "chat"); }
      else msgs.append(el(`<div class="msg bot"><span class="avatar">${Art.logo(26)}</span><div class="bub error"><div class="md">${md(r.text)}</div><p class="hint">Vérifie qu'Ollama est lancé puis renvoie ton message.</p></div></div>`));
    } catch (e) { t.remove(); toast(e.message, "warn"); }
    busy = false; Convs.save(convs); drawHist(); msgs.scrollTop = msgs.scrollHeight;
  }
  $("#composer").onsubmit = e => { e.preventDefault(); send(inp.value); };
  inp.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(inp.value); } };
  inp.oninput = () => { inp.style.height = "auto"; inp.style.height = Math.min(inp.scrollHeight, 150) + "px"; };
  $("#newchat").onclick = fresh;
  $("#hist-toggle").onclick = () => $("#hist").classList.toggle("open");
  msgs.onclick = e => { const b = e.target.closest("[data-s]"); if (!b) return; const [t, r] = SUGG[+b.dataset.s]; r ? go(r) : send(t); };
  list.onclick = e => {
    const d = e.target.closest("[data-del]"), o = e.target.closest("[data-id]");
    if (d) { convs = convs.filter(c => c.id !== d.dataset.del); Convs.save(convs); if (cur && cur.id === d.dataset.del) fresh(); else drawHist(); }
    else if (o) open(convs.find(c => c.id === o.dataset.id));
  };
  fresh(); inp.focus();
  if (params.q) send(params.q);
}

/* ---------- DÉCOUVRIR ---------- */
function pageReco(view, p) {
  const cat = App.data.catalogue, hum = [...new Set(Object.values(cat).flat().map(b => b.humeur))].sort();
  toolPage(view, { icon: "compass", title: "Recommandations", sub: "Choisis un genre et une humeur : BookMate sélectionne dans son catalogue.", fn: "recommandations", submit: "Me recommander des livres", loading: "BookMate choisit pour toi…",
    fields: [
      { k: "genre", label: "Genre", type: "select", options: Object.keys(cat).map(g => ({ v: g, t: cap(g) })) },
      { k: "humeur", label: "Humeur recherchée", type: "select", options: [{ v: "peu importe", t: "Peu importe" }, ...hum.map(h => ({ v: h, t: cap(h) }))] },
      { k: "longueur", label: "Longueur", type: "select", options: ["peu importe", "court", "moyen", "long"].map(v => ({ v, t: cap(v) })) }],
    build: v => [v.genre, v.humeur, v.longueur], activity: v => `Recommandations en ${v.genre}` }, p);
}
/* Recherche d'auteur : le nom saisi est converti en numéro pour la vraie fonction recherche_auteur() */
async function pageAuteur(view, p) {
  const authors = await api("/api/authors").catch(() => []);
  const key = x => norm(x).replace(/[^a-z0-9]/g, "");
  const resolve = txt => {
    const k = key(txt);
    if (!k) throw new Error("Indique un nom d'auteur.");
    let hit = authors.map((a, i) => ({ a, i })).filter(({ a }) => key(a) === k);
    if (!hit.length) hit = authors.map((a, i) => ({ a, i })).filter(({ a }) => key(a).includes(k) || k.includes(key(a)));
    if (hit.length === 1) return String(hit[0].i + 1);
    if (hit.length > 1) throw new Error(`Plusieurs auteurs correspondent :\n\n${hit.map(h => `- ${h.a}`).join("\n")}\n\nPrécise le nom.`);
    throw new Error(`Aucun auteur « ${txt} » dans le catalogue.\n\nAuteurs disponibles :\n\n${authors.slice(0, 12).map(a => `- ${a}`).join("\n")}${authors.length > 12 ? "\n- …" : ""}`);
  };
  toolPage(view, { icon: "user", title: "Recherche d'auteur", sub: "Ses livres dans le catalogue, et ce que BookMate en dit.", fn: "recherche_auteur", submit: "Chercher cet auteur",
    fields: [{ k: "auteur", label: "Nom de l'auteur", ph: "Ex. J.R.R. Tolkien", list: "dl-auteurs", required: "Indique un nom." }], build: v => [resolve(v.auteur)], activity: v => `Recherche : ${v.auteur}` }, p);
  view.append(el(`<datalist id="dl-auteurs">${authors.map(a => `<option value="${esc(a)}">`).join("")}</datalist>`));
}

function pageCatalogue(view, p) {
  const cat = App.data.catalogue, books = allBooks();
  view.innerHTML = pageHead({ icon: "book", title: "Catalogue", sub: `${books.length} livres dans ${Object.keys(cat).length} genres.` }) +
    `<div class="filters"><div class="field grow"><label for="cq">Filtrer</label><input id="cq" type="search" placeholder="Titre ou auteur" autocomplete="off"></div></div><div class="chips" id="genres"></div><div class="grid-books" id="gb"></div><dialog id="bk"></dialog>`;
  let genre = "", q = p.q || ""; $("#cq").value = q;
  const draw = () => {
    $("#genres").innerHTML = ["", ...Object.keys(cat)].map(g => `<button class="chip-btn ${g === genre ? "on" : ""}" data-g="${g}" type="button">${g ? cap(g) : "Tous"}</button>`).join("");
    const nq = norm(q), l = books.filter(b => (!genre || b.genre === genre) && (!nq || norm(b.titre).includes(nq) || norm(b.auteur).includes(nq)));
    $("#gb").innerHTML = l.map(b => `<button class="bk" data-t="${esc(b.titre)}" type="button">${cover(b.titre, b.auteur)}<span class="bk-m">${esc(b.humeur)} · ${esc(b.longueur)}</span></button>`).join("") || `<div class="card empty"><p>Aucun livre ne correspond.</p><a class="btn ghost" href="#/chat?q=${encodeURIComponent(q)}">Demander à BookMate AI</a></div>`;
  };
  $("#cq").oninput = e => { q = e.target.value; draw(); };
  $("#genres").onclick = e => { const b = e.target.closest("[data-g]"); if (b) { genre = b.dataset.g; draw(); } };
  $("#gb").onclick = e => {
    const b = e.target.closest("[data-t]"); if (!b) return;
    const bk = books.find(x => x.titre === b.dataset.t), d = $("#bk"), t = encodeURIComponent(bk.titre);
    d.innerHTML = `<div class="dlg">${cover(bk.titre, bk.auteur, "lg")}<div><h2>${esc(bk.titre)}</h2><p class="muted">${esc(bk.auteur)}</p><p><span class="chip">${esc(cap(bk.genre))}</span> <span class="chip">${esc(bk.humeur)}</span> <span class="chip">${esc(bk.longueur)}</span></p>
      <div class="dlg-actions"><a class="btn ghost sm" href="#/resume?titre=${t}">Résumé</a><a class="btn ghost sm" href="#/quiz?titre=${t}">Quiz</a><a class="btn ghost sm" href="#/questions?titre=${t}">Poser une question</a><button class="btn primary sm" id="addlib" type="button">${ico("plus", 16)} Ajouter à ma bibliothèque</button></div></div><button class="dlg-x" type="button" aria-label="Fermer">${ico("x", 18)}</button></div>`;
    $(".dlg-x", d).onclick = () => d.close();
    $("#addlib", d).onclick = async () => { const m = await libRun(["1", bk.titre, bk.auteur, cap(bk.genre), "0"]); toast(m.msg, m.ok ? "ok" : "warn"); if (m.ok) d.close(); };
    d.onclick = ev => { if (ev.target === d) d.close(); };
    d.showModal();
  };
  draw();
}

/* ---------- APPRENDRE ---------- */
function pageResume(view, p) {
  toolPage(view, { icon: "file", title: "Résumé d'un livre", sub: "Choisis la longueur qui te convient.", fn: "resume", submit: "Résumer", loading: "BookMate rédige le résumé…",
    fields: [titleField(), { k: "niveau", label: "Longueur", type: "select", options: [{ v: "1", t: "Court (~100 mots)" }, { v: "2", t: "Moyen (~250 mots)" }, { v: "3", t: "Détaillé (~450 mots)" }] }],
    build: v => [v.titre, v.niveau], activity: v => `Résumé de ${v.titre}` }, p);
}
function pagePassage(view, p) {
  toolPage(view, { icon: "quote", title: "Expliquer un passage", sub: "Colle un extrait difficile : BookMate l'explique simplement.", fn: "expliquer_passage", submit: "Expliquer ce passage", loading: "BookMate lit le passage…",
    fields: [{ k: "passage", label: "Passage à expliquer", type: "textarea", rows: 8, ph: "Colle ici le texte…", required: "Colle un passage." }],
    build: v => [v.passage], activity: () => "Passage expliqué" }, p);
}
function pageTraduction(view, p) {
  toolPage(view, { icon: "lang", title: "Traduction littéraire", sub: "Une traduction fidèle au style et aux émotions du texte.", fn: "traduction", submit: "Traduire", loading: "BookMate traduit…",
    fields: [{ k: "texte", label: "Texte à traduire", type: "textarea", rows: 7, ph: "Colle ou écris ton texte…", required: "Indique un texte." },
      { k: "langue", label: "Traduire vers", type: "select", options: [{ v: "1", t: "Français" }, { v: "2", t: "Anglais" }, { v: "3", t: "Arabe" }] }],
    build: v => [v.texte, v.langue], activity: () => "Traduction" }, p);
}
const pageDetective = (view, p) => toolPage(view, { icon: "eye", title: "Détective littéraire", sub: "Décris une histoire dont tu te souviens à moitié : BookMate enquête.", fn: "detective", submit: "Lancer l'enquête", loading: "BookMate mène l'enquête…",
  fields: [{ k: "description", label: "Ce dont tu te souviens", type: "textarea", rows: 6, ph: "Un jeune sorcier, une école, un train à quai…", required: "Décris le livre." }], build: v => [v.description], activity: () => "Enquête littéraire" }, p);
const pageConseils = (view, p) => toolPage(view, { icon: "bulb", title: "Conseils de lecture", sub: "Des suggestions tirées de ce que tu as déjà dans ta bibliothèque.", fn: "conseils", submit: "Obtenir mes conseils", loading: "BookMate parcourt ta bibliothèque…", fields: [], build: () => [], activity: () => "Conseils de lecture" }, p);

function pageQuiz(view, p) {
  view.innerHTML = pageHead({ icon: "quiz", title: "Quiz littéraire", sub: "5 questions créées par l'IA. Chaque réponse est expliquée." }) + `<div class="tool"><form class="card form" novalidate>${fieldHTML(titleField())}<button class="btn primary" type="submit">Commencer le quiz</button></form><section class="out"></section></div>`;
  const form = $("form", view), out = $(".out", view); if (p.titre) form.elements.titre.value = p.titre;
  const start = () => {
    const v = readForm(form, [titleField()]); if (!v) return;
    runQuiz(out, new Live("quiz", [v.titre], false), { retry: start, onQuit: () => out.replaceChildren(), onFinish: r => Activity.add(`Quiz sur ${v.titre} : ${r.score}/${r.total}`, "quiz") });
  };
  form.onsubmit = e => { e.preventDefault(); start(); };
}

/* ---------- QUESTIONS RAG : sélection du PDF réel, jamais du catalogue LLM ---------- */
function pdfMenuChoice(live, selectedFile) {
  const lines = live.events.filter(e => e.k === "out").map(e => e.t).join("\n").split(/\r?\n/);
  const entries = [];
  for (const line of lines) {
    const m = line.match(/^\s*(\d+)\.\s+(.+?\.pdf)\s*$/i);
    if (m) entries.push({ n: m[1], file: m[2].trim() });
  }
  const key = s => String(s || "").normalize("NFC").toLocaleLowerCase("fr");
  const found = entries.find(x => key(x.file) === key(selectedFile));
  return found ? found.n : null;
}

async function beginPdfQuestions(fn, selectedFile, kids = false) {
  const live = new Live(fn, [], false);
  await live.start();
  if (live.status !== "waiting") {
    const err = live.error() || live.text() || "La sélection du PDF n'a pas été proposée par le serveur.";
    live.close(); throw new Error(err);
  }
  const n = pdfMenuChoice(live, selectedFile);
  if (!n) {
    live.close();
    throw new Error(`Le PDF « ${selectedFile} » n'apparaît pas dans la liste réellement proposée par le backend. Aucun autre livre ne sera utilisé.`);
  }
  await live.send(n);
  if (live.status !== "waiting") {
    const err = live.error() || live.text() || "Le backend n'a pas accepté le PDF sélectionné.";
    live.close(); throw new Error(err);
  }
  return live;
}

async function pageQuestions(view, p) {
  const pdfs = await api("/api/adult/pdfs");
  const indexed = pdfs.filter(b => b.indexe);
  view.innerHTML = pageHead({ icon: "chat", title: "Questions sur un livre", sub: "Choisis un PDF indexé : les réponses restent limitées à ce document." }) +
    `<form class="card form inline" id="qs" novalidate>
      <div class="field"><label for="qpdf">PDF à utiliser</label><select id="qpdf" name="fichier" required>
        <option value="">Choisir un PDF indexé…</option>${indexed.map(b => `<option value="${esc(b.fichier)}">${esc(b.titre)} · ${esc(b.fichier)}</option>`).join("")}
      </select><span class="err" data-for="fichier" role="alert"></span></div>
      <button class="btn primary" type="submit">Commencer</button>
    </form>
    ${indexed.length ? "" : `<div class="card empty"><p>Aucun PDF général indexé n'est disponible pour les questions. Vérifie l'indexation des PDF dans le backend.</p></div>`}
    <section class="conv qa" id="qa" hidden><div class="msgs" id="qmsgs"></div><form class="composer" id="qc"><textarea id="qi" rows="1" placeholder="Ta question sur ce PDF…" aria-label="Ta question"></textarea><button class="send" type="submit" aria-label="Envoyer">${ico("send", 20)}</button></form></section>`;
  const form = $("#qs", view), qa = $("#qa", view), box = $("#qmsgs", view), qi = $("#qi", view);
  let live = null, busy = false, chosen = "";
  if (p.fichier && indexed.some(b => b.fichier === p.fichier)) form.elements.fichier.value = p.fichier;
  onLeave(() => live && live.close());
  form.onsubmit = async e => {
    e.preventDefault();
    const fichier = form.elements.fichier.value;
    if (!fichier) { $(".err[data-for=fichier]", form).textContent = "Choisis un PDF dans la liste."; return; }
    if (!indexed.some(b => b.fichier === fichier)) { $(".err[data-for=fichier]", form).textContent = "Ce PDF n'est pas indexé."; return; }
    busy = true; chosen = fichier; live?.close(); live = null;
    box.replaceChildren(thinking("BookMate prépare le document sélectionné…")); qa.hidden = false;
    try {
      live = await beginPdfQuestions("questions_livre", fichier);
      box.replaceChildren(el(`<div class="sys-note">${ico("book", 16)} PDF sélectionné : <b>${esc(fichier)}</b></div>`), bubble("bot", `Je répondrai uniquement à partir du PDF **${fichier}**. Pose ta question.`));
      form.elements.fichier.disabled = true;
      qi.focus();
    } catch (er) { box.replaceChildren(errorCard(er.message)); qa.hidden = true; }
    finally { busy = false; }
  };
  const ask = async () => {
    const q = qi.value.trim(); if (!q || busy || !live || live.status !== "waiting") return;
    busy = true; box.append(bubble("user", q)); qi.value = ""; const t = typing(); box.append(t); box.scrollTop = box.scrollHeight;
    const from = live.events.length;
    try {
      await live.send(q); t.remove();
      const added = live.events.slice(from).filter(e => e.k === "out").map(e => e.t).join("\n");
      const answer = added.match(/BookMate AI\s*:\s*([\s\S]*)/i)?.[1]?.trim() || added.trim();
      if (answer) box.append(bubble("bot", answer));
      if (live.error()) box.append(errorCard(live.error()));
      if (live.status === "done" || live.status === "error") {
        box.append(el(`<div class="sys-note">La session de questions est terminée. Sélectionne de nouveau le PDF pour recommencer.</div>`));
        form.elements.fichier.disabled = false; live.close(); live = null;
      }
      Activity.add(`Question sur ${chosen}`, "chat");
    } catch (er) { t.remove(); box.append(errorCard(er.message)); }
    finally { busy = false; box.scrollTop = box.scrollHeight; }
  };
  $("#qc", view).onsubmit = e => { e.preventDefault(); ask(); };
  qi.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); } };
}

/* ---------- BIBLIOTHÈQUE (pilote gestion_bibliotheque réelle) ---------- */
async function libRun(inputs) {
  try {
    const live = new Live("gestion_bibliotheque", inputs, true); await live.start();
    const msg = live.events.filter(e => e.k === "out").map(e => e.t.trim()).filter(t => t && !/MA BIBLIOTHEQUE|^Retour au menu/.test(t)).join(" ");
    return { ok: /succès|supprimé|modifié|enregistrée/.test(msg), msg: msg || "Aucun message." };
  } catch (e) { return { ok: false, msg: e.message }; }
}
const STATUTS = [["À lire", "1"], ["En cours", "2"], ["Terminé", "3"]];

async function pageBiblio(view) {
  let lib = await api("/api/library"), filtre = "", q = "";
  view.innerHTML = pageHead({ icon: "library", title: "Ma bibliothèque", sub: "Tes livres, leur statut de lecture et tes notes." }) + `<div id="stats" class="stats"></div>
    <details class="card add"><summary>${ico("plus", 18)} Ajouter un livre</summary><form id="addf" class="form inline" novalidate>${fieldHTML({ k: "titre", label: "Titre", list: "dl-titres", required: true })}${fieldHTML({ k: "auteur", label: "Auteur", required: true })}${fieldHTML({ k: "genre", label: "Genre", required: true, ph: "Fantasy, Romance…" })}<button class="btn primary" type="submit">Ajouter</button></form></details>
    <div class="filters"><div class="field grow"><label for="bq">Rechercher</label><input id="bq" type="search" placeholder="Titre, auteur ou genre" autocomplete="off"></div></div>
    <div class="chips" id="tabs"></div><div id="books" class="books"></div><dialog id="bk"></dialog>`;
  const kk = t => norm(t || "").replace(/[^a-z0-9]/g, "");   // sans accents, majuscules ni ponctuation : « jrr tolkien » trouve « J.R.R. Tolkien »
  const found = b => { const h = kk(`${b.titre} ${b.auteur} ${b.genre}`); return q.trim().split(/\s+/).map(kk).filter(Boolean).every(t => h.includes(t)); };
  const reload = async () => { lib = await api("/api/library"); draw(); };
  const draw = () => {
    const notes = lib.filter(b => b.note != null).map(b => +b.note), moy = notes.length ? (notes.reduce((a, b) => a + b, 0) / notes.length).toFixed(1) : "–";
    $("#stats").innerHTML = [["Livres", lib.length], ["En cours", lib.filter(b => b.statut === "En cours").length], ["Terminés", lib.filter(b => b.statut === "Terminé").length], ["Note moyenne", moy]].map(([l, v]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("");
    $("#tabs").innerHTML = ["", "En cours", "À lire", "Terminé"].map(s => `<button class="chip-btn ${s === filtre ? "on" : ""}" data-f="${s}" type="button">${s || "Tous"}</button>`).join("");
    const rows = lib.map((b, i) => ({ b, i })).filter(({ b }) => (!filtre || b.statut === filtre) && found(b));
    $("#books").innerHTML = rows.map(({ b, i }) => `<article class="card book" data-i="${i}" data-t="${esc(b.titre)}">${cover(b.titre, "", "sm")}<div class="b-main"><h3>${esc(b.titre)}</h3><p class="muted">${esc(b.auteur || "Auteur inconnu")} · ${esc(b.genre || "Genre non précisé")}</p>
      <div class="seg" role="group" aria-label="Statut">${STATUTS.map(([s, k]) => `<button type="button" class="${(b.statut || "À lire") === s ? "on" : ""}" data-st="${k}">${s}</button>`).join("")}</div></div>
      <div class="b-side"><label class="note"><span>Note /10</span><input type="number" min="0" max="10" step="0.5" value="${b.note ?? ""}" placeholder="–" aria-label="Note sur 10"></label><button class="btn-mini" data-rate type="button">${ico("star", 15)}<span>Noter</span></button><button class="btn-mini" data-edit type="button">${ico("edit", 15)}<span>Modifier</span></button><button class="btn-mini danger" data-del type="button" aria-label="Supprimer">${ico("trash", 15)}</button></div></article>`).join("") || `<div class="card empty"><p>Rien ici pour le moment.</p></div>`;
  };
  async function guarded(card, fn) {   // vérifie que l'index correspond toujours au bon livre avant d'agir
    const i = +card.dataset.i, fresh = await api("/api/library");
    if (!fresh[i] || fresh[i].titre !== card.dataset.t) { lib = fresh; draw(); return toast("La bibliothèque a changé, rechargée.", "warn"); }
    const m = await fn(i + 1); toast(m.msg, m.ok ? "ok" : "warn"); await reload();
  }
  $("#tabs").onclick = e => { const b = e.target.closest("[data-f]"); if (b) { filtre = b.dataset.f; draw(); } };
  $("#bq").oninput = e => { q = e.target.value; draw(); };
  const edit = c => {   // modification d'un livre (titre, auteur, genre) ; statut et note sont conservés
    const i = +c.dataset.i, b = lib[i], d = $("#bk"), F = ["titre", "auteur", "genre"];
    d.innerHTML = `<div class="dlg"><div><h2>Modifier le livre</h2><form id="editf" class="form" novalidate>${F.map(k => fieldHTML({ k, label: cap(k), required: true })).join("")}<div class="dlg-actions"><button class="btn primary sm" type="submit">Enregistrer</button><button class="btn ghost sm" type="button" data-cancel>Annuler</button></div></form></div><button class="dlg-x" type="button" aria-label="Fermer">${ico("x", 18)}</button></div>`;
    const f = $("#editf", d); F.forEach(k => { f.elements[k].value = b[k] || ""; });
    $(".dlg-x", d).onclick = $("[data-cancel]", d).onclick = () => d.close();
    d.onclick = ev => { if (ev.target === d) d.close(); };
    f.onsubmit = async ev => {
      ev.preventDefault(); const v = readForm(f, F.map(k => ({ k, required: true }))); if (!v) return;
      try { const m = await api("/api/library/edit", { index: i, titre_actuel: b.titre, ...v }); toast(m.msg, "ok"); d.close(); await reload(); }
      catch (er) { toast(er.message, "warn"); await reload(); }
    };
    d.showModal();
  };
  $("#books").onclick = e => {
    const c = e.target.closest(".book"); if (!c) return;
    const st = e.target.closest("[data-st]"), rate = e.target.closest("[data-rate]"), del = e.target.closest("[data-del]");
    if (e.target.closest("[data-edit]")) edit(c);
    else if (st) guarded(c, n => libRun(["4", n, st.dataset.st, "0"]));
    else if (rate) { const v = $("input", c).value.trim(); if (v === "" || isNaN(+v) || +v < 0 || +v > 10) return toast("Entre une note entre 0 et 10.", "warn"); guarded(c, n => libRun(["5", n, v, "0"])); }
    else if (del && confirm(`Supprimer « ${c.dataset.t} » de ta bibliothèque ?`)) guarded(c, n => libRun(["3", n, "0"]));
  };
  $("#addf").onsubmit = async e => {
    e.preventDefault(); const F = ["titre", "auteur", "genre"].map(k => ({ k, required: true })), v = readForm(e.target, F); if (!v) return;
    const m = await libRun(["1", v.titre, v.auteur, v.genre, "0"]); toast(m.msg, m.ok ? "ok" : "warn");
    if (m.ok) { e.target.reset(); await reload(); }
  };
  draw();
}

/* ---------- MON ESPACE ---------- */
async function pageProfil(view, p) {
  const lib = await api("/api/library").catch(() => []);
  const by = k => Object.entries(lib.reduce((a, b) => (b[k] && (a[b[k].replace(/[.\s]+$/, "")] = (a[b[k].replace(/[.\s]+$/, "")] || 0) + 1), a), {})).sort((a, b) => b[1] - a[1]).slice(0, 4);
  const genres = by("genre"), max = genres[0] ? genres[0][1] : 1;
  toolPage(view, { icon: "user", title: "Profil de lecteur", sub: "Ce que ta bibliothèque dit de tes goûts.", fn: "profil", submit: "Analyser mon profil avec BookMate", loading: "BookMate analyse tes lectures…", fields: [], build: () => [], activity: () => "Profil de lecteur analysé" }, p);
  $(".tool", view).insertAdjacentHTML("beforebegin", `<section class="card genres"><h3>Tes genres</h3>${genres.length ? genres.map(([g, n]) => `<div class="bar"><span>${esc(g)}</span><i style="--w:${(n / max) * 100}%"></i><b>${n}</b></div>`).join("") : `<p class="muted">Ajoute des livres pour voir tes genres.</p>`}</section>`);
}


async function pageRappels(view) {
  const [lib, list] = await Promise.all([
    api("/api/library").catch(() => []),
    api("/api/reminders").catch(() => [])
  ]);

  const F = [
    { k: "email", label: "Adresse Gmail", type: "email", ph: "toi@gmail.com", required: "Indique ton adresse e-mail." },
    { k: "livre", label: "Livre actuel", list: "dl-lib", ph: "Le livre que tu lis en ce moment", required: "Indique ton livre." },
    { k: "pages", label: "Objectif : pages par jour", type: "number", attrs: 'min="1" step="1"', ph: "10", required: "Indique un nombre de pages." },
    { k: "heure", label: "Heure du rappel", type: "time", required: "Choisis une heure." }
  ];

  view.innerHTML =
    pageHead({
      icon: "bell",
      title: "Rappels quotidiens",
      sub: "Un e-mail chaque jour à l'heure choisie, envoyé via ton compte Gmail."
    }) +
    `<datalist id="dl-lib">${lib.map(b => `<option value="${esc(b.titre)}">`).join("")}</datalist>
    <div class="tool">
      <form class="card form" novalidate>
        ${F.map(fieldHTML).join("")}
        <button class="btn primary" type="submit">Enregistrer mon rappel</button>
      </form>
      <section class="out" id="rout"></section>
    </div>
    <section class="block">
      <div class="block-head"><h2>Rappels enregistrés</h2></div>
      <div id="rlist"></div>
    </section>`;

  const form = $("form", view);
  const out = $("#rout");

  const draw = l => {
    $("#rlist").innerHTML = l.length
      ? `<div class="reminders">
          ${l.map(u => `
            <article class="card rem">
              <span class="f-ico">${ico("bell", 22)}</span>
              <div>
                <b>${esc(u.livre)}</b>
                <p class="muted">${esc(u.email)}</p>
                <p>${esc(u.pages_par_jour)} pages par jour · ${esc(u.heure)}</p>
                <div style="display:flex; gap:10px; margin-top:12px; flex-wrap:wrap;">
                  <button class="btn ghost sm" type="button" data-edit="${esc(u.email)}">Modifier</button>
                  <button class="btn ghost sm" type="button" data-delete="${esc(u.email)}">Supprimer</button>
                </div>
              </div>
            </article>
          `).join("")}
        </div>
        <button class="btn ghost sm" id="sendnow" type="button">
          Envoyer les rappels maintenant
        </button>`
      : `<div class="card empty"><p>Aucun rappel pour le moment.</p></div>`;
  };

  draw(list);

  const refresh = async () => {
    const updated = await api("/api/reminders");
    draw(updated);
  };

  view.onclick = async e => {
    const edit = e.target.closest("[data-edit]");
    const del = e.target.closest("[data-delete]");

    // Modifier un rappel
    if (edit) {
      const email = edit.dataset.edit;

      const livre = prompt("Nouveau livre (laisser vide pour conserver l'ancien) :");
      if (livre === null) return;

      const pages = prompt("Nouveau nombre de pages (laisser vide pour conserver l'ancien) :");
      if (pages === null) return;

      const heure = prompt("Nouvelle heure HH:MM (laisser vide pour conserver l'ancienne) :");
      if (heure === null) return;

      if (pages.trim() && (!Number.isInteger(Number(pages)) || Number(pages) <= 0)) {
        toast("Le nombre de pages doit être positif.", "warn");
        return;
      }

      if (heure.trim() && !/^([01]\d|2[0-3]):[0-5]\d$/.test(heure.trim())) {
        toast("Format d'heure invalide. Exemple : 20:00", "warn");
        return;
      }

      out.replaceChildren(thinking("Modification du rappel…"));

      try {
        const live = new Live(
          "modifier_rappel",
          [email, livre, pages, heure],
          true
        );

        await live.start();
        const text = live.text();

        if (/modifié avec succès/i.test(text)) {
          out.replaceChildren(resultCard(text));
          await refresh();
          toast("Rappel modifié avec succès !", "ok");
        } else {
          out.replaceChildren(errorCard(text || live.error() || "Modification impossible."));
        }
      } catch (er) {
        out.replaceChildren(errorCard(er.message));
      }

      return;
    }

    // Supprimer un rappel
    if (del) {
      const email = del.dataset.delete;

      if (!confirm(`Supprimer le rappel de ${email} ?`)) return;

      out.replaceChildren(thinking("Suppression du rappel…"));

      try {
        const live = new Live(
          "supprimer_rappel",
          [email],
          true
        );

        await live.start();
        const text = live.text();

        if (/supprimé avec succès/i.test(text)) {
          out.replaceChildren(resultCard(text));
          await refresh();
          toast("Rappel supprimé !", "ok");
        } else {
          out.replaceChildren(errorCard(text || live.error() || "Suppression impossible."));
        }
      } catch (er) {
        out.replaceChildren(errorCard(er.message));
      }

      return;
    }

    // Envoyer tous les rappels immédiatement
    if (
      e.target.closest("#sendnow") &&
      confirm("Envoyer maintenant un e-mail à toutes les personnes enregistrées ?")
    ) {
      out.replaceChildren(thinking("Connexion à Gmail et envoi…"));

      try {
        const live = new Live("envoyer_tous_les_rappels", [], true);
        await live.start();
        out.replaceChildren(resultCard(live.text() || "Terminé."));
      } catch (er) {
        out.replaceChildren(errorCard(er.message));
      }
    }
  };

  // Enregistrer un nouveau rappel
  form.onsubmit = async e => {
    e.preventDefault();

    const v = readForm(form, F);
    if (!v) return;

    const btn = $('button[type=submit]', form);
    btn.disabled = true;

    try {
      const live = new Live(
        "configurer_rappel",
        [v.email, v.livre, v.pages, v.heure],
        true
      );

      await live.start();
      const text = live.result();

      if (/enregistré/i.test(text)) {
        out.replaceChildren(el(`
          <article class="card success">
            <span class="ok-ring">${ico("check", 34)}</span>
            <h3>C'est enregistré !</h3>
            <p><b>${esc(v.livre)}</b> · ${esc(v.pages)} pages par jour</p>
            <p class="muted">Rappel chaque jour à ${esc(v.heure)} sur ${esc(v.email)}.</p>
          </article>
        `));

        Activity.add(`Rappel quotidien configuré (${v.heure})`, "bell");
        await refresh();
        confetti(40);
      } else {
        out.replaceChildren(errorCard(text || live.error() || "Le rappel n'a pas pu être enregistré."));
      }
    } catch (er) {
      out.replaceChildren(errorCard(er.message));
    }

    btn.disabled = false;
  };
}


async function pageLirePdf(view) {
  view.innerHTML = pageHead({
    icon: "book-open",
    title: "Lire mes PDF",
    sub: "Bibliothèque de lecture de l'espace Grands."
  }) + `
    <section class="block">
      <div id="pdf-books" class="books">
        <div class="card empty">Chargement des livres...</div>
      </div>
    </section>
    <section id="pdf-reader"></section>
  `;

  const booksBox = $("#pdf-books", view);
  const reader = $("#pdf-reader", view);

  try {
    const books = await api("/api/adult/pdfs");

    if (!books.length) {
      booksBox.innerHTML =
        '<div class="card empty"><p>Aucun PDF dans le dossier livres_generaux.</p></div>';
      return;
    }

    booksBox.innerHTML = books.map((b, i) => `
      <article class="card book">
        <div class="b-main">
          <h3>${esc(b.titre)}</h3>
          <p class="muted">${b.pages} pages</p>
          <p class="muted">${b.indexe ? "Indexé pour la recherche" : "Pas encore indexé"}</p>
        </div>
        <button class="btn primary sm" type="button" data-open="${i}">
          Lire ce livre
        </button>
      </article>
    `).join("");

    booksBox.onclick = async e => {
      const btn = e.target.closest("[data-open]");
      if (!btn) return;

      const livre = books[Number(btn.dataset.open)];
      reader.innerHTML = '<div class="card empty">Chargement des parties...</div>';

      try {
        const data = await api(
          "/api/adult/pdf/sections?fichier=" + encodeURIComponent(livre.fichier)
        );

        if (!data.sections.length) {
          reader.innerHTML = '<div class="card empty">Aucune partie trouvée.</div>';
          return;
        }

        reader.innerHTML = `
          <section class="card">
            <h2>${esc(data.titre)}</h2>
            <label for="pdf-section">Choisir une partie</label>
            <select id="pdf-section" class="input">
              ${data.sections.map(s => `
                <option value="${esc(s.id)}">${esc(s.titre)}</option>
              `).join("")}
            </select>
            <div id="pdf-page"></div>
          </section>
        `;

        const sectionSelect = $("#pdf-section", reader);
        const pageBox = $("#pdf-page", reader);
        const progressKey = "bm_adult_pdf_progress_v1";
        const readProgress = () => {
          try { return JSON.parse(localStorage.getItem(progressKey) || "{}"); }
          catch { return {}; }
        };
        const saveProgress = () => {
          try {
            const all = readProgress();
            all[livre.fichier] = { section: currentSection, page: currentPage, updated_at: Date.now() };
            localStorage.setItem(progressKey, JSON.stringify(all));
          } catch { /* stockage navigateur indisponible : la lecture continue */ }
        };
        const saved = readProgress()[livre.fichier] || {};
        if (saved.section && [...sectionSelect.options].some(o => o.value === saved.section)) {
          sectionSelect.value = saved.section;
        }
        let currentPage = Number.isInteger(saved.page) && saved.page > 0 ? saved.page : 1;
        let totalPages = 1;
        let currentSection = sectionSelect.value;

        const showPage = async () => {
          const sectionInfo = data.sections.find(s => s.id === currentSection);
          const sectionTotal = sectionInfo ? Number(sectionInfo.total || (sectionInfo.fin - sectionInfo.debut + 1)) : 1;
          if (!Number.isInteger(currentPage) || currentPage < 1 || currentPage > sectionTotal) currentPage = 1;
          pageBox.innerHTML = '<p>Chargement de la page...</p>';

          const url =
            "/api/adult/pdf/page?fichier=" + encodeURIComponent(livre.fichier) +
            "&section=" + encodeURIComponent(currentSection) +
            "&page=" + currentPage;

          const p = await api(url);
          totalPages = p.total_section;
          if (currentPage > totalPages) currentPage = 1;
          saveProgress();

          pageBox.innerHTML = `
          <h3>${esc(p.section)}</h3>
          <p class="muted">Page ${p.page} / ${p.total_section}</p>

          <div class="pdf-text" style="
          white-space: pre-wrap;
          line-height: 1.8;
          padding: 20px;
          margin: 20px 0;
          background: var(--surface);
          border-radius: 10px;
          ">${esc(p.texte || "Aucun texte détecté sur cette page.")}</div>
          <div class="dlg-actions">
          <button class="btn ghost sm" id="pdf-prev" type="button"
          ${currentPage <= 1 ? "disabled" : ""}>Précédent</button>
          <button class="btn primary sm" id="pdf-next" type="button"
          ${currentPage >= totalPages ? "disabled" : ""}>Suivant</button>
  </div>
`;  

          $("#pdf-prev", pageBox).onclick = () => {
            if (currentPage > 1) {
              currentPage--;
              showPage();
            }
          };

          $("#pdf-next", pageBox).onclick = () => {
            if (currentPage < totalPages) {
              currentPage++;
              showPage();
            }
          };
        };

        sectionSelect.onchange = () => {
          currentSection = sectionSelect.value;
          currentPage = 1;
          saveProgress();
          showPage();
        };

        await showPage();

      } catch (er) {
        reader.innerHTML = `<div class="card empty">${esc(er.message)}</div>`;
      }
    };

  } catch (er) {
    booksBox.innerHTML =
      `<div class="card empty">${esc(er.message)}</div>`;
  }
}

/* ---------- PROFILS INDIVIDUELS ESPACE ADULTE ---------- */


async function pageProfilsAdultes(view) {

    view.innerHTML = pageHead({
        icon: "user",
        title: "Qui va lire aujourd'hui ?",
        sub: "Choisis ton profil pour retrouver ton espace personnel."
    }) + `
        <section class="block">
            <div class="block-head">
                <h2>Mes profils</h2>
            </div>
            <div class="grid-cards" id="adult-profiles-list">
                <article class="card"><p>Chargement...</p></article>
            </div>
        </section>

        <section class="block">
            <div class="block-head">
                <h2>Créer un nouveau profil</h2>
            </div>
            <form class="card form" id="adult-profile-form">
                <div class="field">
                    <label for="adult-name">Nom du profil</label>
                    <input type="text" id="adult-name" name="name"
                        placeholder="Exemple : Dorra" maxlength="20" required>
                </div>

                <div class="field">
                    <label for="adult-pin">Code PIN (4 chiffres)</label>
                    <input type="password" id="adult-pin" name="pin"
                        inputmode="numeric" maxlength="4"
                        pattern="[0-9]{4}" required>
                </div>

                <button class="btn primary" type="submit">Créer mon profil</button>
                <p id="adult-profile-message" class="hint"></p>
            </form>
        </section>
    `;

    const list = $("#adult-profiles-list", view);
    const form = $("#adult-profile-form", view);
    const message = $("#adult-profile-message", view);

    async function chargerProfils() {
        try {
            const profiles = await api("/api/adult/profiles");

            if (!profiles.length) {
                list.innerHTML = `
                    <article class="card">
                        <p>Aucun profil créé pour le moment.</p>
                    </article>`;
                return;
            }

            list.innerHTML = profiles.map(p => `
                <article class="card profile-card">
                    <div class="profile-avatar">${ico("user", 30)}</div>
                    <h3>${esc(p.nom)}</h3>
                    <p class="hint">Mon espace personnel</p>
                    <button class="btn primary open-adult-profile"
                        type="button" data-name="${esc(p.nom)}">
                        Ouvrir mon profil
                    </button>
                </article>
            `).join("");

            $$(".open-adult-profile", list).forEach(button => {
                button.addEventListener("click", async () => {
                    const nom = button.dataset.name;
                    const pin = prompt(`Entre le code PIN de ${nom} :`);

                    if (pin === null) return;

                    if (!/^\d{4}$/.test(pin)) {
                        toast("Le PIN doit contenir 4 chiffres.", "error");
                        return;
                    }

                    button.disabled = true;

                    try {
                        const result = await api(
                            "/api/adult/profiles/select",
                            { nom, pin }
                        );

                        if (!result.token) {
                            throw new Error("Token de connexion absent.");
                        }

                        localStorage.setItem("bm_adult_token", result.token);
                        localStorage.setItem("bm_adult_profile_name", result.nom);

                        toast(`Bienvenue ${result.nom} !`);
                        go("/");
                    } catch (error) {
                        toast(error.message, "error");
                        button.disabled = false;
                    }
                });
            });

        } catch (error) {
            list.innerHTML = `
                <article class="card result error">
                    <strong>Impossible de charger les profils.</strong>
                    <p>${esc(error.message)}</p>
                </article>`;
        }
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const nom = form.elements.name.value.trim();
        const pin = form.elements.pin.value.trim();

        if (!/^\d{4}$/.test(pin)) {
            toast("Le PIN doit contenir 4 chiffres.", "error");
            return;
        }

        const button = $("button[type=submit]", form);
        button.disabled = true;
        message.textContent = "Création du profil...";

        try {
            const result = await api("/api/adult/profiles", { nom, pin });

            if (!result.token) {
                throw new Error("Token de connexion absent.");
            }

            localStorage.setItem("bm_adult_token", result.token);
            localStorage.setItem("bm_adult_profile_name", result.nom);

            toast(`Bienvenue ${result.nom} !`);
            go("/");

        } catch (error) {
            message.textContent = error.message;
            toast(error.message, "error");
        } finally {
            button.disabled = false;
        }
    });

    await chargerProfils();
}
