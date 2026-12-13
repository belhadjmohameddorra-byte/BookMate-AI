/* Noyau : utilitaires, client du pont Python, Markdown, confettis, toasts */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

/* ---------- icônes ---------- */
const ICONS = {
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  chat: "M21 11.5a8.4 8.4 0 0 1-9 8.4 8.6 8.6 0 0 1-3.7-.8L3 21l1.9-5.1A8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z",
  compass: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM16.2 7.8l-2.1 6.3-6.3 2.1 2.1-6.3z",
  book: "M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2zM22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z",
  library: "M4 4v16M8 8v12M12 6v14M16 6l4 14",
  user: "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
  bell: "M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.9 1.9 0 0 0 3.4 0",
  sparkles: "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM19 3v4M17 5h4",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3",
  send: "M22 2 11 13M22 2l-7 20-4-9-9-4z",
  copy: "M9 9h11a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2zM5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1",
  plus: "M12 5v14M5 12h14",
  trash: "M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6",
  check: "M20 6 9 17l-5-5",
  menu: "M4 6h16M4 12h16M4 18h16",
  x: "M18 6 6 18M6 6l12 12",
  star: "M12 2l3.1 6.3 6.9 1-5 4.8 1.2 6.9L12 17.800 5.800 21l1.200-6.900-5-4.800 6.900-1z",
  lang: "M5 8l6 6M4 14l6-6 2-3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6",
  bulb: "M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.700c.7.600 1 1.300 1 2.300h6c0-1 .3-1.700 1-2.300A7 7 0 0 0 12 2z",
  quiz: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM9.100 9a3 3 0 0 1 5.800 1c0 2-3 3-3 3M12 17h.01",
  edit: "M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h8",
  quote: "M3 21c3 0 7-1 7-8V5H4v6h4c0 3-1 4-5 4zM14 21c3 0 7-1 7-8V5h-6v6h4c0 3-1 4-5 4z",
  clock: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM12 6v6l4 2",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
  arrow: "M5 12h14M13 6l6 6-6 6",
  back: "M19 12H5M11 18l-6-6 6-6",
  gift: "M20 12v9H4v-9M2 7h20v5H2zM12 22V7M12 7H7.500a2.500 2.500 0 0 1 0-5C11 2 12 7 12 7zM12 7h4.500a2.500 2.500 0 0 0 0-5C13 2 12 7 12 7z",
};
const ico = (n, s = 20) => `<svg class="ico" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[n] || ""}"/></svg>`;

/* ---------- API ---------- */
/* Session enfant (profil + PIN) : le jeton n'est envoyé que sur les pages Kids */
const kidToken = () => { try { return sessionStorage.getItem("bm_kid_token") || ""; } catch { return ""; } };
function kidExpired() {
  try { sessionStorage.removeItem("bm_kid_token"); sessionStorage.removeItem("bm_kid_nom"); } catch {}
  if (location.hash === "#/kids") render(); else location.hash = "#/kids";
}


async function api(path, body) {
  const kids = location.hash.startsWith("#/kids");
  const tk = kids
    ? kidToken()
    : localStorage.getItem("bm_adult_token") || "";

  const h = kids
    ? (tk ? { "X-Kid-Token": tk } : {})
    : (tk ? { "X-Adult-Token": tk } : {});

  const r = await fetch(path, body === undefined
    ? { headers: h }
    : {
        method: "POST",
        headers: { "Content-Type": "application/json", ...h },
        body: JSON.stringify(body)
      });

  if (r.status === 401 && kids && tk) {
    kidExpired();
    throw new Error("Ta session a expiré.");
  }

  if (r.status === 401 && !kids && tk) {
    localStorage.removeItem("bm_adult_token");
    localStorage.removeItem("bm_adult_profile_name");
    throw new Error("Ta session adulte a expiré. Reconnecte-toi.");
  }

  if (!r.ok) {
    let d = "";
    try { d = (await r.json()).detail; } catch {}
    throw new Error(typeof d === "string" && d
      ? d
      : `Erreur serveur (${r.status})`);
  }

  return r.json();
}


