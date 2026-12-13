/* Compagnons de BookMate Kids : 10 petits personnages SVG.
   Les animations (apparition, flottement, mouvement propre à chaque animal) sont dans css/kids.css.
   Le numéro du compagnon est celui enregistré dans le profil de l'enfant (clé « personnage »). */
(function () {
  const INK = "#4A3F6B";
  const eyes = (lx, rx, y, r = 6) => `<g class="c-eyes"><circle cx="${lx}" cy="${y}" r="${r}" fill="${INK}"/><circle cx="${rx}" cy="${y}" r="${r}" fill="${INK}"/><circle cx="${lx + 2}" cy="${y - 2}" r="2" fill="#fff"/><circle cx="${rx + 2}" cy="${y - 2}" r="2" fill="#fff"/></g>`;
  const cheeks = (lx, rx, y) => `<ellipse cx="${lx}" cy="${y}" rx="7" ry="4.5" fill="#FF7FA8" opacity=".45"/><ellipse cx="${rx}" cy="${y}" rx="7" ry="4.5" fill="#FF7FA8" opacity=".45"/>`;
  const smile = (x, y, w = 8) => `<path d="M${x - w} ${y}q${w} ${w} ${2 * w} 0" stroke="${INK}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
  const nose = (x, y, rx = 6, ry = 4, fill = INK) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}"/>`;
  const star = (x, y, s, fill, d) => `<g transform="translate(${x} ${y}) scale(${s})"><path class="c-sp" style="--d:${d}s" d="M0-10 2.6-2.6 10 0 2.6 2.6 0 10-2.6 2.6-10 0-2.6-2.6z" fill="${fill}"/></g>`;

  const MAGIC = `<g class="c-magic">${star(24, 40, 1, "#FFC94D", 0)}${star(136, 32, 1.2, "#FF9EBB", .1)}${star(150, 88, .8, "#8CCBF5", .2)}${star(10, 96, .9, "#FF9EBB", .15)}${star(80, 10, 1, "#FFC94D", .05)}</g>`;

  const BODY = {
    /* 1 · Roux le renard : bouge les oreilles et la queue */
    1: `<g class="c-tail"><path d="M112 130c30-4 42-32 28-56-4 20-14 30-32 34z" fill="#F4A259"/><path d="M136 84c5 10 3 22-8 32 14-8 20-22 8-32z" fill="#FFF3E6"/></g>
      <ellipse cx="80" cy="128" rx="32" ry="22" fill="#F4A259"/><ellipse cx="80" cy="134" rx="18" ry="14" fill="#FFF3E6"/>
      <g class="c-head"><g class="c-ear l"><path d="M44 64 38 18l36 26z" fill="#F4A259"/><path d="M47 54l-2-22 17 14z" fill="${INK}" opacity=".7"/></g><g class="c-ear r"><path d="M116 64l6-46-36 26z" fill="#F4A259"/><path d="M113 54l2-22-17 14z" fill="${INK}" opacity=".7"/></g>
      <ellipse cx="80" cy="86" rx="42" ry="34" fill="#F4A259"/><path d="M40 92Q80 130 120 92Q80 106 40 92z" fill="#FFF3E6"/>${eyes(64, 96, 82)}${cheeks(52, 108, 96)}${nose(80, 95)}${smile(80, 101, 7)}</g>`,

    /* 2 · Lili la chouette : bat des ailes et penche la tête */
    2: `<g class="c-wing l"><ellipse cx="36" cy="108" rx="14" ry="28" fill="#9C6B45"/></g><g class="c-wing r"><ellipse cx="124" cy="108" rx="14" ry="28" fill="#9C6B45"/></g>
      <ellipse cx="80" cy="106" rx="42" ry="44" fill="#B58863"/><ellipse cx="80" cy="120" rx="25" ry="26" fill="#F3DFC1"/>
      <path d="M68 114q4 4 8 0M84 114q4 4 8 0M76 126q4 4 8 0" stroke="#D9BE96" stroke-width="2.5" fill="none" stroke-linecap="round"/>
      <path d="M62 150h10M88 150h10" stroke="#F4A259" stroke-width="5" stroke-linecap="round"/>
      <g class="c-head"><path d="M46 60 38 30l28 16z" fill="#9C6B45"/><path d="M114 60l8-30-28 16z" fill="#9C6B45"/><ellipse cx="80" cy="76" rx="40" ry="34" fill="#B58863"/>
      <circle cx="62" cy="76" r="17" fill="#F3DFC1"/><circle cx="98" cy="76" r="17" fill="#F3DFC1"/>
      <g class="c-eyes"><circle cx="62" cy="76" r="10" fill="#fff"/><circle cx="98" cy="76" r="10" fill="#fff"/><circle cx="63" cy="77" r="6" fill="${INK}"/><circle cx="97" cy="77" r="6" fill="${INK}"/><circle cx="65" cy="74" r="2" fill="#fff"/><circle cx="99" cy="74" r="2" fill="#fff"/></g>
      <path d="M73 86l7 11 7-11z" fill="#F4A259"/></g>`,

    /* 3 · Pandi le panda : fait un petit signe de la patte */
    3: `<ellipse cx="80" cy="124" rx="34" ry="28" fill="#fff"/><ellipse cx="56" cy="146" rx="14" ry="8" fill="#3D3550"/><ellipse cx="104" cy="146" rx="14" ry="8" fill="#3D3550"/>
      <ellipse cx="50" cy="118" rx="10" ry="19" fill="#3D3550" transform="rotate(18 50 118)"/>
      <g class="c-arm r"><ellipse cx="110" cy="116" rx="10" ry="19" fill="#3D3550" transform="rotate(-18 110 116)"/></g>
      <g class="c-head"><circle cx="50" cy="52" r="13" fill="#3D3550"/><circle cx="110" cy="52" r="13" fill="#3D3550"/><circle cx="80" cy="82" r="38" fill="#fff"/>
      <ellipse cx="63" cy="80" rx="10" ry="13" fill="#3D3550" transform="rotate(20 63 80)"/><ellipse cx="97" cy="80" rx="10" ry="13" fill="#3D3550" transform="rotate(-20 97 80)"/>
      <g class="c-eyes"><circle cx="63" cy="80" r="5" fill="#fff"/><circle cx="97" cy="80" r="5" fill="#fff"/><circle cx="64" cy="81" r="2.8" fill="${INK}"/><circle cx="96" cy="81" r="2.8" fill="${INK}"/></g>
      ${cheeks(50, 110, 97)}${nose(80, 93, 6, 4.5, "#3D3550")}${smile(80, 99, 7)}</g>`,

    /* 4 · Mimi le chat : la queue danse, une oreille frétille */
    4: `<path class="c-tail" d="M110 134c30 2 40-24 22-42" fill="none" stroke="#A7B4D1" stroke-width="12" stroke-linecap="round"/>
      <ellipse cx="80" cy="128" rx="32" ry="22" fill="#A7B4D1"/><ellipse cx="80" cy="134" rx="17" ry="14" fill="#E9EEF8"/>
      <g class="c-head"><g class="c-ear l"><path d="M46 66l-4-40 34 22z" fill="#A7B4D1"/><path d="M49 57l-2-22 15 12z" fill="#FFB7CC"/></g><g class="c-ear r"><path d="M114 66l4-40-34 22z" fill="#A7B4D1"/><path d="M111 57l2-22-15 12z" fill="#FFB7CC"/></g>
      <ellipse cx="80" cy="86" rx="40" ry="34" fill="#A7B4D1"/><path d="M72 58v10M80 56v12M88 58v10" stroke="#8795B8" stroke-width="3" stroke-linecap="round"/>
      ${eyes(64, 96, 84)}${cheeks(52, 108, 98)}<path d="M76 93h8l-4 5z" fill="#FF8FB1"/><path d="M80 98q-4 6-10 3M80 98q4 6 10 3" stroke="${INK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>
      <path d="M46 96l-20-4M46 102l-20 5M114 96l20-4M114 102l20 5" stroke="#8795B8" stroke-width="2" stroke-linecap="round"/></g>`,

    /* 5 · Simba le lion : gonfle sa crinière et rugit doucement */
    5: `<ellipse cx="80" cy="132" rx="28" ry="19" fill="#F8CE79"/><path d="M104 134c16 0 26-6 24-18" fill="none" stroke="#F8CE79" stroke-width="8" stroke-linecap="round"/><circle cx="128" cy="114" r="7" fill="#D98A32"/>
      <g class="c-head"><g class="c-mane"><circle cx="80" cy="84" r="52" fill="#E8A04A"/>${[0, 45, 90, 135, 180, 225, 270, 315].map(a => `<circle cx="${(80 + 48 * Math.cos(a * Math.PI / 180)).toFixed(1)}" cy="${(84 + 48 * Math.sin(a * Math.PI / 180)).toFixed(1)}" r="12" fill="#D98A32"/>`).join("")}</g>
      <circle cx="52" cy="56" r="11" fill="#F8CE79"/><circle cx="108" cy="56" r="11" fill="#F8CE79"/><circle cx="52" cy="57" r="5.5" fill="#FFB7CC"/><circle cx="108" cy="57" r="5.5" fill="#FFB7CC"/>
      <circle cx="80" cy="86" r="34" fill="#F8CE79"/><ellipse cx="80" cy="98" rx="17" ry="12" fill="#FFF1CC"/>${eyes(66, 94, 80)}${cheeks(54, 106, 94)}<path d="M74 90h12l-6 7z" fill="#C97B3F"/>${smile(80, 102, 7)}</g>`,

    /* 6 · Lapinou le lapin : oreilles qui gigotent et petit saut */
    6: `<g class="c-ear l"><ellipse cx="62" cy="38" rx="12" ry="32" fill="#fff"/><ellipse cx="62" cy="42" rx="6" ry="22" fill="#FFC2D4"/></g><g class="c-ear r"><ellipse cx="98" cy="38" rx="12" ry="32" fill="#fff"/><ellipse cx="98" cy="42" rx="6" ry="22" fill="#FFC2D4"/></g>
      <ellipse cx="80" cy="130" rx="30" ry="22" fill="#fff"/><circle cx="112" cy="138" r="9" fill="#F3EEFA"/><ellipse cx="62" cy="148" rx="11" ry="6" fill="#F3EEFA"/><ellipse cx="98" cy="148" rx="11" ry="6" fill="#F3EEFA"/>
      <g class="c-head"><ellipse cx="80" cy="90" rx="36" ry="32" fill="#fff"/>${eyes(66, 94, 86)}${cheeks(54, 106, 100)}${nose(80, 97, 4, 3, "#FF8FB1")}<path d="M80 100v4M80 104q-5 5-10 1M80 104q5 5 10 1" stroke="${INK}" stroke-width="2.5" fill="none" stroke-linecap="round"/><rect x="76" y="105" width="8" height="8" rx="2" fill="#fff" stroke="#E5D9EE"/></g>`,

    /* 7 · Pipo le pingouin : bat des ailes en se dandinant */
    7: `<ellipse cx="64" cy="149" rx="13" ry="5" fill="#F4A259"/><ellipse cx="96" cy="149" rx="13" ry="5" fill="#F4A259"/>
      <g class="c-wing l"><ellipse cx="36" cy="106" rx="9" ry="24" fill="#3F4C7A" transform="rotate(14 36 106)"/></g><g class="c-wing r"><ellipse cx="124" cy="106" rx="9" ry="24" fill="#3F4C7A" transform="rotate(-14 124 106)"/></g>
      <ellipse cx="80" cy="98" rx="42" ry="50" fill="#4B5A8E"/><ellipse cx="80" cy="114" rx="28" ry="34" fill="#fff"/>
      <g class="c-head"><circle cx="64" cy="76" r="16" fill="#fff"/><circle cx="96" cy="76" r="16" fill="#fff"/>${eyes(64, 96, 76, 5)}${cheeks(52, 108, 88)}<path d="M72 84l8 11 8-11z" fill="#F4A259"/></g>`,

    /* 8 · Titi la tortue : sort la tête de sa carapace et hoche la tête */
    8: `<ellipse cx="46" cy="140" rx="14" ry="9" fill="#8ED08F"/><ellipse cx="114" cy="140" rx="14" ry="9" fill="#8ED08F"/>
      <path d="M26 128c0-50 24-72 54-72s54 22 54 72z" fill="#6FBF73"/><path d="M80 56v72M50 76l30 18 30-18M42 108h76" stroke="#4E9A55" stroke-width="3" fill="none" stroke-linejoin="round"/><rect x="24" y="124" width="112" height="14" rx="7" fill="#E8C76A"/>
      <g class="c-head"><circle cx="80" cy="112" r="24" fill="#9BDB9C"/>${eyes(70, 90, 108, 4.5)}${cheeks(61, 99, 119)}${smile(80, 116, 6)}</g>`,

    /* 9 · Nino le koala : fait un câlin à son arbre */
    9: `<rect x="6" y="40" width="32" height="114" rx="8" fill="#B9855B"/><path d="M16 64v26M28 100v30M14 126v18" stroke="#9A6B45" stroke-width="3" stroke-linecap="round"/>
      <circle cx="18" cy="36" r="22" fill="#7BCB8A"/><circle cx="40" cy="26" r="17" fill="#8FD99B"/><circle cx="6" cy="22" r="14" fill="#6CBF7E"/>
      <g class="c-koala"><ellipse cx="94" cy="126" rx="30" ry="24" fill="#B7BDC9"/><ellipse cx="94" cy="132" rx="17" ry="14" fill="#E4E7EE"/>
      <g class="c-hug"><ellipse cx="68" cy="118" rx="9" ry="17" fill="#9DA4B5" transform="rotate(28 68 118)"/></g><ellipse cx="124" cy="120" rx="9" ry="16" fill="#9DA4B5" transform="rotate(-20 124 120)"/>
      <g class="c-head"><circle cx="58" cy="56" r="17" fill="#B7BDC9"/><circle cx="130" cy="56" r="17" fill="#B7BDC9"/><circle cx="58" cy="57" r="9" fill="#FFB7CC"/><circle cx="130" cy="57" r="9" fill="#FFB7CC"/>
      <ellipse cx="94" cy="86" rx="38" ry="32" fill="#B7BDC9"/>${eyes(78, 110, 82, 4.5)}${cheeks(66, 122, 98)}<ellipse cx="94" cy="94" rx="9" ry="12" fill="${INK}"/><ellipse cx="91" cy="90" rx="2.5" ry="3" fill="#fff" opacity=".6"/>${smile(94, 108, 6)}</g></g>`,

    /* 10 · Pikou le dragon : petit saut avec un effet magique */
    10: `<path class="c-tail" d="M112 134c22 4 36-8 32-26" fill="none" stroke="#5FBFA6" stroke-width="12" stroke-linecap="round"/><path d="M140 98l10 6-6 12z" fill="#FFC94D"/>
      <g class="c-wing l"><path d="M46 100c-26-4-34-30-28-44 16 4 28 16 36 30z" fill="#B7A2E0"/></g><g class="c-wing r"><path d="M114 100c26-4 34-30 28-44-16 4-28 16-36 30z" fill="#B7A2E0"/></g>
      <ellipse cx="80" cy="128" rx="32" ry="22" fill="#6CCDB5"/><ellipse cx="80" cy="134" rx="18" ry="14" fill="#CFF3E8"/>
      <g class="c-head"><path d="M54 54l-8-26 20 14z" fill="#FFC94D"/><path d="M106 54l8-26-20 14z" fill="#FFC94D"/><ellipse cx="80" cy="86" rx="40" ry="34" fill="#6CCDB5"/><path d="M68 54l5-9 7 9 7-9 5 9z" fill="#FFC94D"/>
      <ellipse cx="80" cy="100" rx="20" ry="13" fill="#8EDCC8"/><circle cx="73" cy="98" r="2.2" fill="${INK}"/><circle cx="87" cy="98" r="2.2" fill="${INK}"/>${eyes(62, 98, 80)}${cheeks(50, 110, 94)}${smile(80, 104, 6)}</g>`,
  };

  /* Petites phrases quand l'enfant touche son compagnon */
  const SAY = {
    1: ["Regarde, mes oreilles bougent !", "Ça chatouille, mes oreilles !", "Quelle belle histoire on va lire !"],
    2: ["Hou hou ! Je bats des ailes !", "Les histoires, c'est ma passion !", "Hou, tu es un super lecteur !"],
    3: ["Coucou ! Je te fais un signe !", "Un petit câlin de panda ?", "Du bambou et des histoires, quel bonheur !"],
    4: ["Miaou ! Ma queue danse !", "Ronron… j'adore les histoires.", "Miaou, on lit ensemble ?"],
    5: ["Grrr… un tout petit rugissement !", "Ma crinière est toute gonflée !", "Un lion qui lit est un lion heureux !"],
    6: ["Hop hop hop ! Mes oreilles gigotent !", "Je saute de joie !", "Un livre et une carotte, parfait !"],
    7: ["Je bats des ailes… mais je ne vole pas !", "Pingouin content, pingouin qui lit !", "Vite, une belle histoire bien au chaud !"],
    8: ["Coucou ! Je sors la tête de ma carapace.", "Doucement mais sûrement, on lit !", "Je prends mon temps pour les histoires."],
    9: ["Un gros câlin à mon arbre !", "Je suis bien, accroché à mon arbre.", "Après une histoire, je fais une sieste."],
    10: ["Hop ! Un saut magique !", "Abracadabra, des étincelles !", "Un dragon gentil qui adore lire !"],
  };

  Art.companion = (id, size = 160, { name = "", cls = "" } = {}) => {
    const body = BODY[String(id)];
    if (!body) return "";
    return `<svg class="comp comp-${id} ${cls}" width="${size}" height="${size}" viewBox="0 0 160 160" role="img" aria-label="${String(name).replace(/"/g, "&quot;")}">
      <ellipse cx="80" cy="153" rx="40" ry="5" fill="${INK}" opacity=".12"/><g class="c-jump"><g class="c-body">${body}</g></g>${MAGIC}</svg>`;
  };
  Art.companionSay = id => SAY[String(id)] || ["Coucou !"];
})();
