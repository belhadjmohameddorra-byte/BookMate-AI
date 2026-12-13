/* Illustrations SVG originales : logo, scène d'accueil, mascotte Livri */
const Art = {
  logo(s = 34) {
    return `<svg width="${s}" height="${s}" viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B7A2E0"/><stop offset="1" stop-color="#7C63B0"/></linearGradient></defs><path d="M5 12c7-2 14-1 19 3v22c-5-4-12-5-19-3z" fill="url(#lg)"/><path d="M43 12c-7-2-14-1-19 3v22c5-4 12-5 19-3z" fill="#F6DCE5" stroke="#9B83C9" stroke-width="1.5"/><path d="M36 2.5l1.7 4.6 4.6 1.7-4.6 1.7L36 15l-1.7-4.5-4.6-1.7 4.6-1.7z" fill="#FFC94D"/></svg>`;
  },

  spark(x, y, s, fill, cls = "") {
    return `<path class="${cls}" transform="translate(${x} ${y}) scale(${s})" d="M0-10 2.6-2.6 10 0 2.6 2.6 0 10-2.6 2.6-10 0-2.6-2.6z" fill="${fill}"/>`;
  },

  hero() {
    const book = (y, w, x, fill, rot, line) => `<g transform="rotate(${rot} ${x + w / 2} ${y + 26})">
      <rect x="${x}" y="${y}" width="${w}" height="52" rx="10" fill="${fill}"/>
      <rect x="${x + w - 26}" y="${y + 6}" width="20" height="40" rx="5" fill="#FFF9F0"/>
      <rect x="${x + 18}" y="${y + 15}" width="${w * 0.42}" height="6" rx="3" fill="${line}"/>
      <rect x="${x + 18}" y="${y + 29}" width="${w * 0.24}" height="6" rx="3" fill="${line}" opacity=".6"/></g>`;
    return `<svg class="hero-art" viewBox="0 0 520 440" role="img" aria-label="Une pile de livres d'où s'échappent des étincelles">
      <circle cx="262" cy="236" r="192" fill="#E9E1FA"/>
      <circle cx="410" cy="104" r="44" fill="#F6DCE5"/><circle cx="426" cy="94" r="38" fill="#FFF9F0"/>
      <g class="float-a">
        ${book(318, 330, 96, "#9B83C9", -2, "#F6DCE5")}
        ${book(266, 276, 132, "#F6B8CF", 3, "#FFF9F0")}
        ${book(214, 298, 112, "#A9CBEF", -3, "#FFF9F0")}
        <g transform="translate(262 196)">
          <path d="M0 0C-26-18-74-18-98 0V8C-74-8-26-8 0 12z" fill="#FFF9F0" stroke="#C9B9E6" stroke-width="2"/>
          <path d="M0 0C26-18 74-18 98 0V8C74-8 26-8 0 12z" fill="#FFFFFF" stroke="#C9B9E6" stroke-width="2"/>
          <path d="M-84 -4C-60-14-30-14-8 -2M84 -4C60-14 30-14 8 -2" stroke="#E2D8F4" stroke-width="3" fill="none" stroke-linecap="round"/>
        </g>
      </g>
      <path class="trail" d="M262 188C250 140 300 120 288 70" stroke="#9B83C9" stroke-width="2.5" fill="none" stroke-dasharray="2 9" stroke-linecap="round"/>
      ${Art.spark(288, 64, 1.5, "#FFC94D", "twinkle")}
      ${Art.spark(214, 112, 1.0, "#9B83C9", "twinkle d2")}
      ${Art.spark(348, 150, 0.9, "#F29BBA", "twinkle d3")}
      ${Art.spark(160, 168, 0.7, "#FFC94D", "twinkle d4")}
      ${Art.spark(400, 250, 0.7, "#9B83C9", "twinkle d2")}
    </svg>`;
  },

  /* Livri : petit livre magique aux yeux expressifs. mood: happy | wow | oops */
  mascot(mood = "happy", size = 150) {
    const mouth = {
      happy: `<path d="M72 108q12 12 24 0" stroke="#4A3F6B" stroke-width="3.5" fill="none" stroke-linecap="round"/>`,
      wow: `<ellipse cx="84" cy="111" rx="7" ry="9" fill="#4A3F6B"/><ellipse cx="84" cy="115" rx="4" ry="4" fill="#FF8FB1"/>`,
      oops: `<path d="M73 114q5-6 11 0t11 0" stroke="#4A3F6B" stroke-width="3.5" fill="none" stroke-linecap="round"/>`,
    }[mood] || "";
    const brows = mood === "oops" ? `<path d="M56 66l16 5M112 66l-16 5" stroke="#4A3F6B" stroke-width="3" stroke-linecap="round"/>` : "";
    return `<svg class="mascot mascot-${mood}" width="${size}" height="${size * 1.06}" viewBox="0 0 160 170" role="img" aria-label="Livri, la mascotte de BookMate Kids">
      <defs><linearGradient id="kg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFB3D1"/><stop offset="1" stop-color="#C9B6F2"/></linearGradient></defs>
      <ellipse cx="82" cy="162" rx="40" ry="6" fill="#4A3F6B" opacity=".12"/>
      <g class="m-body">
        <path class="m-flap" d="M52 36c-8-16 6-24 18-14z" fill="#FFF3C4" stroke="#F2D98A" stroke-width="2"/>
        <path class="m-flap r" d="M108 36c8-16-6-24-18-14z" fill="#FFF3C4" stroke="#F2D98A" stroke-width="2"/>
        <rect x="42" y="42" width="92" height="112" rx="16" fill="#FFF3C4"/>
        <rect x="34" y="34" width="92" height="112" rx="16" fill="url(#kg)"/>
        <rect x="34" y="34" width="15" height="112" rx="9" fill="#F08CB4" opacity=".75"/>
        <circle cx="30" cy="100" r="8" fill="#F08CB4"/>
        <circle class="m-wave" cx="130" cy="100" r="8" fill="#F08CB4"/>
        <g class="m-eyes">
          <circle cx="66" cy="84" r="14" fill="#fff"/><circle cx="102" cy="84" r="14" fill="#fff"/>
          <circle cx="68" cy="86" r="${mood === "wow" ? 9 : 7.5}" fill="#4A3F6B"/><circle cx="100" cy="86" r="${mood === "wow" ? 9 : 7.5}" fill="#4A3F6B"/>
          <circle cx="71" cy="82" r="2.8" fill="#fff"/><circle cx="103" cy="82" r="2.8" fill="#fff"/>
        </g>
        ${brows}
        <ellipse cx="53" cy="104" rx="7" ry="4.5" fill="#FF7FA8" opacity=".55"/><ellipse cx="115" cy="104" rx="7" ry="4.5" fill="#FF7FA8" opacity=".55"/>
        ${mouth}
        <path d="M120 40v22l7-5 7 5V40z" fill="#FFC94D"/>
      </g>
      <g class="m-star">${Art.spark(84, 12, 0.9, "#FFC94D")}</g>
    </svg>`;
  },

  /* Petits décors Kids */
  cloud(w = 120) {
    return `<svg width="${w}" viewBox="0 0 120 60" aria-hidden="true"><path d="M28 54a20 20 0 0 1 2-40 26 26 0 0 1 50-4 22 22 0 0 1 14 44z" fill="#fff"/></svg>`;
  },
  rainbow(w = 150) {
    const c = ["#FF9EBB", "#FFD36E", "#8FE0C0", "#8CCBF5", "#C6B2F2"];
    return `<svg width="${w}" viewBox="0 0 150 80" aria-hidden="true" fill="none" stroke-width="9" stroke-linecap="round">${c.map((k, i) => `<path d="M${14 + i * 9} 76a${61 - i * 9} ${61 - i * 9} 0 0 1 ${122 - i * 18} 0" stroke="${k}"/>`).join("")}</svg>`;
  },
};