/* Exécute une VRAIE fonction de bookmate.py (voir server.py) */
class Live {
  constructor(fn, inputs = [], strict = true) { Object.assign(this, { fn, inputs, strict, events: [], status: "running", cursor: 0, id: null }); }
  async start() { const r = await api("/api/run", { fn: this.fn, inputs: this.inputs.map(String), strict: this.strict }); this.id = r.id; return this.settle(); }
  async send(text) { this.status = "running"; await api(`/api/run/${this.id}/answer`, { text }); return this.settle(); }
  async settle() {
    for (;;) {
      const r = await api(`/api/run/${this.id}?after=${this.cursor}`);
      this.events.push(...r.events); this.cursor = r.next; this.status = r.status;
      if (r.status !== "running") return this;
      await sleep(400);
    }
  }
  text(from = 0) { return this.events.slice(from).filter(e => e.k === "out").map(e => e.t).join("\n").trim(); }
  /* Résultat réel : tout ce que la fonction affiche APRÈS sa dernière saisie (on masque les menus console) */
  result() { let i = -1; this.events.forEach((e, k) => { if (e.k === "in") i = k; }); return this.text(i + 1); }
  error() { const e = this.events.find(e => e.k === "err"); return e && e.t; }
  close() { if (this.id) fetch(`/api/run/${this.id}`, { method: "DELETE" }).catch(() => {}); }
}
const isOllamaError = t => /Erreur de connexion avec Ollama|Erreur Ollama|Erreur pendant/i.test(t || "");

