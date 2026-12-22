/* KIT de JDT, tanda 1 (Neuralink + Google Maps). Se carga después de jdt-kit.js y se suma a window.KIT.
   Todo determinista y en la línea de tiempo `tl`. Variantes comunes en las opciones:
     entrada: "sube" | "zoom" | "mascara" | "glitch" | "giro" | "cae" | "desenfoque"   (si no la das, rota sola)
     estilo:  "vidrio" | "solido" | "contorno" | "oro"
     top / x: posición en el lienzo de 1080x1920. */
(() => {
  const K = window.KIT, C = K.C, rnd = K.rnd, nuevo = (p, h, c) => { const e = K.nuevo(p, h, c); if (e.style) e.style.boxSizing = "border-box"; return e; }, escena = K.escena, icono = K.icono, posicion = K.posicion;
  const raiz = () => document.querySelector('[data-composition-id="main"]');
  const elDe = x => (typeof x === "string" ? document.querySelector(x) : x);
  const aTexto = s => s == null ? "" : typeof s === "object" ? String(s.texto ?? s.text ?? s.titulo ?? s.label ?? s.nombre ?? Object.values(s).find(v => typeof v === "string") ?? "") : String(s);   // un objeto ya no sale como «[object Object]»
  const claves = s => aTexto(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])).replace(/\*([^*]+)\*/g, '<span style="color:' + C.amarillo + '">$1</span>');
  let n = 0; const uid = p => p + "-k2-" + (++n);
  const NS = "http://www.w3.org/2000/svg";
  const svgEl = (padre, tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); padre.appendChild(e); return e; };

  const css = document.createElement("style");
  css.textContent = `
  .k2-solido{background:linear-gradient(160deg,#131A3A,#0D1230);border:2px solid #2A3460;box-shadow:0 40px 110px rgba(0,0,0,.55)}
  .k2-contorno{background:rgba(10,14,39,.55);border:3px solid #FACC15;box-shadow:0 0 60px rgba(250,204,21,.25)}
  .k2-mono{font-family:monospace;letter-spacing:.14em;text-transform:uppercase}
  .k2-tecla{position:absolute;width:80px;height:92px;border-radius:18px;background:#131A3A;border:2px solid #2A3460;box-shadow:0 8px 0 #0A0E27;color:#fff;font-size:34px;font-weight:800;display:flex;align-items:center;justify-content:center}
  .k2-celda{position:absolute;width:110px;height:110px;border-radius:26px;background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.08)}`;
  document.head.appendChild(css);

  /* ---------- variantes ---------- */
  const ENTRADAS = ["sube", "zoom", "mascara", "glitch", "giro", "cae", "desenfoque"];
  let turno = 0;
  /* Hace entrar `el` en el segundo t con la variante `tipo`. */
  function entrada(tl, el, t, tipo, dur = .6) {
    el = elDe(el); tipo = tipo || ENTRADAS[(turno++) % ENTRADAS.length];
    const fin = { autoAlpha: 1, duration: dur };
    if (tipo === "zoom") tl.fromTo(el, { scale: .35, autoAlpha: 0, filter: "blur(18px)" }, { ...fin, scale: 1, filter: "blur(0px)", ease: "expo.out" }, t);
    else if (tipo === "mascara") tl.fromTo(el, { clipPath: "inset(0% 0% 100% 0% round 40px)", autoAlpha: 1 }, { clipPath: "inset(0% 0% 0% 0% round 40px)", duration: dur, ease: "expo.inOut" }, t);
    else if (tipo === "glitch") {
      tl.set(el, { autoAlpha: 1 }, t);
      [[-40, 8, .2], [30, -6, .7], [-14, 3, .3], [8, 0, 1], [0, 0, 1]].forEach(([x, sk, o], i) => tl.set(el, { x, skewX: sk, opacity: o }, t + i * .05));
    }
    else if (tipo === "giro") tl.fromTo(el, { rotationY: 95, autoAlpha: 0, transformPerspective: 1600 }, { ...fin, rotationY: 0, ease: "back.out(1.4)" }, t);
    else if (tipo === "cae") tl.fromTo(el, { y: -420, autoAlpha: 0 }, { ...fin, y: 0, ease: "bounce.out", duration: dur + .3 }, t);
    else if (tipo === "desenfoque") tl.fromTo(el, { scale: 1.25, autoAlpha: 0, filter: "blur(30px)" }, { ...fin, scale: 1, filter: "blur(0px)", ease: "power3.out" }, t);
    else tl.fromTo(el, { y: 180, autoAlpha: 0 }, { ...fin, y: 0, ease: "back.out(1.5)" }, t);
    return el;
  }
  const clase = estilo => ({ solido: "k2-solido", contorno: "k2-contorno", oro: "k-vidrio k-oro" }[estilo] || "k-vidrio");

  /* ---------- Neuralink ---------- */

  /* Líneas de construcción con medidas (plano técnico) alrededor de `objetivo` o de una tarjeta propia. */
  function planos(tl, donde, t, { objetivo = null, texto = "Tu *app*", ic = "telefono", medidas = null, top = 760, estilo, entrada: ent } = {}) {
    const caja = escena(donde);
    let obj = elDe(objetivo);
    if (!obj) {
      obj = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;left:290px;top:${top}px;width:500px;height:500px;border-radius:70px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;color:#fff;font-size:58px;font-weight:900;z-index:3">${icono(ic, 150, C.amarillo, 2)}<span>${claves(texto)}</span></div>`);
      entrada(tl, obj, t + .6, ent || "zoom");
    }
    const r = posicion(obj), x0 = r.x, y0 = r.y, x1 = r.x + r.w, y1 = r.y + r.h;
    const svg = nuevo(caja, `<svg width="1080" height="1920" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;z-index:2;overflow:visible"></svg>`);
    const lin = (a, b, c, d, o = .35, w = 2) => svgEl(svg, "line", { x1: a, y1: b, x2: c, y2: d, stroke: "#FFFFFF", "stroke-opacity": o, "stroke-width": w });
    const guias = [lin(0, y0, 1080, y0), lin(1080, y1, 0, y1), lin(x0, 0, x0, 1920), lin(x1, 1920, x1, 0)];
    tl.fromTo(guias, { drawSVG: "0%" }, { drawSVG: "100%", duration: .7, stagger: .1, ease: "power2.inOut" }, t);
    const dy = y0 - 60, dx = x1 + 60;
    const cotas = [lin(x0, dy, x1, dy, 1, 3), lin(x0, dy - 16, x0, dy + 16, 1, 3), lin(x1, dy - 16, x1, dy + 16, 1, 3),
      lin(dx, y0, dx, y1, 1, 3), lin(dx - 16, y0, dx + 16, y0, 1, 3), lin(dx - 16, y1, dx + 16, y1, 1, 3)];
    cotas.forEach(c => c.setAttribute("stroke", C.amarillo));
    tl.fromTo(cotas, { drawSVG: "50% 50%" }, { drawSVG: "0% 100%", duration: .5, stagger: .04, ease: "expo.out" }, t + .5);
    const [mw, mh] = medidas || [Math.round(r.w) + " px", Math.round(r.h) + " px"];
    const eti = (txt, x, y, rot) => nuevo(caja, `<div class="k2-mono" style="position:absolute;left:${x}px;top:${y}px;transform:translate(-50%,-50%) rotate(${rot}deg);padding:8px 18px;border-radius:12px;background:#0A0E27;color:#FACC15;font-size:26px;font-weight:700;white-space:nowrap;z-index:4"><span>${txt}</span></div>`);
    const e1 = eti(mw, (x0 + x1) / 2, dy, 0), e2 = eti(mh, dx, (y0 + y1) / 2, 90);
    [e1, e2].forEach((e, i) => {
      const s = e.firstElementChild, final = s.textContent;
      tl.fromTo(e, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, t + .8 + i * .12);
      tl.fromTo(s, { text: "" }, { scrambleText: { text: final, chars: "0123456789" }, duration: .6 }, t + .8 + i * .12);
    });
    const marcas = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => nuevo(caja, `<div style="position:absolute;left:${x - 11}px;top:${y - 11}px;width:22px;height:22px;background:#FACC15;border:3px solid #0A0E27;z-index:5"></div>`));
    tl.fromTo(marcas, { scale: 0, rotation: 45 }, { scale: 1, rotation: 0, duration: .35, stagger: .06, ease: "back.out(3)" }, t + .45);
    return { el: obj, svg };
  }

  /* Vista explotada: capas isométricas que se separan con etiquetas. capas = [["Interfaz","telefono"], ...] (2 a 4). */
  function despiece(tl, donde, t, capas, { top = 1180, estilo, entrada: ent, separa = .9 } = {}) {
    const caja = escena(donde), cx = 430, k = capas.length, paso = 250;
    const envs = capas.slice(0, 4).map(([nom, ic], i) => {
      const env = nuevo(caja, `<div style="position:absolute;left:${cx - 220}px;top:${top - 220}px;width:440px;height:440px;z-index:${3 + i}">
        <div class="${i === k - 1 ? "k-vidrio k-oro" : clase(estilo)}" style="position:absolute;inset:0;border-radius:60px;border:3px solid ${i === k - 1 ? "#FACC15" : "rgba(255,255,255,.35)"};background-color:rgba(42,52,96,.55);transform:rotateX(60deg) rotateZ(-45deg);display:flex;align-items:center;justify-content:center">${icono(ic || "datos", 170, i === k - 1 ? C.amarillo : "#FFFFFF", 1.8)}</div></div>`);
      const yFin = -(i - (k - 1) / 2) * paso - ((k - 1) / 2) * paso * .3;
      const lab = nuevo(caja, `<div style="position:absolute;left:770px;top:${top - 34 + yFin}px;width:290px;font-size:40px;font-weight:900;color:#fff;z-index:9;line-height:1.1"><div class="k2-mono" style="font-size:22px;color:#94A3B8;margin-bottom:6px">0${i + 1}</div>${claves(nom)}</div>`);
      K.ajustar(lab, 280);
      const guia = nuevo(caja, `<div style="position:absolute;left:${cx + 150}px;top:${top + yFin}px;width:${770 - cx - 170}px;height:3px;background:#FACC15;transform-origin:0 50%;z-index:9"></div>`);
      return { env, lab, guia, yFin, y0: -i * 22 };
    });
    envs.forEach(({ env, y0 }, i) => { tl.set(env, { y: y0 }, 0); entrada(tl, env, t + i * .08, ent || "sube"); });
    const ts = t + separa;
    envs.forEach(({ env, lab, guia, yFin }, i) => {
      tl.to(env, { y: yFin, duration: 1, ease: "expo.inOut" }, ts);
      tl.fromTo(guia, { scaleX: 0 }, { scaleX: 1, duration: .4, ease: "expo.out" }, ts + .8 + i * .1);
      tl.fromTo(lab, { autoAlpha: 0, x: -30 }, { autoAlpha: 1, x: 0, duration: .4, ease: "expo.out" }, ts + .9 + i * .1);
    });
    return envs.map(e => e.env);
  }

  /* Rejilla de celdas que se encienden al paso de un cursor luminoso (precisión, control). */
  const FIGURAS = { check: [[0, 4], [1, 5], [2, 6], [3, 5], [4, 4], [5, 3], [6, 2]],
    corazon: [[1, 2], [2, 1], [3, 2], [4, 1], [5, 2], [5, 3], [4, 4], [3, 5], [2, 4], [1, 3]], flecha: [[1, 4], [2, 4], [3, 4], [4, 4], [5, 4], [4, 3], [3, 2], [4, 5], [3, 6]] };
  function rejilla(tl, donde, t, { top = 640, cols = 7, filas = 8, dur = 2.6, quedan = 5, estilo, figura = "check" } = {}) {
    const caja = escena(donde), gx = 92, gy = top, paso = 128, gw = cols * paso, gh = filas * paso;
    const base = nuevo(caja, `<div class="${clase(estilo || "solido")}" style="position:absolute;left:${gx - 30}px;top:${gy - 30}px;width:${gw + 42}px;height:${gh + 42}px;border-radius:50px;z-index:1"></div>`);
    tl.fromTo(base, { autoAlpha: 0, scale: .92 }, { autoAlpha: 1, scale: 1, duration: .5, ease: "expo.out" }, t);
    const pos = u => [gx + gw * (.5 + .42 * Math.sin(Math.PI * 2 * u + .3)) - 10, gy + gh * (.5 + .42 * Math.sin(Math.PI * 3 * u))];
    const celdas = [], fig = FIGURAS[figura] || [], enFig = new Set(fig.map(([i, j]) => j * cols + i));
    for (let j = 0; j < filas; j++) for (let i = 0; i < cols; i++) {
      const c = nuevo(caja, `<div class="k2-celda" style="left:${gx + i * paso}px;top:${gy + j * paso}px;z-index:2"></div>`);
      celdas.push(c);
      const cx = gx + i * paso + 55, cy = gy + j * paso + 55;
      let mejor = 1e9, uMejor = 0;
      for (let u = 0; u <= 1; u += .004) { const [px, py] = pos(u), d = Math.hypot(px - cx, py - cy); if (d < mejor) { mejor = d; uMejor = u; } }
      if (mejor < 90) {
        const at = t + .5 + uMejor * dur, fija = rnd(i * 31 + j * 7) < quedan / (cols * filas) * 4;
        tl.to(c, { backgroundColor: C.amarillo, borderColor: C.amarillo, scale: 1.08, duration: .12 }, at);
        if (!fija && !enFig.has(j * cols + i)) tl.to(c, { backgroundColor: "rgba(255,255,255,.06)", borderColor: "rgba(255,255,255,.08)", scale: 1, duration: .7, ease: "power2.out" }, at + .25);
        else tl.to(c, { scale: 1, duration: .3 }, at + .25);
      }
    }
    tl.fromTo(celdas, { autoAlpha: 0, scale: .5 }, { autoAlpha: 1, scale: 1, duration: .4, ease: "back.out(2)", stagger: { each: .008, from: "center", grid: [filas, cols] } }, t + .1);
    const cur = nuevo(caja, `<div style="position:absolute;left:0;top:0;width:70px;height:70px;margin:-35px 0 0 -35px;border-radius:50%;background:#FFFFFF;box-shadow:0 0 50px 18px rgba(250,204,21,.75);z-index:6"></div>`);
    const p = { u: 0 }, mover = () => { const [x, y] = pos(p.u); gsap.set(cur, { x, y }); };
    mover(); tl.fromTo(cur, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, t + .4);
    tl.to(p, { u: 1, duration: dur, ease: "none", onUpdate: mover }, t + .5);
    tl.to(cur, { autoAlpha: 0, scale: 2, duration: .4 }, t + .5 + dur);
    if (fig.length) tl.to(celdas.filter((_, k) => !enFig.has(k)), { backgroundColor: "rgba(255,255,255,.06)", borderColor: "rgba(255,255,255,.08)", boxShadow: "none", scale: 1, duration: .25 }, t + .5 + dur);
    (FIGURAS[figura] || []).forEach(([i, j], k) => {                          // al final las celdas forman una figura
      const c = celdas[j * cols + i]; if (!c) return;
      tl.to(c, { backgroundColor: C.amarillo, borderColor: C.amarillo, boxShadow: "0 0 30px rgba(250,204,21,.8)", scale: 1.06, duration: .18, ease: "back.out(3)" }, t + .6 + dur + k * .06);
    });
    return { el: base, celdas, cursor: cur };
  }

  /* Teclado que escribe `texto` en un campo (cada tecla se hunde a su tiempo). Devuelve el segundo en que termina. */
  function teclado(tl, donde, t, texto, { top = 980, campo = 640, estilo, entrada: ent } = {}) {
    const caja = escena(donde);
    const fld = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;left:90px;top:${campo}px;box-sizing:border-box;width:900px;min-height:150px;border-radius:40px;padding:34px 44px;font-size:52px;font-weight:800;color:#fff;z-index:4;line-height:1.2"><span></span><span style="display:inline-block;width:5px;height:56px;margin-left:6px;vertical-align:-8px;background:#FACC15"></span></div>`);
    const tablero = nuevo(caja, `<div class="k2-solido" style="position:absolute;left:60px;top:${top}px;width:960px;height:470px;border-radius:50px;z-index:3"></div>`);
    const filas = ["QWERTYUIOP", "ASDFGHJKLÑ", "ZXCVBNM"], teclas = {};
    filas.forEach((f, j) => [...f].forEach((l, i) => {
      teclas[l] = nuevo(tablero, `<div class="k2-tecla" style="left:${30 + (900 - f.length * 90) / 2 + i * 90}px;top:${34 + j * 104}px">${l}</div>`);
    }));
    teclas[" "] = nuevo(tablero, `<div class="k2-tecla" style="left:230px;top:346px;width:500px;font-size:24px;color:#94A3B8">espacio</div>`);
    entrada(tl, fld, t, ent || "sube"); entrada(tl, tablero, t + .1, "sube");
    tl.fromTo(tablero, { rotationX: 28, transformPerspective: 1400, transformOrigin: "50% 100%" }, { rotationX: 12, duration: 1.2, ease: "expo.out" }, t + .1);
    const s = fld.firstElementChild, paso = Math.min(.09, 2.2 / Math.max(1, texto.length)), t0 = t + .6;
    const plano = texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
    [...texto].forEach((ch, i) => {
      const at = t0 + i * paso;
      tl.set(s, { text: texto.slice(0, i + 1) }, at);
      const tec = teclas[plano[i] === "N" && /ñ/i.test(ch) ? "Ñ" : plano[i]];
      if (tec) { tl.to(tec, { y: 8, backgroundColor: C.amarillo, color: C.fondo, boxShadow: "0 0 34px rgba(250,204,21,.9)", duration: .04 }, at); tl.to(tec, { y: 0, backgroundColor: "#131A3A", color: "#FFFFFF", boxShadow: "0 8px 0 #0A0E27", duration: .18 }, at + .06); }
    });
    return { campo: fld, teclado: tablero, fin: t0 + texto.length * paso };
  }

  /* Curva Bézier que se dibuja con sus nodos y manijas; un punto la recorre (fluidez, diseño). */
  function bezier(tl, donde, t, { top = 700, etiqueta = "ease-out", dur = 1.4 } = {}) {
    const caja = escena(donde), id = uid("bz");
    const svg = nuevo(caja, `<svg width="900" height="760" viewBox="0 0 900 760" style="position:absolute;left:90px;top:${top}px;overflow:visible;z-index:3">
      <rect x="0" y="0" width="900" height="760" rx="50" fill="rgba(255,255,255,.05)" stroke="rgba(255,255,255,.15)" stroke-width="2"/>
      <path d="M80 660 L820 660 M80 660 L80 100" stroke="rgba(255,255,255,.25)" stroke-width="3" fill="none" class="k2-ej"/>
      <line class="k2-man" x1="80" y1="660" x2="380" y2="120" stroke="#94A3B8" stroke-width="3"/>
      <line class="k2-man" x1="820" y1="100" x2="560" y2="100" stroke="#94A3B8" stroke-width="3"/>
      <path id="${id}" d="M80 660 C380 120 560 100 820 100" stroke="#FACC15" stroke-width="12" stroke-linecap="round" fill="none" style="filter:drop-shadow(0 0 16px rgba(250,204,21,.7))"/>
      <circle class="k2-tir" cx="380" cy="120" r="16" fill="#FFFFFF"/><circle class="k2-tir" cx="560" cy="100" r="16" fill="#FFFFFF"/>
      <rect class="k2-nod" x="62" y="642" width="36" height="36" fill="#0A0E27" stroke="#FACC15" stroke-width="5"/>
      <rect class="k2-nod" x="802" y="82" width="36" height="36" fill="#0A0E27" stroke="#FACC15" stroke-width="5"/>
      <circle class="k2-bola" cx="0" cy="0" r="26" fill="#FFFFFF" style="filter:drop-shadow(0 0 20px rgba(255,255,255,.9))"/></svg>`);
    const eti = nuevo(caja, `<div class="k2-mono" style="position:absolute;left:150px;top:${top + 40}px;font-size:30px;color:#FACC15;font-weight:700;z-index:4">${claves(etiqueta)}</div>`);
    const q = s => svg.querySelectorAll(s);
    tl.fromTo(svg, { autoAlpha: 0, y: 80 }, { autoAlpha: 1, y: 0, duration: .5, ease: "expo.out" }, t);
    tl.fromTo(q(".k2-ej"), { drawSVG: "0%" }, { drawSVG: "100%", duration: .5 }, t + .2);
    tl.fromTo(q(".k2-nod"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .35, stagger: .1, ease: "back.out(3)" }, t + .35);
    tl.fromTo(q(".k2-man"), { drawSVG: "0%" }, { drawSVG: "100%", duration: .4, stagger: .1, ease: "expo.out" }, t + .55);
    tl.fromTo(q(".k2-tir"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .3, stagger: .1, ease: "back.out(3)" }, t + .75);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: .8, ease: "power2.inOut" }, t + .8);
    tl.fromTo(eti, { autoAlpha: 0 }, { autoAlpha: 1, duration: .3 }, t + .9);
    const bola = q(".k2-bola")[0];
    tl.fromTo(bola, { autoAlpha: 0 }, { autoAlpha: 1, duration: .1 }, t + 1.6);
    tl.fromTo(bola, { motionPath: { path: "#" + id, align: "#" + id, alignOrigin: [.5, .5], start: 0, end: 0 } },
      { motionPath: { path: "#" + id, align: "#" + id, alignOrigin: [.5, .5], start: 0, end: 1 }, duration: dur, ease: "power3.out", immediateRender: true }, t + 1.6);
    return { el: svg, fin: t + 1.6 + dur };
  }

  /* Caja de selección (como en un editor) que abarca un texto, con medidas; al soltar, el texto se pinta. */
  function seleccion(tl, donde, t, texto, { top = 820, tam = 120 } = {}) {
    const caja = escena(donde);
    const tx = nuevo(caja, `<div class="k-t" style="top:${top}px;font-size:${tam}px;z-index:4"><span style="display:inline-block">${claves(texto)}</span></div>`);
    K.ajustar(tx, 920);
    tl.fromTo(tx, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .4, ease: "expo.out" }, t);
    const r = posicion(tx.firstElementChild), pad = 24;
    const sel = nuevo(caja, `<div style="position:absolute;left:${r.x - pad}px;top:${r.y - pad}px;width:0;height:0;border:4px solid #FACC15;background:rgba(250,204,21,.08);z-index:5"></div>`);
    const W2 = r.w + pad * 2, H2 = r.h + pad * 2;
    const asas = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([a, b]) => nuevo(caja, `<div style="position:absolute;left:${r.x - pad + a * W2 - 12}px;top:${r.y - pad + b * H2 - 12}px;width:24px;height:24px;background:#FFFFFF;border:4px solid #FACC15;z-index:6"></div>`));
    const tag = nuevo(caja, `<div class="k2-mono" style="position:absolute;left:${r.x - pad + W2 / 2}px;top:${r.y - pad + H2 + 26}px;transform:translateX(-50%);padding:8px 18px;border-radius:10px;background:#FACC15;color:#0A0E27;font-size:26px;font-weight:800;white-space:nowrap;z-index:6">${Math.round(W2)} × ${Math.round(H2)}</div>`);
    tl.fromTo(sel, { width: 0, height: 0, autoAlpha: 1 }, { width: W2, height: H2, duration: .7, ease: "power3.inOut" }, t + .5);
    tl.fromTo(asas, { scale: 0 }, { scale: 1, duration: .25, stagger: .05, ease: "back.out(3)" }, t + 1.1);
    tl.fromTo(tag, { autoAlpha: 0, y: -10 }, { autoAlpha: 1, y: 0, duration: .3, ease: "back.out(2)" }, t + 1.2);
    tl.to(tx, { color: C.amarillo, duration: .3 }, t + 1.4);
    return { el: tx, seleccion: sel };
  }

  const estrella = (cx, cy, r) => Array.from({ length: 10 }, (_, i) => { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * .45 : r; return (cx + Math.cos(a) * rr).toFixed(1) + "," + (cy + Math.sin(a) * rr).toFixed(1); }).join(" ");

  /* ---------- Google Maps ---------- */

  /* Globo de puntos que gira con pines que aparecen y arcos que los unen (alcance, clientes en todas partes). */
  function globo(tl, donde, t, { top = 600, pines = 5, dur = 4, tam = 900 } = {}) {
    const caja = escena(donde), cv = nuevo(caja, `<canvas width="${tam}" height="${tam}" style="position:absolute;left:${(1080 - tam) / 2}px;top:${top}px;z-index:3"></canvas>`);
    const g = cv.getContext("2d"), R = tam * .42, cx = tam / 2, cy = tam / 2, N = 1500, pts = [];
    for (let i = 0; i < N; i++) { const y = 1 - (i + .5) / N * 2, r = Math.sqrt(1 - y * y), a = i * 2.39996; pts.push([Math.cos(a) * r, y, Math.sin(a) * r]); }
    const pp = []; for (let i = 0; i < pines; i++) { const la = (rnd(i + 5) - .5) * 1.6, lo = rnd(i + 17) * 2.2 - 1.1; pp.push([Math.cos(la) * Math.sin(lo), Math.sin(la) * -1, Math.cos(la) * Math.cos(lo) * -1]); }
    const reloj = { s: 0 };
    const proy = ([x, y, z], a) => { const xr = x * Math.cos(a) + z * Math.sin(a), zr = -x * Math.sin(a) + z * Math.cos(a); return [cx + xr * R, cy + y * R, zr]; };
    const dibujar = () => {
      const s = reloj.s, a = -.5 + s * .18; g.clearRect(0, 0, tam, tam);
      const gr = g.createRadialGradient(cx, cy, R * .2, cx, cy, R * 1.15); gr.addColorStop(0, "rgba(42,52,96,.55)"); gr.addColorStop(1, "rgba(10,14,39,0)"); g.fillStyle = gr; g.fillRect(0, 0, tam, tam);
      const at = g.createRadialGradient(cx, cy, R * .92, cx, cy, R * 1.12); at.addColorStop(0, "rgba(250,204,21,0)"); at.addColorStop(.35, "rgba(250,204,21," + (.32 + .08 * Math.sin(s * 2)).toFixed(2) + ")"); at.addColorStop(1, "rgba(250,204,21,0)");
      g.fillStyle = at; g.beginPath(); g.arc(cx, cy, R * 1.12, 0, 7); g.fill();
      g.fillStyle = "#0D1230"; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
      pts.forEach(p => { const [x, y, z] = proy(p, a); if (z < 0) return; const k = 2 + z * 2.2; g.fillStyle = "rgba(148,163,184," + (.3 + z * .7).toFixed(2) + ")"; g.beginPath(); g.arc(x, y, k, 0, 7); g.fill(); });
      const br = g.createLinearGradient(cx - R, cy - R, cx + R, cy + R); br.addColorStop(0, "rgba(255,255,255,.18)"); br.addColorStop(.5, "rgba(255,255,255,0)");
      g.fillStyle = br; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
      g.strokeStyle = "rgba(250,204,21,.75)"; g.lineWidth = 4; g.beginPath(); g.arc(cx, cy, R + 2, 0, 7); g.stroke();
      const vis = pp.map((p, i) => ({ q: proy(p, a), on: s - (.4 + i * .45) }));
      vis.forEach((v, i) => {
        if (i && v.on > 0 && vis[i - 1].on > 0) {
          const [x0, y0] = vis[i - 1].q, [x1, y1] = v.q, mx = (x0 + x1) / 2, my = (y0 + y1) / 2, kx = cx + (mx - cx) * 1.5, ky = cy + (my - cy) * 1.5 - 60, f = Math.min(1, v.on / .5);
          g.strokeStyle = "rgba(250,204,21,.9)"; g.lineWidth = 5; g.beginPath(); g.moveTo(x0, y0);
          for (let k = 1; k <= 30 * f; k++) { const u = k / 30, w = 1 - u; g.lineTo(w * w * x0 + 2 * w * u * kx + u * u * x1, w * w * y0 + 2 * w * u * ky + u * u * y1); }
          g.stroke();
        }
      });
      vis.forEach(v => {
        if (v.on <= 0) return; const [x, yq, z] = v.q, al = z > -.1 ? 1 : .25, u = Math.min(1, v.on / .45), e = Math.min(1, v.on / .25), pul = (v.on % 1.2) / 1.2;
        const y = yq - (1 - u) * (1 - u) * 160 + Math.sin(u * Math.PI) * (u > .7 ? 10 : 0);                 // cae y rebota
        g.globalAlpha = al * (1 - pul); g.strokeStyle = "#FACC15"; g.lineWidth = 4; g.beginPath(); g.arc(x, y, 22 + pul * 70, 0, 7); g.stroke();
        g.globalAlpha = al; g.fillStyle = "#FACC15"; g.beginPath(); g.arc(x, y, 22 * e, 0, 7); g.fill(); g.fillStyle = "#FFFFFF"; g.beginPath(); g.arc(x, y, 9 * e, 0, 7); g.fill(); g.globalAlpha = 1;
      });
    };
    dibujar();
    tl.fromTo(cv, { autoAlpha: 0, scale: .6, rotation: -20 }, { autoAlpha: 1, scale: 1, rotation: 0, duration: .9, ease: "expo.out" }, t);
    tl.to(reloj, { s: dur, duration: dur, ease: "none", onUpdate: dibujar }, t);
    return { el: cv, fin: t + .4 + pines * .45 };
  }

  /* Proyección isométrica y prismas (edificios). */
  const isoDe = (cx, cy, s) => (x, y, z = 0) => [cx + (x - y) * .866 * s, cy + (x + y) * .5 * s - z * s];
  function prisma(svg, iso, x, y, w, d, colores) {
    const caras = ["top", "izq", "der"].map((k, i) => svgEl(svg, "polygon", { fill: colores[i], stroke: "rgba(10,14,39,.6)", "stroke-width": 1.5 }));
    const poner = h => {
      const P = a => a.map(p => iso(...p).map(v => v.toFixed(1)).join(",")).join(" ");
      caras[0].setAttribute("points", P([[x, y, h], [x + w, y, h], [x + w, y + d, h], [x, y + d, h]]));
      caras[1].setAttribute("points", P([[x, y + d, 0], [x + w, y + d, 0], [x + w, y + d, h], [x, y + d, h]]));
      caras[2].setAttribute("points", P([[x + w, y, 0], [x + w, y + d, 0], [x + w, y + d, h], [x + w, y, h]]));
    };
    poner(0); return poner;
  }

  /* Mapa isométrico: la ciudad se levanta, se dibuja la ruta, un punto la recorre y cae el pin del destino. */
  function mapa(tl, donde, t, { top = 600, destino = "Tu *cliente*", detalle = "Llega en 8 min", dur = 2, estilo } = {}) {
    const caja = escena(donde), s = .55, iso = isoDe(540, 140, s);
    const cam = nuevo(caja, `<div style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:3"></div>`);
    const svg = nuevo(cam, `<svg width="1080" height="1000" viewBox="0 0 1080 1000" style="position:absolute;left:0;top:${top}px;overflow:visible;z-index:3"></svg>`);
    const suelo = svgEl(svg, "polygon", { points: [[-60, -60], [1000, -60], [1000, 1000], [-60, 1000]].map(p => iso(...p).join(",")).join(" "), fill: "#0D1230", stroke: "#2A3460", "stroke-width": 3 });
    const calles = []; for (let i = 0; i <= 6; i++) { const a = i * 160 - 20; calles.push(svgEl(svg, "line", { x1: iso(a, -60)[0], y1: iso(a, -60)[1], x2: iso(a, 1000)[0], y2: iso(a, 1000)[1], stroke: "#2A3460", "stroke-width": 6 }), svgEl(svg, "line", { x1: iso(-60, a)[0], y1: iso(-60, a)[1], x2: iso(1000, a)[0], y2: iso(1000, a)[1], stroke: "#2A3460", "stroke-width": 6 })); }
    tl.fromTo(svg, { autoAlpha: 0, y: 120 }, { autoAlpha: 1, y: 0, duration: .6, ease: "expo.out" }, t);
    tl.fromTo(calles, { drawSVG: "0%" }, { drawSVG: "100%", duration: .5, stagger: .02 }, t + .1);
    const ruta = [[-20, 920], [300, 920], [300, 460], [620, 460], [620, 140], [940, 140]];
    const bloques = [];
    for (let j = 0; j < 6; j++) for (let i = 0; i < 6; i++) bloques.push([i, j]);
    bloques.sort((a, b) => a[0] + a[1] - b[0] - b[1]).forEach(([i, j], k) => {
      const h = 40 + rnd(i * 9 + j * 13) * 200, oro = (i === 5 && j === 0);
      const poner = prisma(svg, iso, i * 160 + 10, j * 160 + 10, 120, 120, oro ? ["#FACC15", "#EAB308", "#EAB308"] : ["#2A3460", "#131A3A", "#0D1230"]);
      const o = { h: 0 }; tl.to(o, { h, duration: .6, ease: "back.out(1.6)", onUpdate: () => poner(o.h) }, t + .3 + k * .02);
    });
    const d = ruta.map((p, i) => (i ? "L" : "M") + iso(...p).map(v => v.toFixed(1)).join(" ")).join(" ");
    const via = svgEl(svg, "path", { d, fill: "none", stroke: "#FACC15", "stroke-width": 12, "stroke-linecap": "round", "stroke-linejoin": "round", style: "filter:drop-shadow(0 0 14px rgba(250,204,21,.8))" });
    const ini = iso(...ruta[0]), fin = iso(...ruta[ruta.length - 1]);
    const auto = svgEl(svg, "circle", { r: 20, fill: "#FFFFFF", stroke: "#0A0E27", "stroke-width": 6, cx: ini[0], cy: ini[1] });
    const segs = ruta.slice(1).map((p, i) => Math.hypot(p[0] - ruta[i][0], p[1] - ruta[i][1])), total = segs.reduce((a, b) => a + b, 0);
    const pr = { u: 0 }, mover = () => { let l = pr.u * total, i = 0; while (i < segs.length - 1 && l > segs[i]) { l -= segs[i]; i++; } const f = Math.min(1, l / segs[i]), a = ruta[i], b = ruta[i + 1], q = iso(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f); auto.setAttribute("cx", q[0]); auto.setAttribute("cy", q[1]); };
    const tr = t + 1.2;
    tl.fromTo(via, { drawSVG: "0%" }, { drawSVG: "100%", duration: dur, ease: "power1.inOut" }, tr);
    tl.fromTo(auto, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, tr);
    tl.to(pr, { u: 1, duration: dur, ease: "power1.inOut", onUpdate: mover }, tr);
    tl.fromTo(cam, { scale: .82, rotation: -6, y: 80 }, { scale: 1.18, rotation: 0, y: -60, duration: dur + 1.6, ease: "power2.inOut", transformOrigin: fin[0] + "px " + (top + fin[1]) + "px" }, t);
    const pin = nuevo(cam, `<svg width="110" height="150" viewBox="0 0 110 150" style="position:absolute;left:${fin[0] - 55}px;top:${top + fin[1] - 150 - 230 * s}px;z-index:8;filter:drop-shadow(0 18px 20px rgba(0,0,0,.5))"><path d="M55 146C55 146 6 86 6 55a49 49 0 0 1 98 0c0 31-49 91-49 91z" fill="#FACC15"/><circle cx="55" cy="55" r="22" fill="#0A0E27"/></svg>`);
    const tarj = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;left:90px;top:${top + 760}px;box-sizing:border-box;width:900px;height:170px;border-radius:44px;display:flex;align-items:center;gap:30px;padding:0 40px;color:#fff;z-index:9">
      <div style="width:96px;height:96px;border-radius:50%;background:#FACC15;display:flex;align-items:center;justify-content:center;flex:none">${icono("usuario", 56)}</div>
      <div><div style="font-size:46px;font-weight:900">${claves(destino)}</div><div style="font-size:32px;color:#94A3B8;margin-top:4px">${claves(detalle)}</div></div></div>`);
    tl.fromTo(pin, { y: -500, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .7, ease: "bounce.out" }, tr + dur - .2);
    entrada(tl, tarj, tr + dur + .2, "sube");
    return { el: svg, pin, tarjeta: tarj, fin: tr + dur + .6 };
  }

  /* Barras isométricas que se levantan con su cifra encima. valores = [12, 30, 55] (relativos), etiquetas opcionales. */
  function edificios(tl, donde, t, valores, { top = 760, etiquetas = [], sufijo = "", stagger = .15 } = {}) {
    const caja = escena(donde), k = Math.min(6, valores.length), s = .9, iso = isoDe(540 - (k - 1) * 70, 520, s);
    const svg = nuevo(caja, `<svg width="1080" height="900" viewBox="0 0 1080 900" style="position:absolute;left:0;top:${top}px;overflow:visible;z-index:3"></svg>`);
    const mx = Math.max(...valores.slice(0, k)), hMax = 520 / s;
    svgEl(svg, "polygon", { points: [[-60, -40], [k * 160 + 20, -40], [k * 160 + 20, 200], [-60, 200]].map(p => iso(...p).join(",")).join(" "), fill: "rgba(255,255,255,.05)", stroke: "#2A3460", "stroke-width": 3 });
    tl.fromTo(svg, { autoAlpha: 0 }, { autoAlpha: 1, duration: .3 }, t);
    valores.slice(0, k).forEach((v, i) => {
      const ult = i === k - 1, poner = prisma(svg, iso, i * 160, 0, 110, 110, ult ? ["#FACC15", "#EAB308", "#EAB308"] : ["#2A3460", "#131A3A", "#0D1230"]);
      const h = v / mx * hMax, cima = iso(i * 160 + 55, 55, h);
      const num = nuevo(caja, `<div style="position:absolute;left:${cima[0]}px;top:${top + cima[1] - 90}px;transform:translateX(-50%);font-size:${ult ? 64 : 40}px;font-weight:900;color:${ult ? C.amarillo : "#FFFFFF"};white-space:nowrap;z-index:5">0${sufijo}</div>`);
      if (etiquetas[i]) { const b = iso(i * 160 + 55, 110, 0); b[1] += 30; nuevo(caja, `<div class="k2-mono" style="position:absolute;left:${b[0]}px;top:${top + b[1]}px;transform:translateX(-50%);font-size:24px;color:#94A3B8;white-space:nowrap;z-index:5">${claves(etiquetas[i])}</div>`); }
      const o = { h: 0 }, at = t + .2 + i * stagger;
      tl.to(o, { h, duration: .9, ease: "expo.out", onUpdate: () => { poner(o.h); const c = iso(i * 160 + 55, 55, o.h); num.style.top = (top + c[1] - 90) + "px"; num.textContent = Math.round(v * o.h / Math.max(1, h)).toLocaleString("es-CO") + sufijo; } }, at);
      tl.fromTo(num, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, at);
    });
    return { el: svg, fin: t + 1.1 + k * stagger };
  }

  /* Estado por segmentos (como un pedido en camino). pasos = ["Pedido","Preparando","En camino","Entregado"]. */
  function segmentos(tl, donde, t, pasos, { top = 900, dur = 2.4, estilo, entrada: ent } = {}) {
    const caja = escena(donde), k = pasos.length, ancho = (800 - (k - 1) * 14) / k;
    const card = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;left:90px;top:${top}px;box-sizing:border-box;width:900px;height:340px;border-radius:50px;padding:50px;color:#fff;z-index:4">
      <div class="k2-mono" style="font-size:24px;color:#94A3B8">Estado</div><div class="k2-est" style="font-size:64px;font-weight:900;margin-top:10px;white-space:nowrap">${claves(pasos[0])}</div>
      <div style="position:absolute;left:50px;right:50px;bottom:70px;height:22px">${pasos.map((_, i) => `<div style="position:absolute;left:${i * (ancho + 14)}px;width:${ancho}px;height:22px;border-radius:11px;background:#2A3460;overflow:hidden"><div class="k2-seg" style="width:100%;height:100%;background:#FACC15;transform-origin:0 50%;transform:scaleX(0)"></div></div>`).join("")}</div></div>`);
    entrada(tl, card, t, ent);
    const est = card.querySelector(".k2-est"), seg = card.querySelectorAll(".k2-seg"), p = dur / k;
    pasos.forEach((txt, i) => {
      const at = t + .5 + i * p;
      tl.to(seg[i], { scaleX: 1, duration: p * .9, ease: "power1.inOut" }, at);
      if (i) { tl.set(est, { text: txt }, at); tl.fromTo(est, { y: 30, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .3, ease: "back.out(2)", immediateRender: false }, at); }
    });
    tl.to(est, { color: C.amarillo, duration: .3 }, t + .5 + dur - .2);
    return { el: card, fin: t + .5 + dur };
  }

  /* Tarjeta de llegada: minutos que bajan, ruta que avanza y foto de quien llega. */
  function eta(tl, donde, t, { titulo = "Llega en", desde = 15, hasta = 3, quien = "JDT", top = 760, dur = 2, estilo, entrada: ent } = {}) {
    const caja = escena(donde);
    const card = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;left:90px;top:${top}px;box-sizing:border-box;width:900px;height:520px;border-radius:56px;padding:56px;color:#fff;z-index:4">
      <div style="display:flex;align-items:center;gap:26px"><img src="assets/logo.jpeg" style="width:100px;height:100px;border-radius:50%;border:4px solid #FACC15"><div><div style="font-size:42px;font-weight:900">${claves(quien)}</div><div class="k2-mono" style="font-size:24px;color:#94A3B8;margin-top:4px">${claves(titulo)}</div></div></div>
      <div style="position:absolute;left:56px;top:210px;font-size:170px;font-weight:900;line-height:1;color:#FACC15"><span class="k2-min">${desde}</span><span style="font-size:60px;color:#fff;margin-left:16px">min</span></div>
      <div style="position:absolute;left:56px;right:56px;bottom:66px;height:12px;border-radius:6px;background:#2A3460"><div class="k2-av" style="width:100%;height:100%;border-radius:6px;background:#FACC15;transform-origin:0 50%;transform:scaleX(0)"></div>
      <div class="k2-pt" style="position:absolute;left:0;top:-14px;width:40px;height:40px;margin-left:-20px;border-radius:50%;background:#FFFFFF;border:6px solid #FACC15"></div></div></div>`);
    entrada(tl, card, t, ent);
    const m = card.querySelector(".k2-min"), o = { v: desde };
    tl.to(o, { v: hasta, duration: dur, ease: "power1.inOut", onUpdate: () => { m.textContent = Math.round(o.v); } }, t + .5);
    tl.to(card.querySelector(".k2-av"), { scaleX: 1, duration: dur, ease: "power1.inOut" }, t + .5);
    tl.fromTo(card.querySelector(".k2-pt"), { left: "0%" }, { left: "100%", duration: dur, ease: "power1.inOut" }, t + .5);
    return { el: card, fin: t + .5 + dur };
  }

  /* Pines que caen en un mapa y abren su tarjeta con estrellas. lugares = [["Nombre", "4,9"], ...] (hasta 4). */
  function pines(tl, donde, t, lugares, { top = 560, paso = .45, estilo } = {}) {
    const caja = escena(donde), alto = 1000;
    const base = nuevo(caja, `<svg width="940" height="${alto}" viewBox="0 0 940 ${alto}" style="position:absolute;left:70px;top:${top}px;border-radius:60px;z-index:2">
      <rect width="940" height="${alto}" rx="60" fill="#0D1230" stroke="#2A3460" stroke-width="3"/>
      <path class="k2-c" d="M-20 300 C 300 260 500 420 960 360" stroke="#131A3A" stroke-width="60" fill="none"/>
      ${[140, 420, 700].map(x => `<path class="k2-c" d="M${x} 0 L${x + 60} ${alto}" stroke="#2A3460" stroke-width="14" fill="none"/>`).join("")}
      ${[180, 560, 820].map(y => `<path class="k2-c" d="M0 ${y} L940 ${y - 40}" stroke="#2A3460" stroke-width="14" fill="none"/>`).join("")}</svg>`);
    tl.fromTo(base, { autoAlpha: 0, scale: .9 }, { autoAlpha: 1, scale: 1, duration: .5, ease: "expo.out" }, t);
    tl.fromTo(base.querySelectorAll(".k2-c"), { drawSVG: "0%" }, { drawSVG: "100%", duration: .6, stagger: .05 }, t + .1);
    const sitios = [[260, 260], [700, 470], [330, 690], [740, 860]];
    return lugares.slice(0, 4).map(([nom, nota], i) => {
      const [px, py] = sitios[i], x = 70 + px, y = top + py, at = t + .6 + i * paso;
      const sombra = nuevo(caja, `<div style="position:absolute;left:${x - 30}px;top:${y - 8}px;width:60px;height:16px;border-radius:50%;background:rgba(0,0,0,.55);z-index:4"></div>`);
      const pin = nuevo(caja, `<svg width="90" height="122" viewBox="0 0 110 150" style="position:absolute;left:${x - 45}px;top:${y - 122}px;z-index:5"><path d="M55 146C55 146 6 86 6 55a49 49 0 0 1 98 0c0 31-49 91-49 91z" fill="${i ? "#FFFFFF" : "#FACC15"}"/><circle cx="55" cy="55" r="22" fill="#0A0E27"/></svg>`);
      const izq = px > 470, id = uid("est");
      const card = nuevo(caja, `<div class="${clase(estilo)}" style="position:absolute;${izq ? "right:" + (1080 - x + 60) : "left:" + (x + 60)}px;top:${y - 190}px;width:390px;padding:24px 30px;border-radius:34px;color:#fff;z-index:7">
        <div style="font-size:36px;font-weight:900;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${claves(nom)}</div>
        <div style="display:${nota === "" ? "none" : "flex"};align-items:center;gap:12px;margin-top:10px"><span style="font-size:34px;font-weight:900;color:#FACC15">${claves(nota || "5,0")}</span>
        <svg id="${id}" width="200" height="36" viewBox="0 0 200 36">${[0, 1, 2, 3, 4].map(k => `<polygon points="${estrella(18 + k * 40, 18, 17)}" fill="#FACC15"/>`).join("")}</svg></div></div>`);
      tl.fromTo(pin, { y: -380, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .6, ease: "bounce.out" }, at);
      tl.fromTo(sombra, { scale: 0 }, { scale: 1, duration: .6, ease: "bounce.out" }, at);
      tl.fromTo(card, { scale: 0, autoAlpha: 0, transformOrigin: izq ? "100% 100%" : "0% 100%" }, { scale: 1, autoAlpha: 1, duration: .45, ease: "back.out(2)" }, at + .45);
      tl.fromTo(document.querySelectorAll("#" + id + " polygon"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .25, stagger: .05, ease: "back.out(3)" }, at + .6);
      return { pin, tarjeta: card };
    });
  }

  /* Círculo de descarga 0→100 % que termina en check y botón "Abrir". */
  function descarga(tl, donde, t, { etiqueta = "Instalando", listo = "¡Lista!", boton = "Abrir", top = 640, dur = 1.8 } = {}) {
    const caja = escena(donde), id = uid("dl"), idc = uid("dc"), idf = uid("df");
    const el = nuevo(caja, `<div style="position:absolute;left:240px;top:${top}px;width:600px;height:600px;z-index:4">
      <svg width="600" height="600" viewBox="0 0 600 600"><circle cx="300" cy="300" r="250" fill="rgba(255,255,255,.04)" stroke="#2A3460" stroke-width="34"/>
      <circle id="${id}" cx="300" cy="300" r="250" fill="none" stroke="#FACC15" stroke-width="34" stroke-linecap="round" transform="rotate(-90 300 300)" style="filter:drop-shadow(0 0 20px rgba(250,204,21,.7))"/>
      <circle id="${idf}" cx="300" cy="300" r="0" fill="#FACC15"/><path id="${idc}" d="M200 305l70 70 140-150" fill="none" stroke="#0A0E27" stroke-width="44" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <img class="k2-lg" src="assets/logo.jpeg" style="position:absolute;left:230px;top:150px;width:140px;height:140px;border-radius:36px">
      <div class="k2-pc" style="position:absolute;left:0;right:0;top:320px;text-align:center;font-size:110px;font-weight:900;color:#fff">0%</div></div>`);
    const eti = nuevo(caja, `<div class="k-t" style="top:${top + 660}px;font-size:64px">${claves(etiqueta)}</div>`);
    const btn = nuevo(caja, `<div style="position:absolute;left:340px;top:${top + 780}px;width:400px;height:130px;border-radius:65px;background:#FACC15;color:#0A0E27;font-size:56px;font-weight:900;display:flex;align-items:center;justify-content:center;z-index:5">${claves(boton)}</div>`);
    tl.fromTo(el, { scale: .4, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .6, ease: "back.out(1.6)" }, t);
    tl.fromTo(eti, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .4 }, t + .2);
    const pc = el.querySelector(".k2-pc"), o = { v: 0 };
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: dur, ease: "power2.inOut" }, t + .4);
    tl.to(o, { v: 100, duration: dur, ease: "power2.inOut", onUpdate: () => { pc.textContent = Math.round(o.v) + "%"; } }, t + .4);
    const f = t + .4 + dur;
    tl.to([pc, el.querySelector(".k2-lg")], { autoAlpha: 0, scale: .5, duration: .2 }, f);
    tl.fromTo("#" + idf, { attr: { r: 0 } }, { attr: { r: 232 }, duration: .45, ease: "back.out(1.8)" }, f);
    tl.fromTo("#" + idc, { drawSVG: "0%" }, { drawSVG: "100%", duration: .35 }, f + .25);
    tl.set(eti, { text: listo }, f + .2);
    tl.fromTo(btn, { scale: 0, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .45, ease: "back.out(2.4)" }, f + .5);
    const r = K.enCuadro(el); K.chispas(tl, r.x + r.w / 2, r.y + r.h / 2, f + .1);
    gsap.set(["#" + idc], { drawSVG: "0%" });
    return { el, boton: btn, fin: f + .9 };
  }

  Object.assign(K, { entrada, ENTRADAS, planos, despiece, rejilla, teclado, bezier, seleccion, globo, mapa, edificios, segmentos, eta, pines, descarga });
})();
