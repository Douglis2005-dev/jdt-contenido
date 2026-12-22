/* JDT Estudio: programa de animación 2D de la oficina. Lia escribe una DIRECCIÓN (quién, dónde, qué hace, cámara) y esto la dibuja.
   Todo es función del tiempo: el mismo segundo da siempre el mismo cuadro. Guía: hyperframes/ESTUDIO.md */
(() => {
  const W = 1080, H = 1920, ORO = "#F9B215", ORO2 = "#FACC15", TINTA = "#0F0B0E";
  const mz = (a, b, k) => a + (b - a) * k, lim = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), suave = k => { k = lim(k); return k * k * (3 - 2 * k); };
  const CURVA = { lin: k => k, suave: k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2, sale: k => 1 - Math.pow(1 - k, 3), rebote: k => 1 + 2.9 * Math.pow(k - 1, 3) + 1.9 * Math.pow(k - 1, 2) };
  const pista = (t, q) => { if (t <= q[0][0]) return q[0][1]; for (let i = 1; i < q.length; i++) if (t < q[i][0]) { const [a, x] = q[i - 1], [b, y, e] = q[i], k = CURVA[e || "suave"]((t - a) / (b - a)); return Array.isArray(x) ? x.map((v, j) => mz(v, y[j], k)) : mz(x, y, k); } return q[q.length - 1][1]; };
  const rnd = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const tono = (a, b, k) => { const h = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)), x = h(a), y = h(b); return `rgb(${x.map((v, i) => Math.round(mz(v, y[i], lim(k)))).join(",")})`; };
  let c;                                                                  // lienzo activo
  const P = d => new Path2D(d), MARCO = "M-4000,-4000H4000V4000H-4000Z";
  const caja = (x, y, w, h, r = 0) => { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; };
  const elipse = (x, y, a, b = a, g = 0) => { const p = new Path2D(); p.ellipse(x, y, a, b, g, 0, 7); return p; };
  const en = (x, y, f, { rot = 0, esc = 1, ex = null, alfa = 1 } = {}) => { if (alfa <= 0 || !esc) return; c.save(); c.translate(x, y); c.rotate(rot); c.scale(ex == null ? esc : ex, esc); c.globalAlpha *= alfa; f(); c.restore(); };
  const traza = (pts, w, col) => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.lineWidth = w; c.strokeStyle = col; c.lineCap = c.lineJoin = "round"; c.stroke(); };
  const curva = (a, b, d, w, col, tapa = "round") => { c.beginPath(); c.moveTo(...a); c.quadraticCurveTo(...b, ...d); c.lineWidth = w; c.strokeStyle = col; c.lineCap = tapa; c.lineJoin = "round"; c.stroke(); };
  function texto(s, x, y, tam, col, { peso = 900, al = "center", esp = "-0.02em" } = {}) { c.font = `${peso} ${tam}px Montserrat,sans-serif`; c.letterSpacing = esp; c.textAlign = al; c.textBaseline = "middle"; c.fillStyle = col; c.fillText(s, x, y); }
  /* Pieza de dibujo animado: color plano, sombra en media luna, filo de luz y contorno negro. */
  function pieza(d, col, { som = null, dx = -9, dy = -5, luz = null, lx = 5, ly = 3, borde = 5 } = {}) {
    const p = typeof d === "string" ? P(d) : d; c.fillStyle = col; c.fill(p);
    if (som || luz) { c.save(); c.clip(p); const media = (x, y, f) => { c.save(); c.translate(x, y); const q = P(MARCO); q.addPath(p); c.fillStyle = f; c.fill(q, "evenodd"); c.restore(); }; if (som) media(dx, dy, som); if (luz) media(lx, ly, luz); c.restore(); }
    if (borde) { c.lineWidth = borde; c.strokeStyle = TINTA; c.lineJoin = "round"; c.stroke(p); }
  }

  /* ============================================================ PERSONAJES */
  const PIEL = "#FDAE75", PIEL_S = "#E78C59", NEGRO = { b: "#2C272E", s: "#19151A", l: "#443D47" }, AMBAR = { b: "#F8A90F", s: "#D37F05", l: "#FFC94A" }, CREMA = { b: "#F5E8D3", s: "#D9C3A4", l: "#FFFFFF" }, KAKI = { b: "#A9875F", s: "#83643F", l: "#C6A579" }, BLANCO = { b: "#F7F5F2", s: "#D5D0CC", l: "#FFFFFF" };
  /* Rasgos en las coordenadas del dibujo original, relativas al cuello. */
  const ELENCO = {
    leo: { nombre: "Leo", cara: "leo", manga: NEGRO, hastaBrazo: 1, hastaAnte: .3, pant: NEGRO, zap: [BLANCO.b, NEGRO.b, AMBAR.b], reloj: true, tat: "brujula", ojos: [[13, -76, 1], [64, -63, .82]], cejas: [[34, -97, .16, 1], [70, -83, .24, .72]], boca: [36, -31, .3, 24], filo: AMBAR.b },
    dani: { nombre: "Dani", cara: "dani", manga: NEGRO, hastaBrazo: .82, hastaAnte: 0, pant: KAKI, zap: [BLANCO.b, BLANCO.s, "#E6E1DC"], reloj: false, pulsera: true, tat: "rosas", ojos: [[12, -84, 1], [67, -68, .82]], cejas: [[18, -104, .1, 1.1], [71, -91, .2, .74]], boca: [34, -40, .27, 25], filo: "#8C7466" },
    vale: { nombre: "Vale", cara: "vale", mujer: true, manga: CREMA, desdeBrazo: .52, hastaBrazo: 1, hastaAnte: .62, pant: NEGRO, ancho: true, zap: [BLANCO.b, BLANCO.s, "#E6E1DC"], reloj: true, tat: "flor", ojos: [[-9, -66, 1], [48, -67, .84]], cejas: [[1, -92, -.02, .8], [48, -95, .12, .56]], boca: [26, -30, -.02, 23], filo: "#6B5A4E" },
    nico: { nombre: "Nico", cara: "nico", manga: AMBAR, hastaBrazo: 1, hastaAnte: .36, pant: NEGRO, zap: [AMBAR.b, NEGRO.b, BLANCO.b], reloj: false, tat: "rosas", ojos: [[9, -82, 1], [63, -68, .82]], cejas: [[13, -102, .1, .95], null], boca: [31, -35, .2, 27], filo: AMBAR.l },
  };
  const memo = {};
  function caraDe(n) {                                                    // se pinta una vez en grande y se reutiliza en cada cuadro
    if (memo[n]) return memo[n]; const q = window.JDT_CARAS[n], M = 3.6, k = document.createElement("canvas"); k.width = Math.ceil((n === "vale" ? 262 : 250) * M); k.height = Math.ceil(244 * M);
    const x = k.getContext("2d"); x.scale(M / q.k, M / q.k); for (const [f, tx, ty, d] of q.p) { x.save(); x.translate(tx, ty); x.fillStyle = f; x.strokeStyle = f; x.lineWidth = 1.2; const p = P(d); x.fill(p); x.stroke(p); x.restore(); }
    return memo[n] = { k, x: q.x, y: q.y, w: k.width / M, h: k.height / M };
  }
  function ojo(q, [x, y, e], s, der) {
    const ab = lim(s.ojo ?? 1, 0, 1.3), w = 17 * e, h = 10.5;
    en(x, y, () => {
      if (ab < .16) { const f = s.feliz ? -1 : 1; c.beginPath(); c.moveTo(-w - 1, f < 0 ? 5 : -1); c.quadraticCurveTo(0, f < 0 ? -11 : 8, w + 1, f < 0 ? 5 : 1); c.lineWidth = 5.2; c.strokeStyle = TINTA; c.lineCap = "round"; c.stroke(); if (q.mujer) traza([[der ? w : -w - 1, f < 0 ? 4 : -1], [der ? w + 6 : -w - 8, f < 0 ? 1 : -4]], 3.6, TINTA); return; }
      const a = h * ab, o = P(`M${-w},${-1}C${-w * .55},${-a * 1.25},${w * .55},${-a * 1.35},${w},${-a * .12}C${w * .85},${h * .85},${-w * .35},${h},${-w},-1Z`);
      c.save(); c.fillStyle = "#FFFDFA"; c.fill(o); c.clip(o); const px = (s.miraX || 0) * 6 * e, py = (s.miraY || 0) * 4 - 1;
      c.fillStyle = TINTA; c.fill(elipse(px, py, 10.4 * Math.sqrt(e), 11)); c.fillStyle = "#4A2A1C"; c.fill(elipse(px + .5, py + 3.6, 6.4 * e, 5)); c.fillStyle = TINTA; c.fill(elipse(px, py, 5)); c.fillStyle = "#fff"; c.fill(elipse(px + 2.6, py - 4.4, 2.8, 3.1)); c.fill(elipse(px - 3.4, py + 3.4, 1.4)); c.fillStyle = "rgba(70,30,20,.2)"; c.fillRect(-w, -a - 6, 2 * w, 8.5); c.restore();
      const g = q.mujer ? 4.8 : 3.8; c.fillStyle = TINTA; c.fill(P(`M${-w - (q.mujer ? 8 : 4)},${-3 - (q.mujer ? 2 : 0)}C${-w * .6},${-a * 1.35 - g},${w * .6},${-a * 1.45 - g},${w + 2.5},${-a * .1 + 3}L${w - 1},${-a * .05}C${w * .55},${-a * 1.3},${-w * .55},${-a * 1.2},${-w + 1},0Z`));
      curva([-w * .5, h * .72], [0, h * 1.06], [w * .62, h * .62], 1.6, "rgba(130,55,30,.65)"); curva([-w * .8, -a * 1.1 - 7], [0, -a * 1.55 - 9], [w * .9, -a * .8 - 6], 1.6, "rgba(150,75,45,.55)");
      if (s.ojeras) curva([-w * .7, h + 4], [0, h + 9], [w * .75, h + 3], 2.6, `rgba(140,60,60,${.5 * s.ojeras})`);
    }, { rot: q.mujer ? -.04 : .13 });
  }
  function ceja(q, z, s, der) {
    if (!z) return; const [x, y, r, e] = z, l = der ? -1 : 1, sube = (s.ceja || 0) * 7, pena = (s.pena || 0) * .34, bravo = (s.bravo || 0) * .3;
    en(x - (der ? 0 : 6 * (s.pena || 0)), y - sube, () => { c.fillStyle = TINTA; c.fill(P(q.mujer ? "M-22,5C-12,-6,6,-9,20,-5C22,-2,22,2,20,4C6,0,-8,0,-20,8Z" : "M-24,6C-14,-7,8,-10,22,-5C24,-1,23,4,20,6C6,1,-8,2,-22,10Z")); }, { rot: r - l * pena + l * bravo, esc: 1, ex: e });
  }
  function boca(q, s) {
    const [x, y, r, w0] = q.boca, a = lim(s.abre || 0), f = lim(s.sonrisa ?? .6, -1, 1), w = w0 * (1 - a * .16 + Math.max(0, f) * .08);
    en(x, y, () => {
      if (a < .09 && f < .82) { c.beginPath(); c.moveTo(-w, -f * 5); c.quadraticCurveTo(0, f * 11, w, -f * 6); c.lineWidth = 4; c.strokeStyle = "#45140D"; c.lineCap = "round"; c.stroke(); if (f > 0) traza([[-w - 1, -f * 5 - 2], [-w + 2, -f * 5 + 2]], 3, "#45140D"); curva([-7, 11 + f * 4], [0, 13 + f * 4], [8, 10 + f * 4], 2.2, "rgba(175,80,50,.5)"); return; }
      const ab = Math.max(a, f >= .82 ? .28 : 0), h = 6 + ab * 21, d = P(`M${-w},${-f * 6}Q0,${-3 + f * 4},${w},${-f * 7}Q${w * .8},${h},0,${h}Q${-w * .8},${h * .9},${-w},${-f * 6}Z`);
      c.fillStyle = "#5A1514"; c.fill(d); c.save(); c.clip(d); c.fillStyle = "#fff"; c.fillRect(-w, -14, 2 * w, 13 + f * 3 + (ab < .35 ? 6 : 0)); if (ab > .3) { c.fillStyle = "#E4736A"; c.fill(elipse(2, h + 1, w * .55, 8)); } c.restore(); c.lineWidth = 3.6; c.strokeStyle = "#45140D"; c.lineJoin = "round"; c.stroke(d);
      if (q.mujer) curva([-w * .55, h + 3], [0, h + 8], [w * .55, h + 2], 4, "rgba(214,84,66,.75)");
    }, { rot: r });
  }
  function cabeza(q, s) {
    const k = caraDe(q.cara); c.imageSmoothingQuality = "high"; c.drawImage(k.k, k.x, k.y, k.w, k.h);
    if (s.rubor) { c.fillStyle = `rgba(240,90,60,${s.rubor * .24})`; q.ojos.forEach(([x, y, e]) => c.fill(elipse(x + (e < 1 ? 3 : -6), y + 24, 14 * e, 8))); }
    q.ojos.forEach((z, i) => ojo(q, z, s, i === 1)); q.cejas.forEach((z, i) => ceja(q, z, s, i === 1)); boca(q, s);
    if (s.sudor) { const p = (s.sudor * .8) % 1; en(q.ojos[0][0] - 30, -118 + p * 40, () => pieza("M0,-13C9,1,10,12,0,13C-10,12,-9,1,0,-13Z", "#BDE6FA", { borde: 2.6 }), { alfa: Math.sin(p * Math.PI) }); }
  }
  function mano(M, ang, pose, l) {
    en(M[0], M[1], () => {
      const dedos = (ds, w) => { ds.forEach(d => traza(d, w + 8, TINTA)); pieza(caja(-17, -17, 34, 33, 13), PIEL, { borde: 8 }); ds.forEach(d => traza(d, w, PIEL)); c.fillStyle = PIEL; c.fill(caja(-16, -16, 32, 31, 12)); };
      if (pose === "puño" || pose === "agarra") { pieza(caja(-19, -19, 38, 38, 14), PIEL, { som: PIEL_S, dx: -5 }); [-9, 0, 9].forEach(y => traza([[-4, y - 4.5], [16, y - 4.5]], 2.4, "rgba(90,35,15,.75)")); traza([[-13, -7], [3, -14]], 10, PIEL); curva([-15, -1], [-4, -4], [5, -9], 2.4, "rgba(90,35,15,.75)"); }
      else if (pose === "saluda") dedos([[[-11, -10], [-17, -36]], [[-3, -12], [-5, -42]], [[5, -12], [8, -40]], [[12, -8], [20, -32]], [[-13, 6], [-29, -5]]], 9);
      else if (pose === "paz") { dedos([[[-6, -12], [-16, -42]], [[4, -12], [10, -43]]], 9.5); curva([-12, 1], [2, -7], [13, 1], 2.4, "rgba(90,35,15,.75)"); }
      else if (pose === "pulgar") { traza([[-8, -10], [-10, -36]], 20, TINTA); pieza(caja(-19, -19, 38, 38, 14), PIEL, { som: PIEL_S, dx: -5 }); traza([[-8, -8], [-10, -36]], 12, PIEL); [-6, 3, 12].forEach(y => traza([[-2, y - 5], [16, y - 5]], 2.4, "rgba(90,35,15,.75)")); }
      else if (pose === "señala") { dedos([[[-10, 0], [-46, -2]]], 10); curva([-6, -9], [6, -6], [12, -10], 2.4, "rgba(90,35,15,.75)"); }
      else dedos([[[-10, 10], [-13, 30]], [[-2, 10], [-3, 35]], [[6, 10], [7, 33]], [[13, 8], [15, 26]], [[-14, -3], [-24, 14]]], 8.5);
    }, { rot: ang, esc: 1.14, ex: 1.14 * (l > 0 ? -1 : 1) });
  }
  const FIJAS = { saluda: 1, paz: 1, pulgar: 1, señala: 1 };                 // estas manos miran siempre hacia arriba, venga de donde venga el brazo
  const codo = (S, M, a, b, dir) => { const dx = M[0] - S[0], dy = M[1] - S[1], D = Math.max(20, Math.min(Math.hypot(dx, dy), a + b - 2)), g = Math.acos(lim((a * a + D * D - b * b) / (2 * a * D), -1, 1)), t = Math.atan2(dy, dx) + dir * g; return [S[0] + Math.cos(t) * a, S[1] + Math.sin(t) * a]; };
  const punto = (a, b, d, k) => { const u = 1 - k; return [u * u * a[0] + 2 * u * k * b[0] + k * k * d[0], u * u * a[1] + 2 * u * k * b[1] + k * k * d[1]]; };
  function tatuaje(q, A, B) {
    const ang = Math.atan2(B[1] - A[1], B[0] - A[0]); en(mz(A[0], B[0], .5), mz(A[1], B[1], .5), () => { c.strokeStyle = "rgba(60,40,45,.72)"; c.lineWidth = 2.1; c.lineCap = "round";
      if (q.tat === "brujula") { c.stroke(elipse(-6, 0, 9)); for (let i = 0; i < 4; i++) { const g = i * Math.PI / 4; c.stroke(P(`M${-6 - Math.cos(g) * 12},${-Math.sin(g) * 12}L${-6 + Math.cos(g) * 12},${Math.sin(g) * 12}`)); } c.stroke(P("M14,-6L22,0L14,7L8,1Z")); }
      else { for (let i = -1; i < 2; i++) { c.stroke(elipse(i * 14, i % 2 * 3, 6.5)); c.stroke(P(`M${i * 14 - 4},${-2}q4,-6,8,0q-2,7,-7,3`)); c.stroke(P(`M${i * 14 - 8},9q6,-5,12,1`)); c.stroke(P(`M${i * 14 - 6},-10q6,4,12,-1`)); } } }, { rot: ang });
  }
  const L1 = 118, L2 = 112;
  function brazo(q, S, M, l, pose, giro, s) {
    const u = suave((S[1] - 28 - M[1]) / 95), a = codo(S, M, L1, L2, -l), b = codo(S, M, L1, L2, l), E = [mz(a[0], b[0], u), mz(a[1], b[1], u)], g = Math.atan2(M[1] - E[1], M[0] - E[0]), Mu = [M[0] - Math.cos(g) * 14, M[1] - Math.sin(g) * 14];
    const m = q.manga, ini = q.desdeBrazo || 0, finB = q.hastaBrazo, finA = q.hastaAnte, codoS = [E[0] * 1.0, E[1]], R = 27;
    // piel del brazo entero y encima la manga
    traza([S, E], 43, TINTA); traza([E, Mu], 39, TINTA); traza([S, E], 34, PIEL); traza([E, Mu], 30, PIEL);
    { const n = [-Math.sin(g), Math.cos(g)]; traza([[E[0] + n[0] * 9 * -l, E[1] + n[1] * 9 * -l], [Mu[0] + n[0] * 9 * -l, Mu[1] + n[1] * 9 * -l]], 8, "rgba(226,130,80,.55)"); }
    if (l < 0 || q.tat === "rosas") tatuaje(q, [mz(E[0], Mu[0], finA), mz(E[1], Mu[1], finA)], Mu);
    if (q.mujer && l < 0) tatuaje(q, S, [mz(S[0], E[0], .7), mz(S[1], E[1], .7)]);
    mano(M, FIJAS[pose] ? (giro ?? 0) : (giro ?? 0) + g - Math.PI / 2, pose, l);
    if (q.reloj && l < 0 || q.pulsera) en(mz(E[0], Mu[0], .86), mz(E[1], Mu[1], .86), () => { pieza(caja(-6, -19, 12, 38, 4), NEGRO.b, { borde: 4 }); if (q.reloj) pieza(caja(-9, -11, 19, 22, 6), "#3A3540", { borde: 4 }); else { c.fillStyle = ORO; c.fillRect(-3, -10, 6, 5); c.fillRect(-3, 4, 6, 5); } }, { rot: g });
    const ruta = () => { c.beginPath(); const I = [mz(S[0], E[0], ini), mz(S[1], E[1], ini)]; c.moveTo(...I); if (finA > 0) { const F = [mz(E[0], M[0], finA), mz(E[1], M[1], finA)]; c.lineTo(mz(I[0], E[0], .7), mz(I[1], E[1], .7)); c.quadraticCurveTo(E[0], E[1], mz(E[0], F[0], .55), mz(E[1], F[1], .55)); c.lineTo(...F); } else c.lineTo(mz(S[0], E[0], finB), mz(S[1], E[1], finB)); };
    c.lineCap = finA > 0 ? "round" : "butt"; c.lineJoin = "round"; const an = q.mujer ? 58 : 62;
    ruta(); c.lineWidth = an + 10; c.strokeStyle = TINTA; c.stroke(); if (finA <= 0) { c.beginPath(); c.arc(...S, an / 2 + 5, 0, 7); c.fillStyle = TINTA; c.fill(); }
    ruta(); c.lineWidth = an; c.strokeStyle = m.b; c.stroke(); if (finA <= 0) { c.beginPath(); c.arc(...S, an / 2, 0, 7); c.fillStyle = m.b; c.fill(); }
    c.save(); c.translate(l < 0 ? 9 : 8, 9); ruta(); c.lineWidth = an - 26; c.strokeStyle = m.s; c.globalAlpha = .6; c.stroke(); c.restore();
    c.save(); c.translate(-19, -7); ruta(); c.lineWidth = 3.6; c.strokeStyle = q.mujer ? "#fff" : q.filo; c.globalAlpha *= .8; c.stroke(); c.restore();
    if (finA > 0) { const F = [mz(E[0], M[0], finA), mz(E[1], M[1], finA)]; en(...F, () => { pieza(caja(-2, -an / 2 - 1, 20, an + 2, 9), m.b, { som: m.s, borde: 5 }); }, { rot: g }); const n = [-Math.sin(g), Math.cos(g)]; [[-6, 10], [10, 16]].forEach(([d, r]) => curva([E[0] + n[0] * r * l, E[1] + n[1] * r * l + d], [E[0] + n[0] * 4, E[1] + d + 7], [E[0] - n[0] * 12 * l, E[1] + d + 2], 3, m === NEGRO ? "#0F0B0E" : m.s)); }
    else { const F = [mz(S[0], E[0], finB), mz(S[1], E[1], finB)], h = Math.atan2(E[1] - S[1], E[0] - S[0]); en(...F, () => { c.fillStyle = m.s; c.fillRect(-7, -an / 2, 5, an); c.fillStyle = TINTA; c.fillRect(-2, -an / 2 - 5, 5, an + 10); }, { rot: h }); }
  }
  function zapato(x, y, rot, z, espejo) {
    en(x, y, () => { const [a, b, d] = z; pieza("M-26,-52C-30,-20,-34,4,-34,18H62C64,2,46,-10,30,-14C18,-22,16,-44,14,-56Z", a, { som: "rgba(40,20,20,.18)", dx: -5 }); pieza("M-27,-52L-31,-14C-18,-18,-10,-30,-8,-54Z", b, { borde: 3.6 }); pieza("M28,-14C44,-10,60,0,62,16H24C22,4,24,-6,28,-14Z", d, { borde: 3.6 }); [0, 1, 2].forEach(i => traza([[8 + i * 6, -40 + i * 11], [20 + i * 5, -42 + i * 11]], 4, i % 2 ? TINTA : "#5b5257")); pieza("M-37,12H66C70,24,66,32,58,32H-30C-38,32,-40,22,-37,12Z", "#FAF7F3", { som: "#CFC8C2", dx: 0, dy: -6 }); }, { rot, esc: 1.24, ex: 1.24 * (espejo ? -1 : 1) });
  }
  function pierna(q, C0, T, l, s) {                                       // cadera -> tobillo con rodilla
    const A = 232, B = 228, K = codo(C0, T, A, B, -1), m = q.pant, w = q.ancho ? [56, 62, 70] : [58, 57, 36], nor = (a, b) => { const g = Math.atan2(b[1] - a[1], b[0] - a[0]); return [-Math.sin(g), Math.cos(g)]; }, n1 = nor(C0, K), n2 = nor(K, T), nk = [(n1[0] + n2[0]) / 2, (n1[1] + n2[1]) / 2];
    const o = (p, n, d) => [p[0] + n[0] * d, p[1] + n[1] * d], I = [o(C0, n1, w[0]), o(K, nk, w[1]), o(T, n2, w[2])], D = [o(C0, n1, -w[0]), o(K, nk, -w[1]), o(T, n2, -w[2])], z = v => v.map(x => x.toFixed(1)).join(",");
    const med = (a, b, n, d) => o([mz(a[0], b[0], .55), mz(a[1], b[1], .55)], n, d), d = `M${z(I[0])}Q${z(med(C0, K, n1, w[0] + 5))},${z(I[1])}Q${z(med(K, T, n2, w[1] + (q.ancho ? 6 : 1)))},${z(I[2])}L${z(D[2])}Q${z(med(K, T, n2, -w[1] - 3))},${z(D[1])}Q${z(med(C0, K, n1, -w[0] - 3))},${z(D[0])}Z`;
    zapato(T[0] + 2, T[1] + 32, s.pieRot?.[l < 0 ? 0 : 1] || 0, q.zap);
    pieza(d, m.b, { som: m.s, dx: -20, dy: -4, luz: m === NEGRO ? q.filo : m.l, lx: 4, ly: 1 });
    const g = Math.atan2(T[1] - K[1], T[0] - K[0]); if (!q.ancho) en(T[0], T[1], () => pieza(caja(-14, -36, 20, 72, 8), m.s, {}), { rot: g });
    [[.18, 1], [.34, -1]].forEach(([k, e]) => curva(o([mz(K[0], T[0], k), mz(K[1], T[1], k)], n2, e * w[1] * .8), [mz(K[0], T[0], k + .1), mz(K[1], T[1], k + .1)], o([mz(K[0], T[0], k), mz(K[1], T[1], k)], n2, e * -8), 3.4, TINTA));
    if (l < 0) { const h = Math.atan2(K[1] - C0[1], K[0] - C0[0]) - Math.PI / 2; en(mz(C0[0], K[0], .66), mz(C0[1], K[1], .66), () => { pieza(caja(-52, -34, 62, 92, 9), m.b, { som: m.s, dx: -7 }); pieza("M-56,-38H14V-8L4,-2H-46L-56,-8Z", m.b, { luz: m.l, som: null, lx: 0, ly: 3 }); c.fillStyle = q.pant === NEGRO ? ORO : m.s; c.fill(caja(-30, 26, 14, 14, 2)); }, { rot: h }); }
  }
  const TORSO = {
    sudadera(q, s, r) {
      const m = q.manga; pieza(`M-58,${6 + r}C-92,${16 + r},-106,52,-106,96C-110,170,-118,250,-112,300C-108,328,-58,336,-4,336C52,336,98,328,102,300C106,230,102,150,98,90C96,46,78,${14 + r},50,${5 + r}Z`, m.b, { som: m.s, dx: -22, dy: -8, luz: q.filo, lx: 5, ly: 2 });
      curva([-108, 296], [-6, 326], [100, 294], 4.5, TINTA); for (let i = 0; i < 9; i++) traza([[-92 + i * 23, 306 + Math.sin(i / 8 * 3.1) * 12], [-91 + i * 23, 318 + Math.sin(i / 8 * 3.1) * 12]], 2.6, m.s);
      c.lineJoin = "round"; c.lineWidth = 4; c.strokeStyle = TINTA; c.stroke(P("M-66,286L-60,236L-34,192H42L66,236L70,286")); traza([[-58, 240], [-36, 198]], 6, q.cara === "leo" ? ORO : m.s);
      [[[-76, 130], [-60, 150], [-34, 146]], [[84, 150], [66, 172], [44, 168]]].forEach(z => curva(...z, 3.4, TINTA));
      pieza(`M-74,${-2 + r}C-82,${26 + r},-26,${64 + r},12,${70 + r}C44,${58 + r},72,${30 + r},62,${-6 + r}C48,${20 + r},32,${34 + r},12,${38 + r}C-18,${30 + r},-44,${14 + r},-52,${-18 + r}Z`, m.b, { som: m.s, dx: -8, dy: -8, luz: q.filo, lx: 3, ly: 3 });
      const cor = q.cara === "leo" ? ORO : "#FFE9B8"; [[-16, 56, -20, 128], [32, 54, 36, 118]].forEach(([a, b, d, e]) => { traza([[a, b + r], [d + Math.sin((s.t || 0) * 2) * 2, e]], 10, TINTA); traza([[a, b + r], [d + Math.sin((s.t || 0) * 2) * 2, e]], 5, cor); });
      if (q.cara === "nico") { traza([[-66, 20], [-84, 150]], 30, TINTA); traza([[-66, 20], [-84, 150]], 21, NEGRO.b); traza([[74, 16], [88, 130]], 24, TINTA); traza([[74, 16], [88, 130]], 15, NEGRO.b);
        [[58, 26, 30], [-10, 34, 43]].forEach(([x, y, R], i) => { pieza(elipse(x, y + r, R * .92, R, .1), NEGRO.b, { som: NEGRO.s, luz: NEGRO.l }); if (i) { c.lineWidth = 4.5; c.strokeStyle = ORO; c.stroke(elipse(x - 3, y + r, R * .66, R * .72)); c.lineWidth = 5; c.beginPath(); c.arc(x - 3, y + r, 12, .4, 2.6); c.stroke(); c.beginPath(); c.arc(x - 3, y + r, 12, 3.5, 5.7); c.stroke(); } }); }
    },
    camisa(q, s, r) {
      pieza(`M-44,${2 + r}C-66,60,-64,200,-62,330H70C74,220,72,80,46,${2 + r}Z`, BLANCO.b, { som: BLANCO.s, dx: -18 }); curva([-28, 14 + r], [6, 46 + r], [38, 12 + r], 5, "#8f8a90"); curva([-28, 14 + r], [6, 46 + r], [38, 12 + r], 2.4, "#fff"); [[[-10, 190], [16, 214], [44, 196]], [[-6, 262], [20, 280], [48, 262]]].forEach(z => curva(...z, 3, BLANCO.s));
      pieza(`M-40,${-12 + r}C-88,${12 + r},-104,54,-104,100C-108,180,-114,270,-112,346L-22,366C-16,250,-22,140,-22,${40 + r}Z`, NEGRO.b, { som: NEGRO.s, dx: -13, luz: q.filo, lx: 5 }); pieza(`M46,${-10 + r}C80,${10 + r},98,44,100,96C104,180,104,270,102,342L62,352C64,240,62,130,40,${36 + r}Z`, NEGRO.b, { som: NEGRO.s, dx: -9 });
      pieza(`M-46,${-20 + r}L-72,${10 + r}L-30,${58 + r}L-14,${26 + r}Z`, NEGRO.b, { luz: q.filo }); pieza(`M44,${-18 + r}L66,${8 + r}L42,${50 + r}L28,${22 + r}Z`, NEGRO.b, { luz: NEGRO.l }); [120, 190, 260].forEach(y => { c.fillStyle = "#6a616c"; c.fill(elipse(-31, y, 3.6)); });
    },
    top(q, s, r) {
      pieza("M-52,170C-58,210,-68,240,-70,262H62C60,236,54,205,54,168Z", PIEL, { som: PIEL_S, dx: -14 }); curva([2, 226], [5, 232], [2, 238], 3.4, "#A3512C");
      pieza(`M-44,${4 + r}C-74,${14 + r},-84,34,-80,62L70,60C74,36,66,${14 + r},42,${4 + r}Z`, PIEL, { som: PIEL_S, dx: -10 });
      pieza(`M-34,${10 + r}C-44,60,-66,76,-66,104C-62,140,-58,170,-56,192C-20,202,24,202,56,190C62,160,66,130,64,100C62,74,44,58,38,${10 + r}C22,${38 + r},-14,${38 + r},-34,${10 + r}Z`, NEGRO.b, { som: NEGRO.s, dx: -14, luz: NEGRO.l, lx: 4 }); c.setLineDash([5, 4]); curva([-32, 6 + r], [4, 48 + r], [36, 6 + r], 3, "#E9E4DE"); c.setLineDash([]);
      pieza("M-72,250C-82,280,-92,312,-94,346H88C86,310,76,276,66,248C26,262,-30,262,-72,250Z", NEGRO.b, { som: NEGRO.s, dx: -18, luz: NEGRO.l }); curva([-78, 276], [-6, 290], [72, 274], 4, TINTA); c.setLineDash([7, 5]); curva([-62, 286], [-50, 372], [4, 288], 4.4, "#DAD6D2"); c.setLineDash([]);
    },
  };
  function persona(id, s) {
    const q = ELENCO[id], r = Math.sin((s.t || 0) * 2.2 + rnd(id.length) * 5) * 1.6;
    en(s.x, s.y, () => {
      const cuello = [2 + (s.cabX || 0), -44 + r + (s.cabY || 0)];
      if (s.piernas) { const p = s.piernas; en(0, 0, () => { c.fillStyle = "rgba(40,30,60,.28)"; c.fill(elipse((p.I[0] + p.D[0]) / 2 + 8, 856 - (s.salto || 0) * 0, 150, 17)); }); en(0, -(s.salto || 0), () => { pierna(q, [38, 330], p.D, 1, { pieRot: p.rot }); pieza("M-96,300H88L84,392C40,420,-40,424,-90,396Z", q.pant.b, { borde: 0 }); pierna(q, [-42, 332], p.I, -1, { pieRot: p.rot }); }); }
      en(0, -(s.salto || 0), () => {
        if (q.cara === "nico") pieza("M-96,20C-140,30,-152,90,-150,170C-152,240,-140,292,-96,298L-60,290V16Z", NEGRO.b, { som: NEGRO.s, luz: NEGRO.l });
        if (q.cara === "leo" || q.cara === "nico") pieza(`M-78,${8 + r}C-104,${-34 + r},-54,${-52 + r},-10,${-44 + r}C40,${-52 + r},80,${-30 + r},66,${10 + r}Z`, q.manga.b, { som: q.manga.s, luz: q.filo });
        if (s.atrasD) brazo(q, [q.mujer ? 62 : 80, 56 + r], s.manoD, 1, s.poseD, s.rotD, s);
        // cuello
        const gx = cuello[0]; pieza(`M${gx - 34},${cuello[1] - 34}L-36,${22 + r}C-20,${44 + r},22,${44 + r},36,${18 + r}L${gx + 32},${cuello[1] - 10}Z`, PIEL, { som: null }); c.fillStyle = PIEL_S; c.fill(P(`M${gx - 32},${cuello[1] - 24}C${gx - 10},${cuello[1] + 8},${gx + 6},${cuello[1] + 26},${gx + 22},${cuello[1] + 30}L${gx + 30},${cuello[1] - 12}Z`));
        if (q.cara === "dani") en(-14, cuello[1] + 34, () => { c.strokeStyle = "rgba(60,40,45,.75)"; c.lineWidth = 2.4; [11, 6].forEach(R => c.stroke(elipse(0, 0, R))); for (let i = 0; i < 6; i++) { const g = i * 1.05; c.stroke(elipse(Math.cos(g) * 13, Math.sin(g) * 13, 5)); } });
        ({ leo: TORSO.sudadera, nico: TORSO.sudadera, dani: TORSO.camisa, vale: TORSO.top })[q.cara](q, s, r);
        const cab = () => en(cuello[0], cuello[1], () => cabeza(q, s), { rot: s.ladeo || 0 });
        if (s.cabezaAntes !== false) cab();
        if (s.objeto) s.objeto("medio");
        if (!s.atrasD) brazo(q, [q.mujer ? 62 : 80, 56 + r], s.manoD, 1, s.poseD, s.rotD, s);
        brazo(q, [q.mujer ? -70 : -80, 60 + r], s.manoI, -1, s.poseI, s.rotI, s);
        if (s.objeto) s.objeto("frente");
      });
    }, { esc: s.esc || 1, ex: (s.esc || 1) * (s.espejo ? -1 : 1), rot: s.rot || 0 });
  }
  window.JDTE = { W, H, ORO, ORO2, TINTA, mz, lim, suave, pista, rnd, tono, caja, elipse, en, traza, curva, texto, pieza, persona, mano, P, ELENCO, NEGRO, AMBAR, CREMA, BLANCO, KAKI, PIEL, usa: x => { c = x; }, lienzo: () => c };
})();
