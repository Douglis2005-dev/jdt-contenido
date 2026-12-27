/* JDT Estudio · manos: una sola mano articulada para todas las poses. Palma, cuatro dedos de tres falanges y pulgar, en 3D sencillo:
   x a lo ancho (pulgar en -x viendo la palma), y hacia los dedos (negativo), z hacia la palma. Se gira sobre el antebrazo y se proyecta.
   Una pose es solo una lista de números, así que entre dos poses siempre hay camino: los dedos se cierran, se abren y la mano voltea sin saltos. */
(() => {
  const lim = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), sv = k => { k = lim(k); return k * k * (3 - 2 * k); }, mz = (a, b, k) => a + (b - a) * k, PI = Math.PI;
  /* [giro (0 palma, 1 dorso), cierre índice, medio, anular, meñique, abanico, pulgar: dir. primera falange x,y,z, segunda falange x,y,z, V entre índice y medio] */
  const POSES = {
    abierta: [0, .02, 0, .02, .04, 1, -.86, -.5, .1, -.6, -.8, .05, 0], saluda: [0, .02, 0, .02, .04, 1.05, -.86, -.5, .1, -.6, -.8, .05, 0],
    gesto: [0, .1, .06, .1, .15, .5, -.8, -.56, .18, -.42, -.9, .1, 0],
    puño: [0, 1, 1, 1, 1, .1, -.22, -.72, .66, .95, -.2, .3, 0],
    señala: [0, .02, 1, 1, 1, .1, -.16, -.7, .68, .95, -.22, .3, 0],
    paz: [0, .02, .02, 1, 1, .7, .02, -.72, .7, .96, -.12, .3, 1],
    suelta: [1, .24, .28, .32, .34, .25, -.62, -.78, .12, -.12, -.98, .2, 0],
    agarra: [1, .8, .84, .88, .9, .1, -.7, -.7, .2, .1, -.98, .3, 0],
    pulgar: [1, 1, 1, 1, 1, .05, -.94, -.34, .06, -.99, .1, 0, 0],
  };
  const DEDO = [[-16.8, -41, .9, -.1], [-3.4, -44, 1.03, -.015], [10.6, -42, .95, .085], [22, -36.5, .76, .24]], FAL = [20, 14.5, 11], R = 7.1, TINTA_ = 4.9, RP = 9.2;
  const mezcla = (A, B, k) => A.map((v, i) => { const u = i >= 1 && i <= 4 ? lim(k * 1.18 - (4 - i) * .055, -.06, 1.06) : lim(k, 0, 1); return mz(v, B[i], u); });
  /* Puntos de la mano ya girados: cada dedo como una línea de 4 puntos [x, y, z]. */
  function huesos(H) {
    const f = H[0] * PI, co = Math.cos(f), se = Math.sin(f), g = ([x, y, z]) => [x * co + z * se, y, z * co - x * se];
    const dedos = DEDO.map(([x, y, e, ab], i) => { const c = H[1 + i], sp = ab * H[5] * (1 - lim(c) * .85) * 1.55 + (H[12] || 0) * (i === 0 ? -.13 : i === 1 ? .34 : 0) * (1 - lim(c)), F = [c * 1.5, c * 1.78, c * 1.15], P = [[x, y, 0]]; let a = .04; F.forEach((v, j) => { a += v; const L = FAL[j] * e, q = P[j], up = Math.cos(a) * L; P.push([q[0] + Math.sin(sp) * up, q[1] - Math.cos(sp) * up, q[2] + Math.sin(a) * L]); }); return P.map(g); });
    const n = (x, y, z) => { const h = Math.hypot(x, y, z) || 1; return [x / h, y / h, z / h]; }, d1 = n(H[6], H[7], H[8]), d2 = n(H[9], H[10], H[11]), T = [[-13, -11, 3]]; T.push(d1.map((v, i) => T[0][i] + v * 23)); T.push(d2.map((v, i) => T[1][i] + v * 17)); 
    return { dedos, pulgar: T.map(g), palma: [[-9.5, 6, 0], [-12, -12, 0], [-14.5, -35, 0], [-3, -38, 0], [16.5, -33, 0], [13, -10, 0], [9.5, 6, 0]].map(g), co, se };
  }
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), tono = (a, b, k) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(mz(v, B[i], k))).join()})`; };
  function pinta(c, H, { piel = "#FBAC74", sombra = "#E48E5D", linea = "#99492A", tinta = "#110C0E" } = {}) {
    const { dedos, pulgar, palma, co, se } = huesos(H), via = P => { c.beginPath(); c.moveTo(P[0][0], P[0][1]); for (let i = 1; i < P.length; i++) c.lineTo(P[i][0], P[i][1] + (P[i][0] === P[i - 1][0] && P[i][1] === P[i - 1][1] ? .01 : 0)); }, traz = (P, w, col) => { via(P); c.lineWidth = w; c.strokeStyle = col; c.stroke(); };
    const cierra = [H[1], H[2], H[3], H[4]], Z = (P, de = 1) => P.slice(de).reduce((s, p) => s + p[2], 0) / (P.length - de);
    c.save(); c.lineCap = c.lineJoin = "round";
    const partes = [...dedos.map((P, i) => ({ P, r: R * (i === 3 ? .92 : 1), i, z: Z(P) })), { P: pulgar, r: 7.9, i: 4, z: Z(pulgar) }];
    const forma = (p, w) => traz(p.P, p.r * 2 + w, w ? tinta : p.piel || piel);
    // 1. lo que queda por detrás de la palma
    const atras = partes.filter(p => p.z < -5).sort((a, b) => a.z - b.z); atras.forEach(p => { forma(p, TINTA_ * 2); forma({ ...p, piel: p.i < 4 ? tono(piel, sombra, sv((-p.z - 12) / 12)) : piel }, 0); });
    // 2. palma y dedos en el mismo plano: primero toda la tinta, luego toda la piel
    const plano = partes.filter(p => p.z >= -5), casco = (w, col) => { via(palma); c.closePath(); c.lineWidth = RP * 2 + w; c.strokeStyle = col; c.stroke(); c.fillStyle = col; c.fill(); };
    casco(TINTA_ * 2, tinta); plano.forEach(p => forma(p, TINTA_ * 2)); plano.filter(p => p.z <= 9).forEach(p => forma(p, 0)); casco(0, piel);
    // la raíz del dedo se une a la palma sin raya, mientras no esté cerrado
    atras.forEach(p => { const k = p.i < 4 ? 1 - sv((cierra[p.i] - .42) / .25) : 1; if (k < .03) return; const [a, b] = p.P, u = p.i < 4 ? .5 : .62; c.globalAlpha = k; traz([a, [mz(a[0], b[0], u), mz(a[1], b[1], u)]], p.r * 2, piel); c.globalAlpha = 1; });
    // 3. nudillos del dorso y líneas de la palma
    const dorso = sv(-co * 1.6), pal = sv(co * 1.6), abre = 1 - lim((cierra[1] + cierra[2]) / 2), cv = (a, b, d, w, col, al) => { if (al < .03) return; c.globalAlpha = al; c.beginPath(); c.moveTo(a[0] * co, a[1]); c.quadraticCurveTo(b[0] * co, b[1], d[0] * co, d[1]); c.lineWidth = w; c.strokeStyle = col; c.stroke(); c.globalAlpha = 1; };
    cv([-15, -27], [0, -15], [13, -27], 3, linea, pal * sv(abre * 1.6 - .5)); cv([-6.5, -19], [-1, -13], [-2.5, -2], 3, linea, pal * sv(abre * 1.6 - .5));
    if (dorso > .05) [[-10.5, 0], [3.6, 1], [16.4, 2]].forEach(([x, i]) => { const k = sv((cierra[i] + cierra[i + 1]) / 2 * 1.7 - .55); cv([x, -46 + i * 1.6 + (i === 2 ? 3 : 0)], [x + .5, -40], [x + 1, -31 + i], 3.4, tinta, dorso * k); cv([x, -44], [x + .3, -37], [x + .6, -34 + i], 3, linea, dorso * (1 - k) * .55 * sv(cierra[i] * 4)); });
    // 4. lo que pasa por delante: dedos cerrados sobre la palma y pulgar encima
    partes.filter(p => p.z > 9).sort((a, b) => (a.i === 4) - (b.i === 4) || b.i - a.i).forEach(p => {
      const L = p.P, de = L.findIndex(q => q[2] > 6), i0 = Math.max(0, de - 1), S = L.slice(i0), k = sv((p.z - 9) / 8); if (de > 0) { const u = lim((6 - L[i0][2]) / (L[de][2] - L[i0][2] || 1)); S[0] = [mz(L[i0][0], L[de][0], u), mz(L[i0][1], L[de][1], u), 6]; }
      if (p.i === 4) { S.splice(0, S.length, [mz(L[0][0], L[1][0], .62), mz(L[0][1], L[1][1], .62)], ...L.slice(1)); }
      if (p.i < 4 && k > .05) { c.globalAlpha = k * .75; traz(S.map(q => [q[0] + 2, q[1] + 7]), p.r * 2, "#CD693D"); c.globalAlpha = 1; }
      traz(S, p.r * 2 + mz(0, TINTA_ * (p.i === 4 ? 1.5 : 1.35), k), tinta); traz(p.i === 4 ? L : L, p.r * 2, piel); if (p.i < 4 && k > .3) { const a = L[2], b = L[3]; c.globalAlpha = (k - .3) * .9; traz([[a[0] - 3.4, a[1] + 1], [a[0] + 3.4, a[1] + 1]], 1.8, linea); c.globalAlpha = 1; }
    });
    c.restore();
  }
  window.JDTM = { POSES, mezcla, pinta, huesos };
})();