/* ---------- Markdown léger (sans dépendance) ---------- */
function md(src) {
  const inline = s => s.replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*\w])\*(?!\s)([^*]+?)\*(?![*\w])/g, "$1<em>$2</em>");
  let out = "", list = null, para = [], code = false, buf = [];
  const fP = () => { if (para.length) { out += "<p>" + inline(para.join("<br>")) + "</p>"; para = []; } };
  const fL = () => { if (list) { out += `</${list}>`; list = null; } };
  for (const raw of esc(src).split("\n")) {
    let m;
    if (/^```/.test(raw)) { if (code) { out += "<pre><code>" + buf.join("\n") + "</code></pre>"; buf = []; code = false; } else { fP(); fL(); code = true; } continue; }
    if (code) { buf.push(raw); continue; }
    if (!raw.trim()) { fP(); fL(); continue; }
    if ((m = raw.match(/^\s*=+\s*(.+?)\s*=+\s*$/))) { fP(); fL(); out += `<h3>${inline(m[1])}</h3>`; continue; }
    if ((m = raw.match(/^(#{1,4})\s+(.*)$/))) { fP(); fL(); const n = m[1].length + 1; out += `<h${n}>${inline(m[2])}</h${n}>`; continue; }
    if (/^\s*([-*_])\1{2,}\s*$/.test(raw)) { fP(); fL(); out += "<hr>"; continue; }
    if ((m = raw.match(/^&gt;\s?(.*)$/))) { fP(); fL(); out += `<blockquote>${inline(m[1])}</blockquote>`; continue; }
    if ((m = raw.match(/^\s*[-*•]\s+(.*)$/))) { fP(); if (list !== "ul") { fL(); out += "<ul>"; list = "ul"; } out += `<li>${inline(m[1])}</li>`; continue; }
    if ((m = raw.match(/^\s*\d+[.)]\s+(.+)$/))) { fP(); if (list !== "ol") { fL(); out += "<ol>"; list = "ol"; } out += `<li>${inline(m[1])}</li>`; continue; }
    fL(); para.push(raw);
  }
  if (code) out += "<pre><code>" + buf.join("\n") + "</code></pre>";
  fP(); fL();
  return out;
}

/* ---------- copier ---------- */
async function copyText(text, btn) {
  try { await navigator.clipboard.writeText(text); }
  catch { const t = document.createElement("textarea"); t.value = text; document.body.append(t); t.select(); document.execCommand("copy"); t.remove(); }
  if (btn) { const old = btn.innerHTML; btn.innerHTML = ico("check", 16) + "<span>Copié</span>"; setTimeout(() => (btn.innerHTML = old), 1400); }
}
const copyBtn = (getText) => { const b = el(`<button class="btn-mini" type="button" aria-label="Copier">${ico("copy", 16)}<span>Copier</span></button>`); b.onclick = () => copyText(getText(), b); return b; };

/* ---------- toasts ---------- */
function toast(msg, kind = "ok") {
  const t = el(`<div class="toast ${kind}" role="status">${esc(msg)}</div>`);
  $("#toasts").append(t);
  setTimeout(() => t.classList.add("out"), 3200);
  setTimeout(() => t.remove(), 3700);
}

/* ---------- confettis (canvas, ~2 s, 110 particules max) ---------- */
function confetti(n = 90) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const c = $("#confetti"), x = c.getContext("2d");
  c.width = innerWidth; c.height = innerHeight;
  const cols = ["#FF8FB1", "#FFC94D", "#6CC3F5", "#5FD6A8", "#9B83C9", "#FFB3D1"];
  const ps = Array.from({ length: Math.min(n, 110) }, () => ({
    x: innerWidth / 2 + (Math.random() - .5) * 200, y: innerHeight * .35, vx: (Math.random() - .5) * 13, vy: -Math.random() * 13 - 3,
    s: 5 + Math.random() * 7, r: Math.random() * 6, vr: (Math.random() - .5) * .35, c: cols[(Math.random() * cols.length) | 0],
  }));
  let f = 0;
  (function tick() {
    x.clearRect(0, 0, c.width, c.height);
    for (const p of ps) { p.vy += .32; p.vx *= .992; p.x += p.vx; p.y += p.vy; p.r += p.vr; x.save(); x.translate(p.x, p.y); x.rotate(p.r); x.fillStyle = p.c; x.globalAlpha = Math.max(0, 1 - f / 125); x.fillRect(-p.s / 2, -p.s / 3, p.s, p.s * .6); x.restore(); }
    if (++f < 125) requestAnimationFrame(tick); else x.clearRect(0, 0, c.width, c.height);
  })();
}

/* ---------- indicateur « BookMate réfléchit… » ---------- */
function thinking(label = "BookMate réfléchit…", kids = false) {
  const t = el(`<div class="thinking ${kids ? "kids" : ""}" role="status" aria-live="polite">
    <span class="think-ico">${kids ? Art.mascot("happy", 54) : Art.logo(30)}</span>
    <span class="think-txt"><b>${esc(label)}</b><span class="dots"><i></i><i></i><i></i></span><small class="think-time"></small></span></div>`);
  const t0 = Date.now(), sm = $(".think-time", t);
  const iv = setInterval(() => { if (!t.isConnected) return clearInterval(iv); const s = ((Date.now() - t0) / 1000) | 0; sm.textContent = s >= 6 ? `${s} s : le modèle local travaille, un instant` : ""; }, 1000);
  return t;
}

/* ---------- journal d'activité local (navigateur) ---------- */
const Activity = {
  key: "bm_activity",
  all() { try { return JSON.parse(localStorage.getItem(this.key)) || []; } catch { return []; } },
  add(text, icon = "sparkles") { const a = this.all(); a.unshift({ text, icon, t: Date.now() }); try { localStorage.setItem(this.key, JSON.stringify(a.slice(0, 30))); } catch {} },
};
const rel = ts => { const m = ((Date.now() - ts) / 60000) | 0; return m < 1 ? "à l'instant" : m < 60 ? `il y a ${m} min` : m < 1440 ? `il y a ${(m / 60) | 0} h` : `il y a ${(m / 1440) | 0} j`; };

/* ---------- état partagé ---------- */
const App = { data: null, cleanups: [] };
const onLeave = fn => App.cleanups.push(fn);
const initials = s => String(s).split(/\s+/).slice(0, 2).map(w => w[0]).join("").toUpperCase();
const hash = s => [...String(s)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const COVERS = [["#9B83C9", "#C9B6F2"], ["#F29BBA", "#F6DCE5"], ["#7FB2E5", "#DDEBFA"], ["#E8A77C", "#FBE3C8"], ["#6FCBA8", "#D7F0E4"], ["#8C74BF", "#E9E1FA"]];
function cover(titre, auteur, extra = "") {
  const [a, b] = COVERS[hash(titre) % COVERS.length];
  return `<div class="cover ${extra}" style="--c1:${a};--c2:${b}"><span class="cover-t">${esc(titre)}</span><span class="cover-a">${esc(auteur || "")}</span></div>`;
}
