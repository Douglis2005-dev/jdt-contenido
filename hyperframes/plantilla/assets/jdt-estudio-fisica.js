/* JDT Estudio · física: pelo, tela y accesorios reaccionan al movimiento, al peso y a los choques del cuerpo.
   Cada pieza es una malla de puntos. Los puntos rígidos (cara, zapatos, tenis) siguen al esqueleto; los blandos van con resortes: se atrasan, rebotan, cuelgan y se empujan entre sí.
   Los cordones, la cadena y el collar son cuerdas sueltas. Se simula a paso fijo desde el inicio de la escena: el mismo segundo da siempre el mismo cuadro. */
(() => {
  const lim = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), sv = k => { k = lim(k); return k * k * (3 - 2 * k); }, mancha = (x, y, a, b, r, s = r) => sv(1.25 - Math.hypot((x - a) / r, (y - b) / s));
  const baja = (y, a, b) => sv((y - a) / (b - a)), max = Math.max;
  /* Qué tan blando es cada punto del dibujo: 0 rígido, 1 suelto del todo. */
  const rizos = (cx, cy, rx, ry, piso) => (x, y) => sv((Math.hypot((x - cx) / rx, (y - cy) / ry) - .82) / .52) * lim((piso - 30 * sv((x - 50) / 18) - y) / 40);
  const BLANDO = {
    leo_cara: (x, y) => .95 * rizos(20, -82, 84, 72, -8)(x, y) * (1 - .9 * mancha(x, y, -45, -50, 24, 34)),
    dani_cara: (x, y) => .95 * rizos(28, -92, 84, 66, -46)(x, y) * (1 - .9 * mancha(x, y, -46, -56, 24, 34)),
    nico_cara: (x, y) => max(.95 * mancha(x, y, 112, -88, 22, 40), .7 * mancha(x, y, 96, -44, 16, 20), .85 * mancha(x, y, -38, 2, 14, 18), .22 * mancha(x, y, -105, -38, 40, 40)),
    vale_cara: (x, y) => max(.5 * mancha(x, y, -88, -172, 52, 34), .8 * mancha(x, y, -134, -128, 24, 44), .95 * sv((-84 - x) / 44) * baja(y, -110, -10), .95 * baja(y, -26, 20) * sv((-34 - x) / 16), 1 * baja(y, -92, 24) * sv((x - 62) / 12), .5 * mancha(x, y, 98, -80, 16, 44), .85 * mancha(x, y, -48, 2, 13, 18)) * (1 - .95 * mancha(x, y, -58, -42, 20, 22)),
    leo_c: (x, y) => max(.8 * baja(y, 170, 350) * (.45 + .55 * sv(Math.abs(x - 20) / 95)), .55 * mancha(x, y, -100, 12, 34, 44)),
    nico_c: (x, y) => max(.85 * baja(y, 170, 350) * (.45 + .55 * sv(Math.abs(x - 25) / 100)), .5 * mancha(x, y, -100, 14, 32, 40), .1 * mancha(x, y, 30, 10, 60, 44)),
    dani_c: (x, y) => max(1 * baja(y, 90, 340) * sv((46 - x) / 46), .95 * baja(y, 90, 320) * sv((x - 74) / 30), .4 * baja(y, 190, 330)),
    vale_c: () => 0, vale_abrigo: (x, y) => .12 + .88 * baja(y, 130, 320), nico_mochila: (x, y) => .16 + .3 * baja(y, 90, 340),
    leo_b: (x, y) => .85 * mancha(x, y, 0, 146, 90, 62) * (.3 + .7 * sv(Math.abs(x) / 50)), nico_b: (x, y) => .9 * mancha(x, y, 0, 146, 90, 64) * (.3 + .7 * sv(Math.abs(x) / 50)),
    dani_b: (x, y) => .95 * baja(y, 10, 104) * sv((132 - y) / 14) * (.35 + .65 * sv(Math.abs(x) / 46)), vale_b: (x, y) => 1 * baja(y, 66, 150) * sv((236 - y) / 14) * (.4 + .6 * sv(Math.abs(x) / 52)),
    leo_p: (x, y) => max(.5 * mancha(x, y, x, 655, 1, 84), .3 * mancha(x, y, x, 480, 1, 110)), nico_p: (x, y) => max(.5 * mancha(x, y, x, 650, 1, 84), .3 * mancha(x, y, x, 480, 1, 110)), dani_p: (x, y) => max(.5 * mancha(x, y, x, 650, 1, 84), .35 * mancha(x, y, x, 470, 1, 100)),
    vale_p: (x, y) => max(.72 * baja(y, 480, 650) * sv((744 - y) / 40), .25 * mancha(x, y, x, 430, 1, 120)),
  };
  const RED = { cara: [14, 13], c: [9, 15], b: [6, 17], p: [6, 38], abrigo: [6, 9], mochila: [4, 8] };
  /* Cuerdas: pieza de la que cuelgan, recorrido en el dibujo, si van sujetas en las dos puntas, y cómo se ven. borra: color con que se tapa la que venía pintada (o de qué lado se toma). */
  const CUERDAS = {
    leo: [{ de: "leo_c", p: [[3, 26], [9, 60], [18, 115]], g: 7, col: "#FBB615", borra: -13 }, { de: "leo_c", p: [[62, 39], [68, 75], [74, 122]], g: 7, col: "#FBB615", borra: 13 }],
    nico: [{ de: "nico_c", p: [[20, 60], [29, 100], [39, 150]], g: 6, col: "#FFD983", borra: -12, tinta: "#8A5200" }, { de: "nico_c", p: [[53, 62], [61, 92], [69, 125]], g: 5.4, col: "#FFD983", borra: 12, tinta: "#8A5200" }, { de: "nico_pI", p: [[60, 341], [60, 380], [60, 428]], g: 6, col: "#F6EADF", borra: -11 }, { de: "nico_pD", p: [[82, 343], [83, 385], [84, 429]], g: 6, col: "#F6EADF", borra: -11 }],
    dani: [{ de: "dani_c", p: [[9, 28], [18, 44], [31, 50], [42, 45], [47, 32]], g: 4.6, col: "#C9C5CB", borra: "#F4E8E2", fija: 1, eslabon: [4, 2.4], ancho: 9 }],
    vale: [{ de: "vale_pI", p: [[25, 218], [20, 262], [2, 303], [-22, 326], [-42, 326], [-56, 308], [-60, 284]], g: 5.6, col: "#D6D2D8", borra: "#262127", fija: 1, eslabon: [6, 3.2], ancho: 13, holgura: 1.03 }],
  };
  const HZ = 60, SUB = 3, G = 3300;

  class Tela {
    constructor(n, z) {                                                     // z: caja de la pieza en el dibujo
      const cl = n.endsWith("_cara") ? "cara" : n.split("_")[1].replace(/[ID]$/, ""), f = BLANDO[n] || BLANDO[n.replace(/[ID]$/, "")] || (() => 0); [this.nx, this.ny] = z.filas ? [z.cols.length, z.filas.length] : RED[cl] || [6, 10]; this.n = n; this.z = z;
      const N = this.nx * this.ny, A = () => new Float64Array(N); this.N = N; this.x = A(); this.y = A(); this.w = A(); this.dx = A(); this.dy = A(); this.vx = A(); this.vy = A(); this.tx = A(); this.ty = A(); this.ux = A(); this.uy = A(); this.r = A();
      for (let j = 0; j < this.ny; j++) for (let i = 0; i < this.nx; i++) { const k = j * this.nx + i, X = z.cols ? z.cols[i] : z.x + z.w * i / (this.nx - 1), Y = z.filas ? z.filas[j] : z.y + z.h * j / (this.ny - 1); this.x[k] = X; this.y[k] = Y; this.w[k] = lim(f(X, Y)) * (cl === "b" ? sv((Math.abs(Y - z.codo) - 12) / 44) : 1); }   // el codo va firme: ahí se une el brazo con el antebrazo
      this.tope = { cara: 34, b: 26, c: 34, abrigo: 44, mochila: 14, p: 30 }[cl]; this.alza = cl === "c" ? 9 : 1e9; this.viva = this.w.some(v => v > .02); this.nuevo = true;
    }
    meta(F) { for (let k = 0; k < this.N; k++) { this.ux[k] = this.tx[k]; this.uy[k] = this.ty[k]; const [X, Y, r] = F(this.x[k], this.y[k]); this.tx[k] = X; this.ty[k] = Y; this.r[k] = r || 0; } if (this.nuevo) { this.ux.set(this.tx); this.uy.set(this.ty); this.pvx = new Float64Array(this.N); this.pvy = new Float64Array(this.N); this.nuevo = false; } }
    /* Se simula lo que el punto se aparta de su lugar: la aceleración del cuerpo lo jala al revés, el resorte lo devuelve. */
    paso(h, H, viento, golpes) {
      if (!this.viva) return; const { nx, ny, w, dx, dy, vx, vy } = this;
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        const k = j * nx + i, b = w[k]; if (b < .02) continue; const om = 31 * Math.pow(1 - b, 1.4) + 8.2, ks = om * om, c = 2 * om * (.17 + .22 * (1 - b)), Vx = (this.tx[k] - this.ux[k]) / H, Vy = (this.ty[k] - this.uy[k]) / H;
        let ax = -ks * dx[k] - c * vx[k] - this.ax[k], ay = -ks * dy[k] - c * vy[k] - this.ay[k], sx = 0, sy = 0, m = 0;
        for (const q of [i ? k - 1 : -1, i < nx - 1 ? k + 1 : -1, j ? k - nx : -1, j < ny - 1 ? k + nx : -1]) if (q >= 0) { sx += dx[q]; sy += dy[q]; m++; }
        ax += 420 * b * (sx / m - dx[k]); ay += 420 * b * (sy / m - dy[k]);
        const r = this.r[k]; ax += 1500 * b * Math.sin(r); ay += 1500 * b * (1 - Math.cos(r)) * .6;                 // si la parte se inclina, lo blando sigue colgando hacia abajo
        ax += 2.6 * b * (viento - Vx - vx[k]); ay += 2.6 * b * (-Vy - vy[k]);                                       // aire
        for (const g of golpes) { const px = this.tx[k] + dx[k] - g.ax, py = this.ty[k] + dy[k] - g.ay, lx = g.bx - g.ax, ly = g.by - g.ay, u = lim((px * lx + py * ly) / (lx * lx + ly * ly + 1e-6)), ex = px - lx * u, ey = py - ly * u, D = Math.hypot(ex, ey); if (D < g.r) { const f = 1 - D / g.r, cvx = g.vax + (g.vbx - g.vax) * u, cvy = g.vay + (g.vby - g.vay) * u; ax += b * f * (30 * (cvx - Vx - vx[k]) + 1500 * ex / (D + 4)); ay += b * f * (30 * (cvy - Vy - vy[k]) + 1500 * ey / (D + 4)); } }   // roce y empuje de brazos y manos
        vx[k] += ax * h; vy[k] += ay * h;
      }
      for (let k = 0; k < this.N; k++) if (w[k] >= .02) { dx[k] += vx[k] * h; dy[k] += vy[k] * h; const D = Math.hypot(dx[k], dy[k]), M = 4 + this.tope * w[k]; if (D > M * .6) { const e = M * (.6 + .4 * Math.tanh((D / M - .6) / .4)) / D; dx[k] *= e; dy[k] *= e; vx[k] *= .97; vy[k] *= .97; } if (dy[k] < -this.alza) { dy[k] = -this.alza; vy[k] *= .5; } }   // el tope frena de a poco; el borde de la camisa casi no sube
    }
    acelera(H) { this.ax ||= new Float64Array(this.N); this.ay ||= new Float64Array(this.N); for (let k = 0; k < this.N; k++) { const X = (this.tx[k] - this.ux[k]) / H, Y = (this.ty[k] - this.uy[k]) / H; this.ax[k] = lim((X - this.pvx[k]) / H, -9000, 9000); this.ay[k] = lim((Y - this.pvy[k]) / H, -9000, 9000); if (this.recien) this.ax[k] = this.ay[k] = 0; this.pvx[k] = X; this.pvy[k] = Y; } this.recien = false; }
    en(x, y) { const { nx, ny, z } = this, u = lim((x - z.x) / z.w) * (nx - 1), v = z.filas ? (() => { let j = 1; while (j < ny - 1 && z.filas[j] < y) j++; return j - 1 + lim((y - z.filas[j - 1]) / (z.filas[j] - z.filas[j - 1])); })() : lim((y - z.y) / z.h) * (ny - 1), i = Math.min(nx - 2, Math.floor(u)), j = Math.min(ny - 2, Math.floor(v)), a = u - i, b = v - j, k = j * nx + i, m = A => (A[k] * (1 - a) + A[k + 1] * a) * (1 - b) + (A[k + nx] * (1 - a) + A[k + nx + 1] * a) * b; return [m(this.dx), m(this.dy)]; }
  }
  class Cuerda {
    constructor(d) {                                                        // reparte el recorrido en tramos iguales
      const P = d.p, L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const T = L[L.length - 1], n = Math.max(6, Math.round(T / 11)); this.d = d; this.l = T / n * (d.holgura || 1);
      this.p0 = Array.from({ length: n + 1 }, (_, i) => { const s = T * i / n; let j = 1; while (j < L.length - 1 && L[j] < s) j++; const k = (s - L[j - 1]) / (L[j] - L[j - 1]); return [P[j - 1][0] + (P[j][0] - P[j - 1][0]) * k, P[j - 1][1] + (P[j][1] - P[j - 1][1]) * k]; }); this.q = null;
    }
    paso(h, F, golpes) {
      const n = this.p0.length; if (!this.q) { this.q = this.p0.map(p => { const v = F(...p); return [v[0], v[1], v[0], v[1]]; }); }
      const M = this.p0.map(p => F(...p)), A = M[0], B = this.d.fija ? M[n - 1] : null, f = Math.exp(-3.4 * h), sig = .66, mx = this.a0 ? (A[0] - this.a0[0]) * sig : 0, my = this.a0 ? (A[1] - this.a0[1]) * sig : 0, re = (this.d.fija ? 150 : 90) * h * h; this.a0 = [A[0], A[1]];
      this.q.forEach((z, i) => { z[0] += mx; z[2] += mx; z[1] += my; z[3] += my; const x = z[0], y = z[1]; z[0] += (x - z[2]) * f + (M[i][0] - x) * re; z[1] += (y - z[3]) * f + G * h * h + (M[i][1] - y) * re; z[2] = x; z[3] = y; { const X = z[0] - x, Y = z[1] - y, D = Math.hypot(X, Y); if (D > 6) { z[0] = x + X * 6 / D; z[1] = y + Y * 6 / D; } } for (const g of golpes) { const px = z[0] - g.ax, py = z[1] - g.ay, lx = g.bx - g.ax, ly = g.by - g.ay, u = lim((px * lx + py * ly) / (lx * lx + ly * ly + 1e-6)), ex = px - lx * u, ey = py - ly * u, D = Math.hypot(ex, ey), r = g.r * .7; if (D < r) { const e = (r - D) / (D + .01) * .05; z[0] += ex * e; z[1] += ey * e; } } });
      for (let i = 1; i < n - 1; i++) { const a = this.q[i - 1], b = this.q[i], c = this.q[i + 1], k = this.d.fija ? .03 : .16; b[0] += ((a[0] + c[0]) / 2 - b[0]) * k; b[1] += ((a[1] + c[1]) / 2 - b[1]) * k; }
      for (let it = 0; it < 14; it++) { const q = this.q; q[0][0] = A[0]; q[0][1] = A[1]; if (B) { q[n - 1][0] = B[0]; q[n - 1][1] = B[1]; } for (let i = 1; i < n; i++) { const a = q[i - 1], b = q[i], x = b[0] - a[0], y = b[1] - a[1], D = Math.hypot(x, y) || 1, e = (D - this.l) / D, fa = i === 1 ? 0 : .5, fb = B && i === n - 1 ? 0 : 1 - fa; a[0] += x * e * fa; a[1] += y * e * fa; b[0] -= x * e * fb; b[1] -= y * e * fb; } }
    }
  }
  /* Manto: la espalda de una chaqueta caída. Es una tela que cuelga de las dos mangas: si suben los brazos, sube con ellos; no se estira, pero sí se arruga. */
  const MANTO = { vale: { nx: 12, ny: 10, ancho: 300, alto: 212, sujeta: [[26, 96], [24, 122], [16, 146]] } };
  class Manto {
    constructor(d) { this.d = d; this.q = null; this.lx = d.ancho / (d.nx - 1); this.ly = d.alto / (d.ny - 1); this.lc = Array.from({ length: d.nx }, (_, i) => this.ly * (.62 + .38 * Math.pow(Math.sin(Math.PI * (i + .35) / (d.nx - .3)), .8))); }   // más corta en los lados: el borde cae en curva
    paso(h, I, D, viento) {
      const { nx, ny, sujeta } = this.d, n = sujeta.length, pI = sujeta.map(([x, y]) => I(x, y)), pD = sujeta.map(([x, y]) => D(-x, y)), cx = (pI[0][0] + pD[0][0]) / 2, cy = (pI[0][1] + pD[0][1]) / 2;
      if (!this.q) this.q = Array.from({ length: nx * ny }, (_, k) => { const i = k % nx, j = (k - i) / nx, u = i / (nx - 1), x = pI[0][0] + (pD[0][0] - pI[0][0]) * u, y = pI[0][1] + (pD[0][1] - pI[0][1]) * u + Math.sin(Math.PI * u) * 50 + j * this.ly; return [x, y, x, y]; });
      const q = this.q, f = Math.exp(-2.6 * h), mx = this.c ? (cx - this.c[0]) * .45 : 0, my = this.c ? (cy - this.c[1]) * .45 : 0; this.c = [cx, cy];
      for (const z of q) { z[0] += mx; z[2] += mx; z[1] += my; z[3] += my; const x = z[0], y = z[1]; let vx = (x - z[2]) * f, vy = (y - z[3]) * f; const v = Math.hypot(vx, vy); if (v > 7) { vx *= 7 / v; vy *= 7 / v; } z[0] = x + vx + (viento * 2.2) * h * h; z[1] = y + vy + 2600 * h * h; z[2] = x; z[3] = y; }
      const fija = () => { for (let j = 0; j < n; j++) { q[j * nx][0] = pI[j][0]; q[j * nx][1] = pI[j][1]; const k = j * nx + nx - 1; q[k][0] = pD[j][0]; q[k][1] = pD[j][1]; } }, lib = k => { const i = k % nx, j = (k - i) / nx; return j < n && (i === 0 || i === nx - 1) ? 0 : 1; };
      const une = (a, b, l, min) => { const A = q[a], B = q[b], x = B[0] - A[0], y = B[1] - A[1], L = Math.hypot(x, y) || 1, e = L > l ? (L - l) / L : L < l * min ? (L - l * min) / L * .35 : 0; if (!e) return; const wa = lib(a), wb = lib(b), w = wa + wb; if (!w) return; A[0] += x * e * wa / w; A[1] += y * e * wa / w; B[0] -= x * e * wb / w; B[1] -= y * e * wb / w; };
      for (let it = 0; it < 16; it++) { fija(); for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i; if (i) une(k - 1, k, this.lx, .5); if (j) une(k - nx, k, this.lc[i], .92); if (j && i) une(k - nx - 1, k, Math.hypot(this.lx, this.ly) * 1.04, .5); if (j && i < nx - 1) une(k - nx + 1, k, Math.hypot(this.lx, this.ly) * 1.04, .5); } } fija();
    }
  }
  /* Un cuerpo en escena. geo(t) entrega, en unidades del personaje: piezas {nombre: F(x,y)->[X,Y,giro]}, caja de cada pieza, brazos (para choques), hombros, viento. */
  class Cuerpo {
    constructor(id, cajas) { this.id = id; this.telas = {}; for (const n in cajas) this.telas[n] = new Tela(n, cajas[n]); this.cuerdas = (CUERDAS[id] || []).map(d => new Cuerda(d)); this.manto = MANTO[id] ? new Manto(MANTO[id]) : null; this.pend = { I: [0, 0, 0, 0], D: [0, 0, 0, 0] }; this.n = -1; }
    avanza(geo) {
      if (this.n < 0 && !this.lista) { this.lista = true; for (let i = 0; i < 45; i++) this.avanza(geo); this.n = -1; for (const n in this.telas) this.telas[n].recien = true; }   // arranca ya colgando, sin caerse en el primer cuadro
      const H = 1 / HZ, h = H / SUB, g0 = geo(this.pend);
      // los brazos que cuelgan se balancean con el cuerpo: hombro y codo son dos péndulos encadenados
      for (const l of ["I", "D"]) { const p = this.pend[l], b = g0.brazos[l], S = [b.S[0] + g0.ox, b.S[1] + g0.oy], a = this["S" + l] || [S, [0, 0]], V = [(S[0] - a[0][0]) * HZ, (S[1] - a[0][1]) * HZ], ac = lim((V[0] - a[1][0]) * HZ, -6000, 6000), k = b.suelto, s = b.l; this["S" + l] = [S, this["S" + l] ? V : [0, 0]]; if (this.n < 1) continue; const f = s * ac / 260 * k * 57 / 14; for (let i = 0; i < SUB; i++) { p[2] += (-62 * p[0] - 4.2 * p[2] + f * 9) * h; p[0] = lim(p[0] + p[2] * h, -16, 16); p[3] += (-88 * p[1] - 4.6 * p[3] + f * 6 - p[2] * 1.6) * h; p[1] = lim(p[1] + p[3] * h, -14, 14); } }
      const g = geo(this.pend), at = F => (x, y) => { const v = F(x, y); return [v[0] + g.ox, v[1] + g.oy, v[2]]; }, golpes = this.golpes(g, HZ);
      for (const n in this.telas) { const T = this.telas[n]; if (g.piezas[n]) { T.meta(at(g.piezas[n])); T.acelera(H); } }
      for (let i = 0; i < SUB; i++) { for (const n in this.telas) { const T = this.telas[n]; if (g.piezas[n]) T.paso(h, H, g.viento || 0, /_b[ID]$|_cara$/.test(n) ? [] : golpes); } }
      this.cuerdas.forEach(k => { const T = this.telas[k.d.de], F = at(g.piezas[k.d.de]), D = (x, y) => { const v = F(x, y), d = T.en(x, y); return [v[0] + d[0], v[1] + d[1]]; }; for (let i = 0; i < SUB; i++) k.paso(h, D, golpes); k.base = [g.ox, g.oy]; });
      if (this.manto) { const de = n => { const T = this.telas[this.id + n], F = at(g.piezas[this.id + n]); return (x, y) => { const v = F(x, y), d = T.en(x, y); return [v[0] + d[0], v[1] + d[1]]; }; }, I = de("_bI"), D = de("_bD"); for (let i = 0; i < SUB; i++) this.manto.paso(h, I, D, (g.viento || 0)); this.manto.base = [g.ox, g.oy]; }
      this.n++;
    }
    golpes(g, HZ) { const O = [], ant = this.ant || {}, nue = {}; for (const l of ["I", "D"]) { const b = g.brazos[l], A = [b.E[0] + g.ox, b.E[1] + g.oy], B = [b.P[0] + g.ox, b.P[1] + g.oy], a = ant[l] || [A, B]; nue[l] = [A, B]; O.push({ ax: A[0], ay: A[1], bx: B[0], by: B[1], r: 44, vax: (A[0] - a[0][0]) * HZ, vay: (A[1] - a[0][1]) * HZ, vbx: (B[0] - a[1][0]) * HZ, vby: (B[1] - a[1][1]) * HZ }); } this.ant = nue; return O; }
    foto() { return JSON.stringify([this.n, this.pend, this.SI, this.SD, this.ant, Object.values(this.telas).map(T => ["dx", "dy", "vx", "vy", "tx", "ty", "ux", "uy", "pvx", "pvy"].map(q => T[q] ? Array.from(T[q]) : null)), this.cuerdas.map(k => k.q)]); }
  }
  const vivos = new Map();
  /* Devuelve el cuerpo simulado hasta el segundo t. Si piden un momento anterior, vuelve a empezar: siempre sale igual. */
  function hasta(clave, id, cajas, t, geoEn) { const n = Math.round(t * HZ); let v = vivos.get(clave); if (!v || v.n > n) vivos.set(clave, v = new Cuerpo(id, cajas)); while (v.n < n) { const T = (v.n + 1) / HZ; v.avanza(p => geoEn(T, p)); } if (vivos.size > 12) vivos.delete(vivos.keys().next().value); return v; }
  window.JDTF = { hasta, CUERDAS, Tela, HZ };
})();
