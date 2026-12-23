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

  /* ============================================================ PERSONAJES
     Marionetas hechas con las piezas de la ilustración original (jdt-estudio-caras.js): cuerpo, piernas, brazos rectos, manos y rasgos.
     Unidades: píxeles del dibujo original; el 0,0 es la base del cuello. */
  const PIEL = "#FDAE75", PIEL_S = "#E78C59", NEGRO = { b: "#2C272E", s: "#19151A", l: "#443D47" }, AMBAR = { b: "#F8A90F", s: "#D37F05", l: "#FFC94A" }, CREMA = { b: "#F5E8D3", s: "#D9C3A4", l: "#FFFFFF" }, KAKI = { b: "#A9875F", s: "#83643F", l: "#C6A579" }, BLANCO = { b: "#F7F5F2", s: "#D5D0CC", l: "#FFFFFF" };
  /* Ojos: pieza con párpado y blanco; aquí el iris (centro y radio) y el hueco por donde se ve. */
  const OJO = {
    leoA: { i: [-1, -.5, 8.8], h: [[-11, -2], [-7, 5], [3, 8], [11, 8], [16, 4], [13, -3], [6, -6], [-3, -7], [-9, -5]] }, leoB: { i: [-2, 1, 7.6], h: [[-11, -1], [-6, 6], [1, 9], [8, 9], [11, 5], [8, -1], [2, -5], [-6, -6]] },
    nicoA: { i: [-1.5, 0, 9], h: [[-13, -2], [-9, 5], [0, 9], [10, 11], [15, 6], [12, -2], [5, -6], [-5, -7]] }, nicoB: { i: [-2.5, -.5, 7.4], h: [[-11, -2], [-6, 5], [2, 9], [9, 8], [12, 4], [8, -3], [2, -6], [-6, -7]] },
    daniB: { i: [-3, 0, 7.5], h: [[-11, -1], [-6, 6], [1, 9], [8, 10], [12, 5], [9, -2], [3, -6], [-6, -6]] },
  };
  /* hombros: [cerca, lejos] · largo: [brazo, antebrazo] · pierna: cadera, rodilla y tobillo de cada una en reposo */
  const ELENCO = {
    leo: { nombre: "Leo", hombros: [[-69, 49], [82, 70]], largo: [150, 135], ojos: [["leoA", 13, -75], ["leoB", 64, -61]], cerrado: [["guino", 13, -74, 1, .06], ["guino", 64, -60, .74, .2]], cejas: [[31.2, -96.3], [70.2, -82.7]], boca: [36, -31, .3, 24], sonrisa: [36.5, -29.7], pierna: [[[-5, 360], [-78, 735]], [[78, 360], [38, 732]]], rodilla: 565 },
    dani: { nombre: "Dani", hombros: [[-94, 38], [92, 72]], largo: [150, 135], ojos: [["leoA", 12, -80], ["daniB", 66, -67]], cerrado: [["guino", 12, -82], ["guino", 66, -66, .74, .2]], cejas: [[18.8, -101.8], [73.1, -89.7]], boca: [34, -40, .27, 25], sonrisa: [33.7, -35.8], pierna: [[[-18, 360], [-80, 731]], [[80, 360], [38, 726]]], rodilla: 560 },
    vale: { nombre: "Vale", mujer: true, baja: 52, hombros: [[-40, 4], [58, 34]], largo: [138, 122], mano: .92, ojos: [["nicoA", -8, -67, 1, -.13], ["nicoB", 47, -69, 1, -.18]], cerrado: [["valeA", -8, -66], ["valeB", 47, -70]], cejas: [[4, -92.7], [44, -95.2]], boca: [26, -30, -.02, 23], sonrisa: [28.2, -31.4], pierna: [[[-14, 285], [-82, 712]], [[62, 285], [34, 700]]], rodilla: 520 },
    nico: { nombre: "Nico", hombros: [[-70, 58], [84, 78]], largo: [150, 135], ojos: [["nicoA", 12, -80], ["nicoB", 63, -65]], cerrado: [["guino", 12, -78, 1, .06], ["guino", 63, -63, .74, .2]], cejas: [[21.3, -97.3], null], boca: [31, -35, .2, 27], sonrisa: [31.6, -34.8], pierna: [[[8, 360], [-52, 728]], [[94, 360], [40, 724]]], rodilla: 570 },
  };
  const memo = {}, MP = 3;
  function trazos(q, ancho, alto, M) { const k = document.createElement("canvas"); k.width = Math.ceil(ancho * M); k.height = Math.ceil(alto * M); const x = k.getContext("2d"); x.scale(M / q.k, M / q.k); x.lineWidth = 1.2; return [k, x]; }
  function caraDe(n) {                                                    // se pinta una vez en grande y se reutiliza en cada cuadro
    if (memo[n]) return memo[n]; const q = window.JDT_CARAS[n], M = 3.6, [k, x] = trazos(q, n === "vale" ? 262 : 250, 244, M);
    for (const [f, tx, ty, d] of q.p) { x.save(); x.translate(tx, ty); x.fillStyle = f; x.strokeStyle = f; const p = P(d); x.fill(p); x.stroke(p); x.restore(); }
    return memo[n] = { k, x: q.x, y: q.y, w: k.width / M, h: k.height / M };
  }
  /* Tapa los cordones, el collar o la cadena que venían pintados: ahora son cuerdas con peso. */
  function despeja(n, q, x, k, M) {
    for (const d of (window.JDTF?.CUERDAS[n.split("_")[0]] || []).filter(d => d.de === n)) {
      x.save(); x.setTransform(1, 0, 0, 1, 0, 0); const a = (d.ancho || d.g + 6) * M, p = d.p.map(([X, Y]) => [(X - q.x) * M, (Y - q.y) * M]);
      if (typeof d.borra === "string") { x.strokeStyle = d.borra; x.lineWidth = a; x.lineCap = x.lineJoin = "round"; x.beginPath(); p.forEach((v, i) => i ? x.lineTo(...v) : x.moveTo(...v)); x.stroke(); }
      else { const y0 = Math.round(p[0][1] - a * .7), y1 = Math.round(p[p.length - 1][1] + a * .7); for (let y = y0; y <= y1; y++) { let i = 1; while (i < p.length - 1 && p[i][1] < y) i++; const u = lim((y - p[i - 1][1]) / (p[i][1] - p[i - 1][1])), X = mz(p[i - 1][0], p[i][0], u); x.drawImage(k, Math.round(X + d.borra * M), y, 1, 1, X - a / 2 - 1, y, a + 2, 1.5); } }
      x.restore();
    }
  }
  const SOBRA = { dani_pD: [[[-20, 476], [16, 476], [11, 520], [9, 548], [18, 572], [-20, 566]]], vale_pD: [[[-22, 789], [6, 789], [6, 806], [-22, 806]]] };   // rayas del dibujo original que quedaban al aire
  /* Quita restos sueltos de otras partes del dibujo (un mechón pegado al cuello, una raya): solo quedan las manchas grandes. */
  function migas(x, k) {
    const { width: w, height: h } = k, I = x.getImageData(0, 0, w, h), d = I.data, v = new Uint8Array(w * h), pila = new Int32Array(w * h), G = []; let may = 0;
    for (let i = 0; i < v.length; i++) if (!v[i] && d[i * 4 + 3] > 24) { let a = 0, b = 0; pila[b++] = i; v[i] = 1; while (a < b) { const p = pila[a++], X = p % w; for (const q of [X ? p - 1 : -1, X < w - 1 ? p + 1 : -1, p - w, p + w]) if (q >= 0 && q < v.length && !v[q] && d[q * 4 + 3] > 24) { v[q] = 1; pila[b++] = q; } } may = Math.max(may, b); G.push(b < 2e4 ? pila.slice(0, b) : { length: b }); }
    let n = 0; for (const g of G) if (g.length < may * .012 && g.forEach) { n++; g.forEach(p => { d[p * 4 + 3] = 0; }); } if (n) x.putImageData(I, 0, 0);
  }
  /* De frente, el zapato de adelante mira a la cámara; al caminar de lado usa el otro zapato, que ya está dibujado de perfil. */
  function deLado(n) {
    const id = n.split("_")[0], K = "L" + n; if (memo[K]) return memo[K]; const q = ELENCO[id], a = pz(n), b = pz(id + "_pD"), k = document.createElement("canvas"), M = a.M, [A, B] = [q.pierna[0][1], q.pierna[1][1]], ya = A[1] - 2; k.width = a.k.width; k.height = a.k.height; const x = k.getContext("2d"), al = (ya - a.y) * M;
    x.drawImage(a.k, 0, 0, a.k.width, al, 0, 0, a.k.width, al); x.globalCompositeOperation = "destination-over"; const yb = B[1] - 14, py = (yb - b.y) * M; x.drawImage(b.k, 0, py, b.k.width, b.k.height - py, (b.x + A[0] - B[0] - a.x) * M, (yb + A[1] - B[1] - a.y) * M, b.k.width, b.k.height - py); return memo[K] = { ...a, k };
  }
  function pz(n) { if (memo["_" + n]) return memo["_" + n]; const q = window.JDT_PIEZAS[n], M = n[1] === "_" ? 4 : MP, [k, x] = trazos(q, q.w, q.h, M); for (const [f, d] of q.p) { x.fillStyle = f; x.strokeStyle = f; const p = P(d); x.fill(p); x.stroke(p); } despeja(n, q, x, k, M); if (/^(leo|dani|vale|nico)_/.test(n)) { (SOBRA[n] || []).forEach(g => { x.save(); x.setTransform(M, 0, 0, M, -q.x * M, -q.y * M); x.globalCompositeOperation = "destination-out"; x.beginPath(); g.forEach((v, i) => i ? x.lineTo(...v) : x.moveTo(...v)); x.fill(); x.restore(); }); migas(x, k); } return memo["_" + n] = { k, M, x: q.x, y: q.y, w: k.width / M, h: k.height / M }; }
  const pon = (n, x = 0, y = 0, o) => { const q = pz(n), f = () => c.drawImage(q.k, q.x, q.y, q.w, q.h); c.imageSmoothingQuality = "high"; if (o) en(x, y, f, o); else { c.save(); c.translate(x, y); f(); c.restore(); } };
  /* Malla: dibuja una pieza por franjas; cada fila (alto en la pieza) trae sus dos bordes ya colocados. */
  let CRECE = 1.3;                                                         // cuánto se montan las franjas: siempre más de un píxel de pantalla
  function tri(q, a, b, d, A, B, D) {
    const den = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1]), gx = (A[0] + B[0] + D[0]) / 3, gy = (A[1] + B[1] + D[1]) / 3; if (Math.abs(den) < 1e-6) return;
    const m = i => [((B[i] - A[i]) * (d[1] - a[1]) - (D[i] - A[i]) * (b[1] - a[1])) / den, ((D[i] - A[i]) * (b[0] - a[0]) - (B[i] - A[i]) * (d[0] - a[0])) / den], [p, r] = m(0), [u, v] = m(1); if (p * v - r * u < .07) return;   // un pliegue casi cerrado no se dibuja: dejaría hilitos
    // el recorte crece .9 px por cada lado para que no se vean las uniones entre franjas
    const V = [A, B, D], N = V.map((z, i) => { const w = V[(i + 1) % 3], h = Math.hypot(w[0] - z[0], w[1] - z[1]) || 1; let n = [(w[1] - z[1]) / h, (z[0] - w[0]) / h]; if ((gx - z[0]) * n[0] + (gy - z[1]) * n[1] > 0) n = [-n[0], -n[1]]; return n; });
    c.save(); c.beginPath(); V.forEach((z, i) => { const n = N[i], m = N[(i + 2) % 3], x = n[0] + m[0], y = n[1] + m[1], e = CRECE * Math.min(2, 2 / Math.max(.05, x * x + y * y)); c[i ? "lineTo" : "moveTo"](z[0] + x * e, z[1] + y * e); }); c.clip();
    c.transform(p, u, r, v, A[0] - p * a[0] - r * a[1], A[1] - u * a[0] - v * a[1]); c.drawImage(q.k, q.x, q.y, q.w, q.h); c.restore();
  }
  function malla(q, filas, fino = .4) {                                             // cada franja se parte en columnas (más finas donde se dobla) para que los pliegues no salgan dentados
    const x0 = q.x, w = q.w, tr = c.getTransform(); CRECE = Math.max(1.3, 1.5 / Math.hypot(tr.a, tr.b)); c.imageSmoothingQuality = "high";
    for (let i = 1; i < filas.length; i++) {
      const [y0, I0, D0] = filas[i - 1], [y1, I1, D1] = filas[i], giro = Math.hypot(I1[0] - I0[0] - D1[0] + D0[0], I1[1] - I0[1] - D1[1] + D0[1]), n = giro < fino ? 1 : 8, p = (A, B, k) => [mz(A[0], B[0], k), mz(A[1], B[1], k)];
      for (let k = 0; k < n; k++) { const a = k / n, b = (k + 1) / n, A = p(I0, D0, a), B = p(I0, D0, b), C = p(I1, D1, a), D = p(I1, D1, b), xa = x0 + w * a, xb = x0 + w * b, area = (P, Q, R) => Math.abs((Q[0] - P[0]) * (R[1] - P[1]) - (R[0] - P[0]) * (Q[1] - P[1])); if (area(A, B, C) > .15) tri(q, [xa, y0], [xb, y0], [xa, y1], A, B, C); if (area(B, D, C) > .15) tri(q, [xb, y0], [xb, y1], [xa, y1], B, D, C); }
    }
  }

  /* Malla de tela: F dice dónde va cada punto del dibujo; T (física) le suma lo que se atrasó. Lo que no se deforma se dibuja de una sola vez. */
  function mallaTela(z, T, F, { y0 = -1e9, y1 = 1e9 } = {}) {
    const { nx, ny } = T, q = T.z, tr = c.getTransform(), Q = new Array(nx * ny); CRECE = Math.max(1, 1.35 / Math.hypot(tr.a, tr.b)); c.imageSmoothingQuality = "high";
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i, X = T.x[k], Y = T.y[k]; Q[k] = F(X, Y, T.dx[k], T.dy[k]); }
    for (let j = 1; j < ny; j++) { const ya = T.y[(j - 1) * nx], yb = T.y[j * nx]; if (yb < y0 || ya > y1) continue;
      for (let i = 1; i < nx; i++) { const xa = T.x[i - 1], xb = T.x[i], A = Q[(j - 1) * nx + i - 1], B = Q[(j - 1) * nx + i], C = Q[j * nx + i - 1], D = Q[j * nx + i]; tri(z, [xa, ya], [xb, ya], [xa, yb], A, B, C); tri(z, [xb, ya], [xb, yb], [xa, yb], B, D, C); } }
  }
  const hueco = h => { const p = new Path2D(), n = h.length, m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; p.moveTo(...m(h[n - 1], h[0])); h.forEach((a, i) => p.quadraticCurveTo(...a, ...m(a, h[(i + 1) % n]))); p.closePath(); return p; };
  function ojo(q, i, s) {
    const ab = lim(s.ojo ?? 1, 0, 1.3), [n, x, y, e = 1, r = 0] = q.ojos[i];
    if (ab < .3) { const [m, X, Y, E = 1, R = 0] = q.cerrado[i], f = s.feliz ? 1 : -1; pon("r_" + m, X, Y + (f < 0 ? 3 : 0), { rot: R, ex: E, esc: E * f * (f < 0 ? .8 : 1) }); }
    else { const o = OJO[n], a = ab > 1 ? 1 + (ab - 1) * .5 : ab, my = 7; c.save(); c.translate(x, y + my); c.rotate(r); c.scale(e * (ab > 1 ? 1.06 : 1), e * a); c.translate(0, -my); pon("r_" + n);
      const [ix, iy, R] = o.i, X = ix + (s.miraX || 0) * 3.4 - .3, Y = iy + (s.miraY || 0) * 3; c.save(); c.clip(hueco(o.h)); c.scale(1, 1 / Math.max(.6, a)); c.fillStyle = TINTA; c.fill(elipse(X, Y, R, R * 1.06)); c.fillStyle = "#43261B"; c.fill(elipse(X + .4, Y + R * .36, R * .6, R * .48)); c.fillStyle = TINTA; c.fill(elipse(X, Y, R * .42)); c.fillStyle = "#fff"; c.fill(elipse(X + R * .28, Y - R * .36, R * .27, R * .3)); c.restore(); c.restore();
      if (q.mujer) { const l = i ? 1 : -1; curva([x + l * 13, y - (i ? 5 : 3)], [x + l * 18, y - 5], [x + l * 23, y - 11], 3.4, TINTA); } }
    if (s.ojeras) curva([x - 11, y + 14], [x + 1, y + 20], [x + 12, y + 15], 2.4, `rgba(150,70,60,${.55 * s.ojeras})`);
  }
  function boca(q, s) {
    const [x, y, r, w0] = q.boca, a = lim(s.abre || 0), f = lim(s.sonrisa ?? .6, -1, 1), w = w0 * (1 - a * .16 + Math.max(0, f) * .08) * (1 - .4 * (s.redondo || 0) * Math.min(1, a * 3));
    if (a < .1 && f >= .3) { const k = mz(.9, 1.06, (f - .3) / .7); pon(`r_${q.id}_boca`, ...q.sonrisa, { ex: k, esc: k }); return; }
    en(x, y, () => {
      if (a < .1) { c.beginPath(); c.moveTo(-w * .8, -f * 5); c.quadraticCurveTo(0, f * 11, w * .8, -f * 6); c.lineWidth = 4; c.strokeStyle = "#3A110C"; c.lineCap = "round"; c.stroke(); curva([-7, 11 + f * 4], [0, 13 + f * 4], [8, 10 + f * 4], 2.2, "rgba(175,80,50,.5)"); return; }
      const h = 6 + a * 21, d = P(`M${-w},${-f * 6}Q0,${-3 + f * 4},${w},${-f * 7}Q${w * .8},${h},0,${h}Q${-w * .8},${h * .9},${-w},${-f * 6}Z`);
      c.fillStyle = "#5A1514"; c.fill(d); c.save(); c.clip(d); c.beginPath(); c.moveTo(-w, -f * 6); c.quadraticCurveTo(0, -3 + f * 4, w, -f * 7); c.lineWidth = Math.min(19, 8 + h * .5); c.lineCap = "butt"; c.strokeStyle = "#fff"; c.stroke(); if (a > .3) { c.fillStyle = "#E4736A"; c.fill(elipse(2, h + 1, w * .55, 8)); } c.restore(); c.lineWidth = 3.8; c.strokeStyle = "#3A110C"; c.lineJoin = "round"; c.stroke(d);
      if (q.mujer) { curva([-w * .6, h * .8 + 2], [0, h + 8], [w * .6, h * .8 + 1], 4.6, "#EE6A4E"); }
    }, { rot: r });
  }
  function cabeza(q, s) {
    const k = caraDe(q.id), T = s.fis && s.fis.telas[q.id + "_cara"], g = s.giroC || 0, n = s.nodC || 0;
    // giro simulado: lo que está cerca (nariz, ojos, boca) se corre más que la nuca, y así la cabeza parece voltear
    const relieve = (x, y) => { const b = Math.exp(-(((x - 36) / 52) ** 2) - (((y + 52) / 58) ** 2)); return [g * (12.5 * b - 3), n * (9 * b - 2)]; };
    c.imageSmoothingQuality = "high"; if (!T) c.drawImage(k.k, k.x, k.y, k.w, k.h); else mallaTela(k, T, (x, y, dx, dy) => { const [a, b] = relieve(x, y), [u, v] = gira([dx, dy], -(s.rotC || 0)); return [x + a + u, y + b + v]; });
    const sobre = (x, y, f) => { const [a, b] = T ? relieve(x, y) : [0, 0]; c.save(); c.translate(a, b); f(); c.restore(); };
    if (s.rubor) { c.fillStyle = `rgba(240,90,60,${s.rubor * .2})`; q.ojos.forEach(([, x, y], i) => c.fill(elipse(x + (i ? 3 : -6), y + 24, i ? 11 : 14, 8))); }
    [0, 1].forEach(i => sobre(q.ojos[i][1], q.ojos[i][2], () => ojo(q, i, s)));
    q.cejas.forEach((z, i) => { if (z) sobre(z[0], z[1], () => { const l = i ? -1 : 1; pon(`r_${q.id}_ceja${i ? "B" : "A"}`, z[0], z[1] - (s.ceja || 0) * 4.5 + (s.bravo || 0) * 4, { rot: -l * (s.pena || 0) * .3 + l * (s.bravo || 0) * .24 }); }); });
    sobre(q.boca[0], q.boca[1], () => boca(q, s));
    if (s.sudor) { const p = (s.sudor * .8) % 1; en(q.ojos[0][1] - 32, -112 + p * 40, () => pieza("M0,-13C9,1,10,12,0,13C-10,12,-9,1,0,-13Z", "#BDE6FA", { borde: 2.6 }), { alfa: Math.sin(p * Math.PI) }); }
  }

  /* ------------------------------------------------------------ manos y brazos
     Cada brazo es una articulación: hombro, codo y muñeca. Las poses se guardan como ÁNGULOS y al cambiar de una a otra se mezclan los ángulos,
     así el brazo gira y nunca se encoge ni se parte.
     eje: hacia dónde apunta la mano en su pieza · palma: del pulso al centro de la mano · fija: siempre derecha · de: lado para el que está dibujada */
  const MANO = { suelta: { p: "suelta", eje: 90, palma: [2, 32], de: -1 }, agarra: { p: "agarra", eje: 0, palma: [38, -14], de: -1 }, pulgar: { p: "pulgar", eje: 0, palma: [38, -14], de: -1, fija: 1 }, puño: { p: "puno", eje: -90, palma: [8, -28], de: 1 }, señala: { p: "indice", eje: -90, palma: [8, -28], de: 1 }, paz: { p: "paz", eje: -90, palma: [8, -28], de: 1, fija: 1 }, saluda: { p: "abierta", eje: -90, palma: [0, -30], de: 1, fija: 1 }, gesto: { p: "gesto", eje: -90, palma: [0, -30], de: 1 } };
  const RAD = Math.PI / 180, gira = ([x, y], g) => [x * Math.cos(g) - y * Math.sin(g), x * Math.sin(g) + y * Math.cos(g)], env = (g, a) => { while (g < a) g += 360; while (g >= a + 360) g -= 360; return g; };
  const codo = (S, M, a, b, dir) => { const dx = M[0] - S[0], dy = M[1] - S[1], D = Math.max(20, Math.min(Math.hypot(dx, dy), a + b - .5)), g = Math.acos(lim((a * a + D * D - b * b) / (2 * a * D), -1, 1)), t = Math.atan2(dy, dx) + dir * g; return [S[0] + Math.cos(t) * a, S[1] + Math.sin(t) * a]; };
  const REF = [[-70, 52], [84, 74]], LARGO = 315;
  /* Las poses se escriben para un cuerpo de referencia; aquí se pasan a las medidas de cada uno (cerca de la cara no se escalan). */
  function manoDe(q, l, M) { const i = l < 0 ? 0 : 1, S = q.hombros[i], k = (q.largo[0] + q.largo[1] + 30) / LARGO, u = suave((M[1] + 10) / 90); return [mz(M[0], S[0] + (M[0] - REF[i][0]) * k, u), mz(M[1], S[1] + (M[1] - REF[i][1]) * k, u)]; }
  const ejeDe = (m, l) => l === m.de ? m.eje : 180 - m.eje;
  /* De una pose (dónde va la mano y, si hace falta, el codo) a ángulos: a = brazo hacia afuera, b = doblez del codo, h = mano respecto al antebrazo. */
  /* Al levantar el brazo sube también el hombro (clavícula), y un poco hacia afuera. */
  const hombro = (q, l, a) => { const [x, y] = q.hombros[l < 0 ? 0 : 1], u = suave((a - 50) / 85), m = q.mujer && l < 0; return [x + (m ? 13 : l * 7) * u + (q.giroT || 0) * l * -7, y - (m ? 12 : 24) * u]; };
  function angulos(q, l, M0, pose, giro = 0, guia, sube) {
    if (sube == null) return angulos(q, l, M0, pose, giro, guia, angulos(q, l, M0, pose, giro, guia, 0).a);
    const m = MANO[pose] || MANO.suelta, S = hombro(q, l, sube), e = q.mano || 1, M = manoDe(q, l, M0), pal = [m.palma[0] * (l === m.de ? 1 : -1) * e, m.palma[1] * e], [a, b] = q.largo; let W = M, H = Math.hypot(...pal);
    if (m.fija) { const g = gira(pal, giro); W = [M[0] - g[0], M[1] - g[1]]; H = 0; }
    const T = a + b + H, k = lim(Math.hypot(W[0] - S[0], W[1] - S[1]) / (T * .94), .76, 1.03), E = guia && guia[2] > .5 ? manoDe(q, l, guia) : codo(S, W, a * k, b * k + H, W[1] < S[1] + 20 ? l : -l);
    const g1 = Math.atan2(E[1] - S[1], E[0] - S[0]) / RAD, g2 = Math.atan2(W[1] - E[1], W[0] - E[0]) / RAD, k1 = lim(Math.hypot(E[0] - S[0], E[1] - S[1]) / a, .74, 1.05), k2 = lim((Math.hypot(W[0] - E[0], W[1] - E[1]) - H) / b, .72, 1.05);
    let h = giro / RAD; if (m.fija) { h = env(ejeDe(m, l) + h - g2, -180); h = lim(h, -50, 50); }
    return { a: env(-l * (g1 - 90), -120), b: env(-l * (g2 - g1), -165), h: h * -l, k1, k2, pose };
  }
  /* Espalda: el torso se curva desde la cadera, se estira o se encoge y respira. en(x,y) dice dónde queda cada punto del dibujo; giro(y), cuánto rota ahí. */
  function columna(q, s) {
    const T = window.JDT_PIEZAS[q.id + "_c"], piv = T.y + T.h - 34, fi = s.inclina || 0, est = 1 + (s.estira || 0), an = 1 - (s.estira || 0) * .7, re = s.resp || 0, N = 48, tab = [[0, piv]], gi = h => { const u = lim(h / piv); return fi * u * (2 - u); };
    for (let i = 1; i <= N; i++) { const h = (i - .5) / N * piv, g = gi(h), dh = piv / N * est; tab.push([tab[i - 1][0] + Math.sin(g) * dh, tab[i - 1][1] - Math.cos(g) * dh]); }
    const punto = (x, y) => {
      const h = piv - y; if (h <= 0) return [x * mz(an, 1, lim(-h / 60)), y]; const g = gi(h), z = Math.min(h, piv) / piv * N, i = Math.min(N - 1, Math.floor(z)), k = z - i, X = mz(tab[i][0], tab[i + 1][0], k), Y = mz(tab[i][1], tab[i + 1][1], k), o = h - Math.min(h, piv), b = re * Math.sin(Math.PI * lim((h / piv - .25) / .85)), w = x * an * (1 + .014 * b) + (s.giroT || 0) * 11 * Math.max(0, 1 - ((x - 15) / 105) ** 2) * suave(h / piv * 1.6), sube = 2.6 * re * lim(h / piv) + (s.homb || 0) * suave(Math.abs(x - 15) / 80) * suave(h / piv * 1.8 - .8);
      return [X + Math.sin(g) * o + Math.cos(g) * w, Y - Math.cos(g) * o + Math.sin(g) * w - sube];
    };
    return { en: punto, giro: y => gi(piv - y), piv };
  }
  const porFilas = (n, col) => { const z = pz(n), fs = []; for (let y = z.y; ; y += 11) { const Y = Math.min(y, z.y + z.h); fs.push([Y, col.en(z.x, Y), col.en(z.x + z.w, Y)]); if (Y >= z.y + z.h) break; } malla(z, fs, 1.1); };
  const manoDePose = z => z.H || window.JDTM.POSES[z.pose] || window.JDTM.POSES.suelta;
  /* Hombro, codo y muñeca no llegan a la vez: k puede traer un avance para cada uno. Pasarse un poco (k<0 o k>1) es el impulso y el rebote. */
  function mezclaBrazo(A, B, k) {
    if (typeof k === "object") { const m = lim(k.b), cr = A.b * B.b < 0 ? Math.min(1, Math.abs(A.b - B.b) / 160) * .16 * Math.sin(Math.PI * m) : 0, lar = (n, u) => lim(mz(A[n], B[n], lim(u)), .72, 1.05) - cr; return { a: mz(A.a, B.a, k.a), b: mz(A.b, B.b, k.b), h: mz(A.h, B.h, k.h), k1: lar("k1", k.a), k2: lar("k2", k.b), pose: k.b < .5 ? A.pose : B.pose, H: window.JDTM.mezcla(manoDePose(A), manoDePose(B), k.h) }; }
    if (k <= 0) return A; if (k >= 1) return B; const v = n => mz(A[n], B[n], k), cruce = A.b * B.b < 0 ? Math.min(1, Math.abs(A.b - B.b) / 160) * .16 * Math.sin(Math.PI * k) : 0; return { a: v("a"), b: v("b"), h: v("h"), k1: v("k1") - cruce, k2: v("k2") - cruce, pose: k < .5 ? A.pose : B.pose, H: window.JDTM.mezcla(manoDePose(A), manoDePose(B), k) }; }
  /* Coloca la articulación: codo, pulso y centro de la palma en pantalla. */
  function arma(q, l, col, z) {
    const S0 = hombro(q, l, z.a), S = col.en(...S0), sig = -col.giro(S0[1]) * mz(.3, 1, lim((z.a + Math.abs(z.b) * .5 - 20) / 50)), n = `${q.id}_b${l < 0 ? "I" : "D"}`, [xl, xr] = window.JDT_PIEZAS[n].codo, cx = (xl + xr) / 2, g1 = -l * z.a * RAD - sig, g2 = g1 - l * z.b * RAD, [L1, L2] = q.largo;   // giros desde «colgando»
    const E = (v => [S[0] + v[0], S[1] + v[1]])(gira([cx, L1 * z.k1], g1)), W = (v => [E[0] + v[0], E[1] + v[1]])(gira([-cx, L2 * z.k2], g2)), m = MANO[z.pose] || MANO.suelta, e = q.mano || 1, rot = g2 + (90 - ejeDe(m, l)) * RAD - l * z.h * RAD, pal = gira([m.palma[0] * (l === m.de ? 1 : -1) * e, m.palma[1] * e], rot);
    return { q, l, z, n, S, E, W, cx, R: (xr - xl) / 2, g1, g2, m, e, rot, P: [W[0] + pal[0], W[1] + pal[1]] };
  }
  /* Pieza sin su contorno: con ella se tapa la línea donde se juntan brazo y antebrazo. */
  function sinBorde(n) { if (memo["i" + n]) return memo["i" + n]; const q = pz(n), k = document.createElement("canvas"); k.width = q.k.width; k.height = q.k.height; const x = k.getContext("2d"); x.drawImage(q.k, 0, 0); x.globalCompositeOperation = "destination-in"; for (let i = 0; i < 16; i++) x.drawImage(q.k, Math.cos(i * Math.PI / 8) * 5.6 * q.M, Math.sin(i * Math.PI / 8) * 5.6 * q.M); return memo["i" + n] = { ...q, k }; }
  /* cosa: lo que sostiene, entre el brazo y la mano · soloAbajo: repite antebrazo y mano por delante de la cara cuando el resto del brazo va detrás del torso */
  function brazo(z, cosa, soloAbajo, T) {
    const { q, l, n, S, E, W, cx, R, g1, g2, m, e, rot } = z, L1 = q.largo[0], todo = pz(n), dentro = sinBorde(n), col = window.JDT_PIEZAS[n].codo[2], x0 = todo.x - 4, w = todo.w + 8;
    const alto = f => { c.save(); c.translate(...S); c.rotate(g1); c.scale(1, z.z.k1); f(); c.restore(); }, bajo = f => { c.save(); c.translate(...E); c.rotate(g2); c.scale(1, z.z.k2); c.translate(-cx, -L1); f(); c.restore(); };
    const pinta = (p, y0, y1, hueco) => { c.save(); const arriba = y1 <= L1 + 1.01, gg = arriba ? g1 : g2, kk = arriba ? z.z.k1 : z.z.k2; const r = new Path2D(); r.rect(x0 - 40, y0, w + 80, y1 - y0); if (hueco) r.arc(cx, L1, hueco, 0, 7); c.clip(r, "evenodd"); c.imageSmoothingQuality = "high"; if (T) mallaTela(p, T, (x, y, dx, dy) => { const [u, v] = gira([dx, dy], -gg); return [x + u, y + v * .4 / kk]; }, { y0: y0 - 24, y1: y1 + 24 }); else c.drawImage(p.k, p.x, p.y, p.w, p.h); c.restore(); }, disco = (P, r, f) => { c.fillStyle = f; c.fill(elipse(P[0], P[1], r)); };
    // al doblar el brazo asoma la punta del codo, y por dentro queda el pliegue
    const un = (a, b) => { const x = a[0] - b[0], y = a[1] - b[1], h = Math.hypot(x, y) || 1; return [x / h, y / h]; }, ua = un(S, E), ub = un(W, E), su = [ua[0] + ub[0], ua[1] + ub[1]], hs = Math.hypot(...su) || 1, af = [-su[0] / hs, -su[1] / hs], dob = suave((Math.abs(z.z.b) - 35) / 70) * suave((178 - Math.abs(z.z.b)) / 25) * (q.id === "dani" ? 1 : q.mujer ? .35 : .6);
    const olecranon = (r, f) => { disco(E, r, f); if (dob < .02) return; const d = 13 * dob, r2 = r * .66, T2 = [E[0] + af[0] * (r - r2 + d), E[1] + af[1] * (r - r2 + d)], n = [-af[1], af[0]]; disco(T2, r2, f); c.beginPath(); [[E, r * .97, 1], [T2, r2, 1], [T2, r2, -1], [E, r * .97, -1]].forEach(([p, k, g], i) => { const a = i === 1 || i === 2 ? .35 : -.12, X = p[0] + n[0] * k * g * Math.cos(a) + af[0] * k * Math.sin(a), Y = p[1] + n[1] * k * g * Math.cos(a) + af[1] * k * Math.sin(a); i ? c.lineTo(X, Y) : c.moveTo(X, Y); }); c.fill(); };
    if (!soloAbajo) { alto(() => pinta(todo, todo.y - 2, L1 + 1)); olecranon(R - .5, TINTA); alto(() => pinta(dentro, todo.y - 2, L1 + 1)); olecranon(R - 5.8, col); }
    else if (q.mujer && l < 0) { alto(() => pinta(todo, 74, L1 + 1)); olecranon(R - .5, TINTA); alto(() => pinta(dentro, 74, L1 + 1)); olecranon(R - 5.8, col); }   // la manga entera va por delante del pelo
    if (cosa) cosa("mano", z); disco(W, 18.5 * e, TINTA); en(W[0], W[1], () => window.JDTM.pinta(c, manoDePose(z.z)), { rot: g2 - l * z.z.h * RAD + Math.PI, esc: e, ex: e * l });
    const fin = L1 + q.largo[1] - 2; bajo(() => pinta(todo, L1 - 1, fin, R * .82)); bajo(() => pinta(dentro, L1 - 1, fin)); bajo(() => { c.save(); c.beginPath(); c.rect(x0, fin - 3, w, 40); c.clip(); c.fillStyle = PIEL; c.fill(elipse(0, fin, 14.5 * e, 13 * e)); c.restore(); });
    if (q.id === "dani" && dob > .1) { const p = [E[0] - af[0] * R * .5, E[1] - af[1] * R * .5]; curva(p, [p[0] - af[0] * 9 + ub[0] * 5, p[1] - af[1] * 9 + ub[1] * 5], [p[0] - af[0] * 15 + ub[0] * 15, p[1] - af[1] * 15 + ub[1] * 15], 3, `rgba(150,72,34,${.75 * dob})`); }
  }
  /* ------------------------------------------------------------ piernas: en reposo son las del dibujo; al caminar se doblan por cadera, rodilla y tobillo */
  /* Articulación: dobla lo que queda después de J un ángulo g. El hueso no se curva: solo cambia la zona de la bisagra.
     Por fuera la tela se tensa y redondea; por dentro se junta en un pliegue, como la corva o la ingle. t: hacia dónde sigue el hueso. */
  function dobla([x, y], J, t, g, corre = 0, bulto = 0) {
    if (Math.abs(g) < .002) return [x, y]; const sg = g > 0 ? 1 : -1, n = [t[1] * sg, -t[0] * sg], rx = x - J[0] - n[0] * corre, ry = y - J[1] - n[1] * corre; let v = rx * t[0] + ry * t[1], u = rx * n[0] + ry * n[1], f;
    if (u <= 0) { const w = -u * Math.tan(Math.min(1.25, Math.abs(g) / 2)), L = w * 1.7 + 22, m = Math.abs(v); f = v > 0 ? g : 0; if (m < L) v = (v > 0 ? 1 : -1) * (w + (L - w) * m / L); }
    else { const h = Math.min(22, u * .55) + .01; f = g * suave((v + h) / (2 * h)); u += bulto * Math.sin(Math.min(1.57, Math.abs(g))) * Math.exp(-((v / 34) ** 2)); }
    const r = gira([n[0] * u + t[0] * v, n[1] * u + t[1] * v], f); return [J[0] + n[0] * corre + r[0], J[1] + n[1] * corre + r[1]];
  }
  /* Pierna: cadera, rodilla, tobillo y punta del pie. Muslo y pantorrilla miden siempre lo mismo; la rodilla solo abre hacia adelante y el tobillo no pasa de lo que da uno real. */
  function huesos(q, i) { const [C, A] = q.pierna[i], D = Math.hypot(A[0] - C[0], A[1] - C[1]), k = (q.rodilla - C[1]) / (A[1] - C[1]); return { C, A, t: [(A[0] - C[0]) / D, (A[1] - C[1]) / D], a: D * k, b: D * (1 - k), D, K: [mz(C[0], A[0], k), mz(C[1], A[1], k)] }; }
  function piernaEn(q, l, [dx, dy], rp, punta = 0) {
    const z = huesos(q, l < 0 ? 0 : 1), { C, A, t, a, b, D, K } = z; z.flex = 0; if (Math.abs(dx) + Math.abs(dy) + Math.abs(rp) + punta < .05) { const f = (x, y) => [x, y, 0]; f.z = z; return f; }
    const X = A[0] + dx - C[0], Y = A[1] + dy - C[1], d = Math.hypot(X, Y), falta = D - d, dob = falta > 0 ? falta * falta / (falta + 5) : 0, d1 = Math.max(D - dob, Math.abs(a - b) + 12), k = lim(d / d1, .9, 1.05);   // casi recta cede un poquito antes de doblar: así la rodilla no tiembla
    const al = Math.acos(lim((a * a + d1 * d1 - b * b) / (2 * a * d1), -1, 1)), kn = Math.PI - Math.acos(lim((a * a + b * b - d1 * d1) / (2 * a * b), -1, 1)), g0 = Math.atan2(Y, X) - Math.atan2(t[1], t[0]), g1 = g0 - al, g2 = g1 + kn, pie = lim(rp - g2, -.85, .5), m = l < 0 && !q.lado ? 0 : 1, B = [A[0] + 58, A[1] + 88]; Object.assign(z, { g1, flex: kn, pie });
    const f = (x, y) => {
      let p = [x, y]; const e = suave((y - A[1] + 8) / 14); let g = 0;
      if (e > 0) { if (punta && m) { const w = suave((x - B[0] + 14) / 28) * punta; if (w > 0) { const r = gira([p[0] - B[0], p[1] - B[1]], -w); p = [B[0] + r[0], B[1] + r[1]]; } } const r = gira([p[0] - A[0], p[1] - A[1]], pie * e); p = [A[0] + r[0], A[1] + r[1]]; g += pie * e; }
      if (k !== 1) { const v = lim((p[0] - C[0]) * t[0] + (p[1] - C[1]) * t[1], 0, D) * (k - 1); p = [p[0] + t[0] * v, p[1] + t[1] * v]; }
      const v = (y - K[1]) / 30; p = dobla(p, [C[0] + t[0] * a * k, C[1] + t[1] * a * k], t, kn, 8, 9); g += kn * suave(.5 + v * .5);
      p = dobla(p, C, t, g1, 0, 0); return [p[0], p[1], g + g1 * suave((y - C[1]) / 60 + .5)];
    }; f.z = z; return f;
  }
  /* Pliegues de la tela detrás de la rodilla: salen al doblarla y se borran al estirarla. */
  const TELA = { leo: ["#0B090C", "#4A424C"], vale: ["#0B090C", "#5A4C50"], nico: ["#0B090C", "#4A424C"], dani: ["#5A3A26", "#C89A6C"] };
  function borde(n) { if (memo["w" + n]) return memo["w" + n]; const q = pz(n), z = huesos(ELENCO[n.split("_")[0]], n.endsWith("I") ? 0 : 1), y = Math.round((z.K[1] - q.y) * q.M), d = q.k.getContext("2d").getImageData(0, y, q.k.width, 1).data; let a = 0, b = q.k.width - 1; while (d[a * 4 + 3] < 120 && a < b) a++; while (d[b * 4 + 3] < 120 && b > a) b--; return memo["w" + n] = [q.x + a / q.M, q.x + b / q.M]; }
  function corva(id, n, F) {
    const z = F.z, v = suave(((z.flex || 0) - .22) / .55); if (v < .03) return; const [x0, x1] = borde(id + "_" + n), w = x1 - x0, y = z.K[1], [osc, luz] = TELA[id];
    [[2, -3, .3, -17, .52, -20], [3, 3, .26, 3, .44, 1], [2, 9, .28, 21, .5, 27]].forEach(([dx, dy, a, ya, b, yb], i) => { const P = [F(x0 + 3 + dx, y + dy), F(x0 + w * a, y + ya), F(x0 + w * b * (.6 + .4 * v), y + yb)], g = c.globalAlpha, cuna = (d, gr, col, k) => { c.globalAlpha = g * v * k; c.beginPath(); c.moveTo(P[0][0], P[0][1] + d - gr); c.quadraticCurveTo(P[1][0], P[1][1] + d - gr * .7, P[2][0], P[2][1] + d); c.quadraticCurveTo(P[1][0], P[1][1] + d + gr * .7, P[0][0], P[0][1] + d + gr); c.fillStyle = col; c.fill(); }; cuna(4.2, 1.6, luz, .5); cuna(0, 2.7 - i * .3, osc, 1); c.globalAlpha = g; });
  }
  const NOM = l => l < 0 ? "I" : "D";
  const cajaDe = n => { if (n.endsWith("_cara")) { const k = caraDe(n.split("_")[0]); return { x: k.x, y: k.y, w: k.w, h: k.h }; } const z = pz(n); return { x: z.x, y: z.y, w: z.w, h: z.h, codo: ELENCO[n.split("_")[0]].largo[0], ...rejilla(n, z) }; };
  /* Las piernas llevan más puntos en cadera, rodilla y tobillo, que es donde se doblan. */
  const rejilla = (n, z) => { const m = n.match(/^(\w+)_p([ID])$/); if (!m) return {}; const { C, K, A } = huesos(ELENCO[m[1]], m[2] === "I" ? 0 : 1), Y = [z.y, z.y + z.h], pon = (c, r, p) => { for (let y = c - r; y <= c + r; y += p) if (y > z.y + 5 && y < z.y + z.h - 5) Y.push(y); }; pon(C[1], 48, 16); pon(K[1], 80, 10); pon(A[1], 24, 8); for (let y = z.y; y < z.y + z.h; y += 34) if (Y.every(v => Math.abs(v - y) > 14)) Y.push(y); const N = 11; return { filas: Y.sort((a, b) => a - b), cols: Array.from({ length: N + 1 }, (_, i) => z.x + z.w * i / N) }; };
  const piezasDe = id => ["cara", "c", "bI", "bD", "pI", "pD", ...(id === "vale" ? ["abrigo"] : id === "nico" ? ["mochila"] : [])].map(n => id + "_" + n);
  /* Esqueleto de un instante: dónde queda cada punto de cada pieza, sin física. Lo usan el dibujo y el simulador. */
  function esqueleto(id, s, pend) {
    const q = ELENCO[id]; q.id = id; q.giroT = s.giroT || 0; const p0 = s.piernas || { I: [0, 0], D: [0, 0], rot: [0, 0] }, cx = s.cadX || 0, pasa = p0.k || 0, centro = [0, 1].map(i => (q.pierna[i][0][0] - q.pierna[i][1][0]) * .8 * pasa), pie = [p0.I, p0.D].map((v, i) => [v[0] + centro[i], v[1]]);
    /* Al andar, la cadera sube y baja lo que obligan las piernas: alta cuando un pie pasa debajo, baja con los dos apoyados. */
    const baja = pasa ? pasa * pie.map((v, i) => { const h = huesos(q, i), X = h.A[0] + v[0] - cx - h.C[0], Y = h.A[1] + v[1] - h.C[1], L = h.D * .999; return Y - Math.sqrt(Math.max(1, L * L - X * X)); }).reduce((a, b) => 5 * Math.log(Math.exp(a / 5) + Math.exp(b / 5))) : 0, cy = (s.cadY || 0) + baja, col = columna(q, s), p = s.piernas ? { I: [pie[0][0] - cx, pie[0][1] - cy], D: [pie[1][0] - cx, pie[1][1] - cy], rot: p0.rot, punta: p0.punta || [0, 0] } : { ...p0, punta: [0, 0] }; q.lado = pasa > .5 && id !== "vale" || id === "vale";
    const T = s.trans || { a: s, b: s, k: 1 }, uno = (l, v) => l < 0 ? angulos(q, -1, v.manoI, v.poseI, v.rotI, v.codoI) : angulos(q, 1, v.manoD, v.poseD, v.rotD, v.codoD), calc = (l, T) => T.k >= 1 && !T.ks ? uno(l, T.b) : mezclaBrazo(uno(l, T.a), uno(l, T.b), T.ks || T.k), v = T.k < .5 ? T.a : T.b;
    const lado = l => { const z = { ...calc(l, T) }, A = s.antes && s.antes.trans, su = lim((52 - z.a) / 24) * (s.caja || (l < 0 ? v.codoI : v.codoD)?.[2] ? .12 : 1); if (A && !s.caja) { const w = calc(l, A), m = MANO[z.pose] || MANO.suelta, d = lim((z.a + z.b) - (w.a + w.b), -60, 60); z.h -= lim(d * (m.fija ? .35 : .8), -26, 26); } let H = manoDePose(z).slice(), t = (s.t || 0) + (l < 0 ? 3.7 : 0), rap = 0; if (A) { const w = s.caja ? z : calc(l, A); rap = lim(Math.abs((z.a + z.b) - (w.a + w.b)) / 45); }
      // dedos vivos: se mueven un poco cada uno por su lado, se abren al alzar la voz y se quedan atrás cuando la mano va rápido
      const quieta = H[1] > .7 && H[2] > .7 ? .25 : 1; for (let i = 1; i < 5; i++) H[i] = H[i] + quieta * (.035 * Math.sin(t * 1.9 + i * .9) + .025 * Math.sin(t * 3.1 + i * 1.7) - (H[i] < .5 ? .05 * (s.abre || 0) : 0)) + (H[i] < .5 ? rap * (.1 + i * .035) : 0); H[5] += quieta * (.12 * Math.sin(t * 1.3 + l) + .3 * (s.abre || 0) * (H[0] < .5 ? 1 : 0)); z.H = H;
      if (pend) { const [x, y] = pend[NOM(l)]; z.a += x; z.b += y; z.h += y * .5; } const o = arma(q, l, col, z); o.suelto = su; return o; }, bI = lado(-1), bD = lado(1);
    const [nx, ny] = col.en(2, -30), rotC = col.giro(-30) * .62 + (s.ladeo || 0), pi = { I: piernaEn(q, -1, p.I, p.rot[0], p.punta[0]), D: piernaEn(q, 1, p.D, p.rot[1], p.punta[1]) };
    const deBrazo = b => { const L1 = q.largo[0]; return (x, y) => { const u = y < L1, r = u ? gira([x, y * b.z.k1], b.g1) : gira([x - b.cx, (y - L1) * b.z.k2], b.g2), O = u ? b.S : b.E; return [O[0] + r[0], O[1] + r[1], u ? b.g1 : b.g2]; }; };
    const deTorso = (x, y) => { const v = col.en(x, y); return [v[0], v[1], col.giro(y)]; }, F = { cara: (x, y) => { const r = gira([x + (s.cabX || 0), y - 14 + (s.cabY || 0)], rotC); return [nx + r[0], ny + r[1], rotC]; }, c: deTorso, abrigo: deTorso, mochila: deTorso, bI: deBrazo(bI), bD: deBrazo(bD), pI: pi.I, pD: pi.D }, piezas = {}; for (const n of piezasDe(id)) piezas[n] = F[n.slice(id.length + 1)];
    const B = b => ({ S: b.S, E: b.E, P: b.P, l: b.l, suelto: b.suelto });
    return { q, col, T, v, lado: pasa > .5 && id !== "vale", pi, bI, bD, p, cx, cy, nx, ny, rotC, piezas, brazos: { I: B(bI), D: B(bD) }, ox: (s.espejo ? -1 : 1) * (s.x || 0) / (s.esc || 1) + cx, oy: (s.y || 0) / (s.esc || 1) + cy - (s.salto || 0), viento: (s.viento || 0) };
  }
  const fisica = (clave, id, t, sEn) => { const cajas = {}; piezasDe(id).forEach(n => cajas[n] = cajaDe(n)); return window.JDTF.hasta(clave, id, cajas, t, (T, pend) => esqueleto(id, sEn(T), pend)); };
  /* Cordones, collar y cadena: contorno, color y eslabones. */
  function cuerdas(f, n, X) { if (f) f.cuerdas.forEach(k => { if (k.d.de !== n || !k.q) return; const p = k.q.map(z => [z[0] - k.base[0], z[1] - k.base[1]]), via = (w, col, pun) => { c.beginPath(); c.moveTo(...p[0]); for (let i = 1; i < p.length - 1; i++) c.quadraticCurveTo(...p[i], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); c.lineTo(...p[p.length - 1]); c.lineWidth = w; c.strokeStyle = col; c.lineJoin = "round"; c.lineCap = pun ? "butt" : "round"; c.setLineDash(pun || []); c.stroke(); c.setLineDash([]); }; via(k.d.g + 4.6, k.d.tinta || TINTA); via(k.d.g, k.d.col, k.d.eslabon); if (!k.d.eslabon) { const a = p[p.length - 1], b = p[p.length - 2]; traza([[mz(a[0], b[0], .9), mz(a[1], b[1], .9)], a], k.d.g * .9, "rgba(60,30,10,.38)"); } }); }
  /* Orilla de una pieza a cada altura: [y, izquierda, derecha] y el color de la tela junto a cada una. */
  function orilla(n) {
    if (memo["o" + n]) return memo["o" + n]; const q = pz(n), w = q.k.width, h = q.k.height, d = q.k.getContext("2d").getImageData(0, 0, w, h).data, L = [];
    for (let y = Math.ceil(q.y / 6) * 6; y < q.y + q.h - 2; y += 6) { const Y = Math.round((y - q.y) * q.M) * w; let a = 0, b = w - 1; while (a < b && d[(Y + a) * 4 + 3] < 120) a++; while (b > a && d[(Y + b) * 4 + 3] < 120) b--; if (b - a < 12) continue; const col = x => { const i = (Y + Math.round(x)) * 4; return [d[i], d[i + 1], d[i + 2]]; }; L.push([y, q.x + a / q.M, q.x + b / q.M, col(a + 15 * q.M), col(b - 15 * q.M)]); }
    return memo["o" + n] = L;
  }
  /* Axila: al subir el brazo, la tela (o la piel) une la manga con el costado en una curva, en vez de dejar un corte. Devuelve cómo pintarla detrás y por encima del torso. */
  function axila(id, b, piezas, f) {
    const l = b.l, k = l < 0 ? suave((b.z.a - 63) / 10) : suave((b.z.a - 46) / 24), m = l < 0 ? 2 : 1, t = l < 0 ? 1 : 2; if (k < .03) return null;
    const pon = (n, F, i) => { const T = f && f.telas[n]; return orilla(n).map(r => { const x = r[i] + (i === 1 ? 2.4 : -2.4), v = F(x, r[0]), o = T ? T.en(x, r[0]) : [0, 0]; return [v[0] + o[0], v[1] + o[1], r[0], r[i + 2]]; }); };
    // las dos orillas se alargan hacia el hombro: ahí se cruzan aunque el dibujo no llegue
    const alarga = (L, d) => { const a = L[0], z = L[Math.min(7, L.length - 1)], x = a[0] - z[0], y = a[1] - z[1], h = Math.hypot(x, y) || 1; return [[a[0] + x / h * d, a[1] + y / h * d, a[2], a[3]], ...L]; }, hy = b.q.hombros[l < 0 ? 0 : 1][1];
    const A = alarga(pon(b.n, piezas[b.n], m).filter(p => p[2] > 26 && p[2] < (id === "dani" ? 98 : id === "vale" ? 62 : 138)), 190), B = alarga(pon(id + "_c", piezas[id + "_c"], t).filter(p => p[2] > hy + (id === "nico" ? 62 : 34) && p[2] < 300), 220); let c0 = null;
    for (let i = 1; i < A.length && !c0; i++) for (let j = 1; j < B.length; j++) { const [p, q, r, s] = [A[i - 1], A[i], B[j - 1], B[j]], d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0]); if (Math.abs(d) < 1e-6) continue; const u = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d, v = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / d; if (u >= 0 && u <= 1 && v >= 0 && v <= 1) { c0 = { i, j, P: [mz(p[0], q[0], u), mz(p[1], q[1], u)] }; break; } }
    if (!c0) { let me = 1e9; for (let i = 1; i < A.length; i++) for (let j = 1; j < B.length; j++) { const d = Math.hypot(A[i][0] - B[j][0], A[i][1] - B[j][1]); if (d < me) { me = d; c0 = { i, j, P: [(A[i][0] + B[j][0]) / 2, (A[i][1] + B[j][1]) / 2] }; } } if (me > 46) c0 = null; }   // no se cruzan por poco: se toma donde más se acercan
    if (!c0) return null; const piel = id === "vale", sigue = (L, i, lar) => { let d = 0, a = c0.P, n = i; const T = [a]; while (n < L.length) { const h = Math.hypot(L[n][0] - a[0], L[n][1] - a[1]); if (d + h >= lar) { const u = (lar - d) / h; T.push([mz(a[0], L[n][0], u), mz(a[1], L[n][1], u), 0, L[n][3]]); break; } d += h; a = L[n]; T.push(a); n++; } return T; };
    const la = sigue(A, c0.i, (piel ? 40 : id === "dani" ? 40 : 62) * k + (c0.i === 1 ? Math.hypot(A[1][0] - c0.P[0], A[1][1] - c0.P[1]) * (piel ? .4 : id === "dani" ? .62 : .85) : 0)), lb = sigue(B, c0.j, (piel ? 66 : 92) * k), a = la[la.length - 1], z = lb[lb.length - 1], I = c0.P, rgb = (v, d) => v ? `rgb(${v.join()})` : d, ca = piel ? "#E38C5A" : rgb(A[Math.max(0, c0.i - 1)][3], "#2b252b"), correa = id === "nico", cb = piel || correa ? ca : rgb(z[3] || B[c0.j][3], ca), g = c.createLinearGradient(a[0], a[1], z[0], z[1]); g.addColorStop(.1, ca); g.addColorStop(.8, cb);
    const dentro = [-l * 26, -8], ctl = [mz(I[0], (a[0] + z[0]) / 2, .1), mz(I[1], (a[1] + z[1]) / 2, .1)];
    const tira = (w) => { const L = orilla(id + "_c").filter(r => r[0] > -14 && r[0] < 45).map(r => piezas[id + "_c"](r[1] + 1.5, r[0])), t0 = L[0], t1 = L[L.length - 1], gp = c.createLinearGradient(t0[0], t0[1], t1[0], t1[1]); gp.addColorStop(0, "#FDAE75"); gp.addColorStop(.5, "#FBAA72"); gp.addColorStop(.66, "#E38C5A"); gp.addColorStop(1, "#E38C5A"); c.beginPath(); L.slice(w > 9 ? 3 : 0).forEach((v, i) => i ? c.lineTo(v[0], v[1]) : c.moveTo(v[0], v[1])); c.lineWidth = w; c.lineCap = "butt"; c.lineJoin = "round"; c.strokeStyle = gp; c.stroke(); };
    return {
      detras() { if (piel && l < 0) tira(20); c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo(...ctl, z[0], z[1]); c.lineTo(z[0] + dentro[0], z[1]); c.lineTo(I[0] + dentro[0], I[1] - 24); if (!piel) c.lineTo(b.S[0] - l * 6, b.S[1]); const u = la[Math.max(0, la.length - 2)], dx = a[0] - u[0], dy = a[1] - u[1], h = Math.hypot(dx, dy) || 1, n = [dy / h * l, -dx / h * l]; c.lineTo(a[0] + n[0] * (piel ? 5 : 12), a[1] + n[1] * (piel ? 5 : 12)); c.closePath(); c.fillStyle = g; c.fill(); c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo(...ctl, z[0], z[1]); c.lineWidth = 5.4; c.lineCap = "round"; c.strokeStyle = TINTA; c.stroke(); },
      encima() {
        if (piel) { if (l < 0) tira(7);
          const w = c.globalAlpha, q = [mz(I[0], z[0], .3) + l * 7, mz(I[1], z[1], .3) - 8]; c.globalAlpha = w * k * .8; curva(q, [q[0] + l * 1, q[1] - 11], [q[0] + l * 7, q[1] - 20], 2.8, "#B5623A"); c.globalAlpha = w; return; }
        if (!correa && lb.length > 1) { const L = lb.slice(0, -1), n = L.length; if (n > 1) { c.save(); c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = cb; for (let i = 1; i < n; i++) { const u = i / n; c.lineWidth = 9 * (1 - u ** 3) + 1; c.beginPath(); c.moveTo(L[i - 1][0], L[i - 1][1]); c.lineTo(L[i][0], L[i][1]); c.stroke(); } c.restore(); } }
        if (id === "nico") return; const w = c.globalAlpha; c.fillStyle = "#0D0A0E"; [[-40, -20, 3.2]].forEach(([x, y, r]) => { c.globalAlpha = w * k * .8; const q = [I[0] - l * -4, I[1] + 6], e = [I[0] + l * x * k, I[1] + y * k + 6], mx = (q[0] + e[0]) / 2, my = (q[1] + e[1]) / 2 + 5; c.beginPath(); c.moveTo(q[0], q[1] - r / 2); c.quadraticCurveTo(mx, my - r / 2, ...e); c.quadraticCurveTo(mx, my + r / 2, q[0], q[1] + r / 2); c.fill(); }); c.globalAlpha = w;
      },
    };
  }
  /* Espalda de la chaqueta: se ve por dentro, porque cuelga detrás del cuerpo. */
  function manto(m) {
    const { nx, ny } = m.d, p = m.q.map((z, k) => { const i = k % nx, v = Math.floor(k / nx) / (ny - 1), e = i > 0 && i < nx - 1 ? 1 : .4; return [z[0] - m.base[0] + 5 * e * v * Math.sin(i * 2.4 + v * 2.2), z[1] - m.base[1] + 8.5 * v * v * Math.sin(i * 1.75 + .8)]; }), en_ = (i, j) => p[j * nx + i], fila = j => Array.from({ length: nx }, (_, i) => en_(i, j)), col = i => Array.from({ length: ny }, (_, j) => en_(i, j));
    const sigue = L => { for (let i = 1; i < L.length - 1; i++) c.quadraticCurveTo(...L[i], (L[i][0] + L[i + 1][0]) / 2, (L[i][1] + L[i + 1][1]) / 2); c.lineTo(...L[L.length - 1]); }, forma = (...Ls) => { c.beginPath(); c.moveTo(...Ls[0][0]); Ls.forEach((L, k) => { if (k) c.lineTo(...L[0]); sigue(L); }); };
    const O = [...fila(0), ...col(nx - 1).slice(1), ...fila(ny - 1).reverse().slice(1), ...col(0).reverse().slice(1, -1)], medio = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], contorno = () => { c.beginPath(); c.moveTo(...medio(O[O.length - 1], O[0])); O.forEach((v, i) => c.quadraticCurveTo(...v, ...medio(v, O[(i + 1) % O.length]))); c.closePath(); }; c.lineJoin = c.lineCap = "round";
    contorno(); const [x0, x1] = [Math.min(...O.map(v => v[0])), Math.max(...O.map(v => v[0]))], g = c.createLinearGradient(x0, 0, x1, 0); [[0, "#FAE6CC"], [.12, "#F6DFC3"], [.32, "#DFC5AA"], [.5, "#D3B699"], [.68, "#DFC5AA"], [.88, "#F6DFC3"], [1, "#FAE6CC"]].forEach(z => g.addColorStop(...z)); c.fillStyle = g; c.fill(); c.save(); c.clip();
    const D = fila(ny - 2), B = fila(ny - 1).reverse(); forma(D, B); c.closePath(); c.fillStyle = "rgba(176,130,104,.55)"; c.fill(); forma(D); c.lineWidth = 2.6; c.strokeStyle = "rgba(91,64,52,.85)"; c.stroke();        // vuelta del borde de abajo
    const pliegue = (L, w, col) => { const n = L.length; c.strokeStyle = col; for (let k = 1; k < n; k++) { c.lineWidth = w * Math.sin(Math.PI * Math.pow(k / n, .7)) + .3; c.beginPath(); c.moveTo(...L[k - 1]); c.lineTo(...L[k]); c.stroke(); } }, fino = L => { const R = []; for (let i = 1; i < L.length; i++) for (let u = 0; u < 1; u += .25) R.push([mz(L[i - 1][0], L[i][0], u), mz(L[i - 1][1], L[i][1], u)]); return R; };
    const diag = (i0, di, j0, n) => fino(Array.from({ length: n }, (_, k) => { const x = Math.max(0, Math.min(nx - 1, i0 + di * k)), i = Math.min(nx - 2, Math.floor(x)), u = x - i, j = Math.min(ny - 1, j0 + k), A = en_(i, j), Z = en_(i + 1, j); return [mz(A[0], Z[0], u), mz(A[1], Z[1], u)]; }));
    [[.5, .38, 1, 6, 4.4], [.3, .12, 3, 6, 3.6], [2, .3, 2, 5, 3], [3.4, .08, 4, 5, 3.2]].forEach(([i, d, j, n, w]) => { [[i, d], [nx - 1 - i, -d]].forEach(([a, e]) => { const L = diag(a, e, j, n); pliegue(L.map(v => [v[0] + 3, v[1]]), w * 1.5, "rgba(255,244,226,.5)"); pliegue(L, w, "rgba(120,84,66,.8)"); }); });
    c.restore(); contorno(); c.lineWidth = 5.6; c.strokeStyle = TINTA; c.stroke();
  }
  function persona(id, s) {
    const f = s.fis, e = esqueleto(id, s, f && f.pend), { q, v, bI, bD, cx, cy, nx, ny, rotC, piezas } = e;
    en(s.x, s.y + (q.baja || 0) * (s.esc || 1), () => {
      if (window.__revisa) window.__mano = { I: [bI.W[0], bI.W[1]], D: [bD.W[0], bD.W[1]] };
      // Brazo levantado: el hombro sale por detrás del torso (no se pega encima del pecho) y el antebrazo pasa por delante de la cara.
      const ID = bD.z.a > 68, II = bI.z.a > 68, alza = z => z.W[1] < z.S[1] + 40, delante = !ID && (v.lejosDelante ?? bD.P[0] < q.hombros[1][0] - 22), tela = n => { const N = id + "_" + n, T = f ? f.telas[N] : LISA(N), F = piezas[N]; mallaTela(n === "pI" && e.lado ? deLado(N) : pz(N), T, (x, y, dx, dy) => { const w = F(x, y); return [w[0] + dx, w[1] + dy]; }); if (n[0] === "p") corva(id, n, F); cuerdas(f, N); }, br = (b, solo) => brazo(b, s.objeto, solo, f && f.telas[b.n]), cerca = () => br(bI, II);
      const suelo = f => en(cx, cy - (s.salto || 0), f);
      const cuerpo = () => {
        if (s.piernas) { const al = lim((s.salto || 0) / 150); c.fillStyle = `rgba(40,30,60,${.28 - al * .16})`; c.fill(elipse(q.pierna[0][1][0] * .5 + q.pierna[1][1][0] * .5 + 20, 850 - (q.baja || 0), 158 * (1 - al * .35), 17 * (1 - al * .35))); }
        suelo(() => {
          if (id === "vale") f && f.manto && f.manto.q ? manto(f.manto) : tela("abrigo"); if (id === "nico") tela("mochila");
          if (!delante) br(bD);
          if (II) br(bI);
          const ax = [!delante && axila(id, bD, piezas, f), II && axila(id, bI, piezas, f)].filter(Boolean); ax.forEach(a => a.detras());
          tela("pD"); tela("pI"); tela("c"); ax.forEach(a => a.encima());
          en(nx, ny, () => { c.translate(s.cabX || 0, -14 + (s.cabY || 0)); cabeza(q, { ...s, rotC }); }, { rot: rotC });
          if (s.objeto) { const [ox, oy] = e.col.en(0, 200); en(ox, oy, () => { c.translate(0, -200); s.objeto("medio", bI, bD); }, { rot: e.col.giro(200) }); }
          if (delante) br(bD); else if (alza(bD)) br(bD, true);
        });
      };
      if (s.parte !== "brazo") cuerpo();
      if (s.parte !== "cuerpo") suelo(cerca);                              // el brazo de adelante se puede dibujar aparte, por encima de la caja
    }, { esc: s.esc || 1, ex: (s.esc || 1) * (s.espejo ? -1 : 1), rot: s.rot || 0 });
  }
  const LISA = n => memo["t" + n] ||= new window.JDTF.Tela(n, cajaDe(n));    // malla quieta, para dibujar sin física
  window.JDTE = { W, H, ORO, ORO2, TINTA, mz, lim, suave, pista, CURVA, rnd, tono, caja, elipse, en, traza, curva, texto, pieza, persona, fisica, P, ELENCO, NEGRO, AMBAR, CREMA, BLANCO, KAKI, PIEL, usa: x => { c = x; }, lienzo: () => c };
})();
