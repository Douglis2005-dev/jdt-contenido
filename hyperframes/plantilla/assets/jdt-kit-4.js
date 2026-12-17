/* KIT de JDT, tanda 3: Red Bull, ChatGPT y detalles de Neuralink, Claude, Google Maps y McDonald's.
   Se suma a window.KIT después de jdt-kit-3.js. Todo determinista, en `tl`, con colores de la marca. */
(() => {
  const K = window.KIT, C = K.C, rnd = K.rnd, escena = K.escena, icono = K.icono, posicion = K.posicion;
  const nuevo = (p, h, c) => { const e = K.nuevo(p, h, c); if (e.style) e.style.boxSizing = "border-box"; return e; };
  const raiz = () => document.querySelector('[data-composition-id="main"]');
  const claves = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])).replace(/\*([^*]+)\*/g, '<span style="color:' + C.amarillo + '">$1</span>');
  let n = 0; const uid = p => p + "-k4-" + (++n);
  const durEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].duracion : def; };
  const iniEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].inicio : def; };
  const resto = (donde, t, def = 3) => Math.max(.8, durEsc(donde, def + (t - iniEsc(donde, t))) - (t - iniEsc(donde, t)));

  const css = document.createElement("style");
  css.textContent = `
  .k4-hielo{position:absolute;border-radius:26%;background:linear-gradient(135deg,rgba(255,255,255,.75),rgba(255,255,255,.18) 45%,rgba(255,255,255,.35));border:3px solid rgba(255,255,255,.8);box-shadow:inset 0 0 22px rgba(255,255,255,.7),0 16px 30px rgba(10,14,39,.35)}
  .k4-hielo::after{content:"";position:absolute;left:18%;top:14%;width:30%;height:22%;border-radius:50%;background:rgba(255,255,255,.95);filter:blur(2px)}
  .k4-neon{box-shadow:0 0 0 2px rgba(250,204,21,.55),0 0 60px rgba(250,204,21,.35),0 50px 120px rgba(0,0,0,.6)}
  .k4-mono{font-family:"SFMono-Regular",Menlo,Consolas,monospace;letter-spacing:.3em;text-transform:uppercase}`;
  document.head.appendChild(css);

  /* ---------- Red Bull ---------- */

  /* Revelado de marca: un sol de luz crece, el logo estalla con marcas radiales, entra el nombre y (opcional) un botón y la cuenta. */
  function revelado(tl, donde, t, { texto = "JDT *TECHNOLOGICS*", boton = "", cuenta = "", cy = 860 } = {}) {
    const caja = escena(donde);
    const halo = nuevo(caja, `<div style="position:absolute;left:${540 - 700}px;top:${cy - 700}px;width:1400px;height:1400px;border-radius:50%;background:radial-gradient(circle,rgba(250,204,21,.55),rgba(250,204,21,.12) 40%,rgba(250,204,21,0) 70%);z-index:1"></div>`);
    const sol = nuevo(caja, `<div style="position:absolute;left:440px;top:${cy - 100}px;width:200px;height:200px;border-radius:50%;background:#FACC15;box-shadow:0 0 80px 20px rgba(250,204,21,.7);z-index:2"></div>`);
    const logo = nuevo(caja, `<img src="assets/logo.jpeg" style="position:absolute;left:400px;top:${cy - 140}px;width:280px;height:280px;border-radius:50%;border:6px solid #FACC15;z-index:3">`);
    const marcas = Array.from({ length: 16 }, (_, i) => { const a = i / 16 * 360; return nuevo(caja, `<div style="position:absolute;left:530px;top:${cy - 230}px;width:20px;height:60px;border-radius:10px;background:${i % 2 ? "#FFFFFF" : "#FACC15"};transform-origin:10px 230px;transform:rotate(${a}deg);z-index:2"></div>`); });
    const nom = nuevo(caja, `<div class="k-t" style="top:${cy + 190}px;font-size:84px">${claves(texto)}</div>`);
    K.ajustar(nom, 920);
    tl.fromTo(halo, { scale: 0, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: 1.2, ease: "expo.out" }, t);
    tl.fromTo(sol, { scale: 0 }, { scale: 1, duration: .45, ease: "back.out(2)" }, t + .1);
    tl.to(sol, { scale: 0, duration: .2, ease: "power2.in" }, t + .6);
    tl.fromTo(logo, { scale: 0, rotation: -25 }, { scale: 1, rotation: 0, duration: .55, ease: "back.out(2.2)" }, t + .7);
    tl.fromTo(marcas, { y: 60, scaleY: 0, autoAlpha: 1 }, { y: 0, scaleY: 1, duration: .25, ease: "expo.out", stagger: .01 }, t + .75);
    tl.to(marcas, { y: -90, autoAlpha: 0, duration: .45, ease: "power2.out", stagger: .01 }, t + 1);
    const sp = SplitText.create(nom, { type: "chars" });
    tl.fromTo(sp.chars, { y: 60, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .4, stagger: .025, ease: "back.out(2)" }, t + 1.05);
    let fin = t + 1.5;
    if (boton) {
      const b = nuevo(caja, `<div style="position:absolute;left:540px;top:${cy + 340}px;transform:translateX(-50%);padding:26px 60px;border-radius:60px;background:#FACC15;color:#0A0E27;font-size:46px;font-weight:900;white-space:nowrap;z-index:3"><span>${claves(boton)}</span></div>`);
      tl.fromTo(b, { scale: 0 }, { scale: 1, duration: .4, ease: "back.out(2.4)" }, t + 1.5); fin += .4;
    }
    if (cuenta) { const c = nuevo(caja, `<div class="k-t" style="top:${cy + 500}px;font-size:40px;font-weight:700;color:#94A3B8">${claves(cuenta)}</div>`); tl.fromTo(c, { autoAlpha: 0 }, { autoAlpha: 1, duration: .3 }, t + 1.8); }
    return { logo, nombre: nom, fin };
  }

  /* Hielos de vidrio que flotan y giran despacio (frescura, ligereza). zona = [x0, y0, x1, y1]. */
  function hielos(tl, donde, t, { cuantos = 8, zona = [60, 520, 1020, 1500], z = 6 } = {}) {
    const caja = escena(donde), d = resto(donde, t);
    return Array.from({ length: cuantos }, (_, i) => {
      const lado = 70 + rnd(i + 31) * 90, x = zona[0] + rnd(i + 3) * (zona[2] - zona[0] - lado), y = zona[1] + rnd(i + 13) * (zona[3] - zona[1] - lado);
      const h = nuevo(caja, `<div class="k4-hielo" style="left:${x}px;top:${y}px;width:${lado}px;height:${lado}px;z-index:${z + (i % 2)}"></div>`);
      const r0 = (rnd(i + 7) - .5) * 60;
      tl.fromTo(h, { scale: 0, rotation: r0 - 90, autoAlpha: 0 }, { scale: 1, rotation: r0, autoAlpha: .95, duration: .5, ease: "back.out(2)" }, t + i * .06);
      tl.to(h, { y: -60 - rnd(i) * 80, x: (rnd(i + 5) - .5) * 80, rotation: r0 + (rnd(i + 9) - .5) * 120, duration: d, ease: "sine.inOut" }, t + .3);
      return h;
    });
  }

  /* Héroe: cuatro palabras gigantes entran con desenfoque de movimiento y abren espacio al objeto del centro (teléfono o logo). */
  function heroe(tl, donde, t, palabras, { etiqueta = "", centro = "telefono", cy = 980, conHielos = true } = {}) {
    const caja = escena(donde), [a, b, c, d] = palabras.concat(["", "", "", ""]);
    const sup = etiqueta ? nuevo(caja, `<div class="k4-mono" style="position:absolute;left:0;right:0;top:${cy - 380}px;text-align:center;font-size:28px;color:#94A3B8;z-index:3">${claves(etiqueta)}</div>`) : null;
    const pos = [[a, 245, cy - 200, -1], [b, 835, cy - 200, 1], [c, 245, cy + 30, -1], [d, 835, cy + 30, 1]];
    const els = pos.filter(p => p[0]).map(([txt, x, y, lado], i) => {
      const e = nuevo(caja, `<div style="position:absolute;left:${x}px;top:${y}px;transform:translateX(-50%);font-size:170px;font-weight:900;line-height:1;letter-spacing:-.04em;color:#FFFFFF;white-space:nowrap;z-index:3">${claves(txt)}</div>`);
      K.ajustar(e, 350);
      tl.fromTo(e, { x: lado * 700, autoAlpha: 0, filter: "blur(30px)", scaleX: 1.6 }, { x: 0, autoAlpha: 1, filter: "blur(0px)", scaleX: 1, duration: .45, ease: "expo.out" }, t + .1 + i * .08);
      return e;
    });
    let obj;
    if (centro === "logo") obj = nuevo(caja, `<img src="assets/logo.jpeg" style="position:absolute;left:390px;top:${cy - 200}px;width:300px;height:300px;border-radius:50%;border:8px solid #FACC15;box-shadow:0 40px 90px rgba(0,0,0,.55);z-index:5">`);
    else obj = nuevo(caja, `<div style="position:absolute;left:410px;top:${cy - 330}px;width:260px;height:540px;border-radius:56px;background:linear-gradient(160deg,#2A3460,#0D1230);border:10px solid #131A3A;box-shadow:0 60px 120px rgba(0,0,0,.6),inset 0 2px 0 rgba(255,255,255,.25);z-index:5;overflow:hidden">
      <div style="position:absolute;inset:0;background:linear-gradient(120deg,rgba(255,255,255,0) 30%,rgba(255,255,255,.25) 45%,rgba(255,255,255,0) 60%)" class="k4-bri"></div>
      <img src="assets/logo.jpeg" style="position:absolute;left:55px;top:150px;width:130px;height:130px;border-radius:32px">
      ${[0, 1, 2].map(i => `<div style="position:absolute;left:30px;right:30px;top:${320 + i * 50}px;height:30px;border-radius:15px;background:${i ? "rgba(255,255,255,.12)" : "#FACC15"}"></div>`).join("")}</div>`);
    tl.fromTo(obj, { y: 500, rotation: -16, autoAlpha: 0 }, { y: 0, rotation: -6, autoAlpha: 1, duration: .7, ease: "back.out(1.5)" }, t + .45);
    tl.to(obj, { rotation: 4, y: -24, duration: Math.max(1, resto(donde, t) - 1.2), ease: "sine.inOut" }, t + 1.15);
    const bri = obj.querySelector && obj.querySelector(".k4-bri");
    if (bri) tl.fromTo(bri, { x: -300 }, { x: 300, duration: .9, ease: "power2.inOut" }, t + 1);
    if (sup) tl.fromTo(sup, { autoAlpha: 0, letterSpacing: "1em" }, { autoAlpha: 1, letterSpacing: ".3em", duration: .6, ease: "expo.out" }, t);
    if (conHielos) hielos(tl, donde, t + .7, { cuantos: 7, zona: [120, cy - 420, 960, cy + 300] });
    return { palabras: els, objeto: obj };
  }

  /* Transición entre escenas en el segundo `t` del corte: "iris", "barrido", "persiana" o "boton" (un círculo crece desde un punto). */
  function transicion(tl, t, tipo = "iris", { color = C.amarillo, x = 540, y = 960 } = {}) {
    const r = raiz(), cub = .32, sal = .34;
    if (tipo === "barrido") {
      const p = nuevo(r, `<div style="position:absolute;left:0;top:0;width:1080px;height:1920px;background:${color};z-index:55"></div>`);
      gsap.set(p, { xPercent: 101 });
      tl.fromTo(p, { xPercent: 101 }, { xPercent: 0, duration: cub, ease: "power3.in", immediateRender: false }, t - cub);
      tl.to(p, { xPercent: -101, duration: sal, ease: "power3.out" }, t);
      return p;
    }
    if (tipo === "persiana") {
      const tiras = Array.from({ length: 8 }, (_, i) => nuevo(r, `<div style="position:absolute;left:0;top:${i * 240}px;width:1080px;height:241px;background:${i % 2 ? C.dorado : color};z-index:55"></div>`));
      gsap.set(tiras, { scaleX: 0 });
      tl.fromTo(tiras, { scaleX: 0, transformOrigin: "0% 50%" }, { scaleX: 1, duration: cub * .7, stagger: .025, ease: "power2.in", immediateRender: false }, t - cub);
      tl.to(tiras, { scaleX: 0, transformOrigin: "100% 50%", duration: sal * .7, stagger: .025, ease: "power2.out" }, t);
      return tiras;
    }
    const lado = 2 * Math.hypot(Math.max(x, 1080 - x), Math.max(y, 1920 - y)) + 40;
    const c = nuevo(r, `<div style="position:absolute;left:${x - lado / 2}px;top:${y - lado / 2}px;width:${lado}px;height:${lado}px;border-radius:50%;background:${tipo === "boton" ? "#FFFFFF" : color};z-index:55"></div>`);
    gsap.set(c, { scale: 0 });
    tl.fromTo(c, { scale: 0 }, { scale: 1, duration: cub, ease: "power3.in", immediateRender: false }, t - cub);
    if (tipo === "boton") tl.to(c, { autoAlpha: 0, duration: .2, ease: "power1.in" }, t);
    else tl.to(c, { scale: 0, duration: sal, ease: "power3.out" }, t);
    return c;
  }

  /* ---------- ChatGPT ---------- */

  /* Arcos de luz neón que barren alrededor de un punto que brilla (apertura elegante). */
  function arcos(tl, donde, t, { cy = 900, dur = 1.4 } = {}) {
    const caja = escena(donde), o = 500;
    const svg = nuevo(caja, `<svg width="1000" height="1000" viewBox="0 0 1000 1000" style="position:absolute;left:40px;top:${cy - o}px;overflow:visible;z-index:3">
      ${[[160, -20, "#FACC15"], [260, 70, "#FFFFFF"], [360, 150, "#FACC15"], [450, 230, "#EAB308"]].map(([r, a, c]) => `<circle class="k4-arc" cx="500" cy="500" r="${r}" fill="none" stroke="${c}" stroke-width="${16 - r / 60}" stroke-linecap="round" transform="rotate(${a} 500 500)" style="filter:drop-shadow(0 0 18px ${c})"/>`).join("")}
      <circle class="k4-pt" cx="500" cy="500" r="18" fill="#FFFFFF" style="filter:drop-shadow(0 0 30px #FACC15)"/></svg>`);
    const arcs = svg.querySelectorAll(".k4-arc");
    gsap.set(arcs, { drawSVG: "0% 0%" });
    tl.fromTo(svg.querySelector(".k4-pt"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .4, ease: "back.out(3)" }, t);
    arcs.forEach((a, i) => {
      tl.fromTo(a, { drawSVG: "0% 0%" }, { drawSVG: "10% 45%", duration: dur * .45, ease: "power2.in", immediateRender: false }, t + .15 + i * .1);
      tl.to(a, { drawSVG: "100% 100%", duration: dur * .55, ease: "power2.out" }, t + .15 + i * .1 + dur * .45);
    });
    tl.to(svg.querySelector(".k4-pt"), { scale: 3, autoAlpha: 0, duration: .4, ease: "power2.in" }, t + .3 + dur);
    return { el: svg, fin: t + .3 + dur };
  }

  /* Frase que se escribe y la palabra clave (*así*) entra grande con desenfoque mientras la línea se corre. */
  function frase(tl, donde, t, texto, { top = 820, tam = 70, grande = 1.7 } = {}) {
    const caja = escena(donde), partes = String(texto).split(/(\*[^*]+\*)/).filter(Boolean);
    const el = nuevo(caja, `<div class="k-t" style="top:${top}px;font-size:${tam}px;font-weight:700;letter-spacing:-.02em"></div>`);
    const spans = partes.map(p => { const clave = /^\*.*\*$/.test(p), s = document.createElement("span"); s.textContent = clave ? p.slice(1, -1) : p; if (clave) { s.style.cssText = `display:inline-block;font-size:${grande}em;font-weight:900;color:${C.amarillo};text-shadow:0 0 40px rgba(250,204,21,.6)`; s.dataset.clave = 1; } el.appendChild(s); return s; });
    K.ajustar(el, 920);
    let at = t;
    spans.forEach(s => {
      if (s.dataset.clave) { tl.fromTo(s, { autoAlpha: 0, filter: "blur(26px)", scale: 1.5 }, { autoAlpha: 1, filter: "blur(0px)", scale: 1, duration: .6, ease: "expo.out" }, at + .1); at += .7; }
      else { const txt = s.textContent, dd = Math.min(1, txt.length * .035); tl.fromTo(s, { text: "" }, { text: txt, duration: dd, ease: "none" }, at); at += dd; }
    });
    tl.fromTo(el, { x: 60 }, { x: 0, duration: at - t + .4, ease: "power2.out" }, t);
    return { el, fin: at };
  }

  /* Menú de vidrio flotando en perspectiva con borde de luz y un selector que baja por las opciones. */
  function menu3d(tl, donde, t, items, { titulo = "JDT *App*", top = 620, elegir = null } = {}) {
    const caja = escena(donde), k = Math.min(6, items.length);
    const tit = nuevo(caja, `<div class="k-t" style="top:${top - 150}px;font-size:84px;text-shadow:0 0 40px rgba(250,204,21,.45)">${claves(titulo)}</div>`);
    const card = nuevo(caja, `<div class="k-vidrio k4-neon" style="position:absolute;left:170px;top:${top}px;width:740px;border-radius:46px;padding:30px;color:#fff;z-index:4">
      <div style="height:84px;border-radius:26px;background:rgba(255,255,255,.07);display:flex;align-items:center;gap:20px;padding:0 24px;margin-bottom:16px"><img src="assets/logo.jpeg" style="width:52px;height:52px;border-radius:50%"><div style="flex:1;height:14px;border-radius:7px;background:rgba(255,255,255,.12)"></div>${icono("lupa", 40, "#94A3B8", 2.4)}</div>
      <div style="position:relative"><div class="k4-sel" style="position:absolute;left:0;right:0;top:0;height:92px;border-radius:24px;background:rgba(250,204,21,.16);border:2px solid rgba(250,204,21,.6)"></div>
      ${items.slice(0, k).map(([txt, ic]) => `<div class="k4-op" style="position:relative;height:92px;display:flex;align-items:center;gap:24px;padding:0 26px;font-size:40px;font-weight:600">${icono(ic || "rayo", 44, "#FFFFFF", 2.2)}<span>${claves(txt)}</span></div>`).join("")}</div></div>`);
    tl.fromTo(tit, { autoAlpha: 0, y: -30, filter: "blur(16px)" }, { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: .6, ease: "expo.out" }, t);
    tl.fromTo(card, { autoAlpha: 0, y: 200, rotationX: 40, rotationY: -25, transformPerspective: 1600 }, { autoAlpha: 1, y: 0, rotationX: 12, rotationY: -14, duration: .9, ease: "expo.out" }, t + .15);
    tl.to(card, { rotationY: -4, rotationX: 6, y: -20, duration: Math.max(1, resto(donde, t) - 1), ease: "sine.inOut" }, t + 1.05);
    const ops = card.querySelectorAll(".k4-op"), sel = card.querySelector(".k4-sel");
    tl.fromTo(ops, { autoAlpha: 0, x: 40 }, { autoAlpha: 1, x: 0, duration: .35, stagger: .06, ease: "expo.out" }, t + .5);
    const dest = elegir == null ? k - 1 : Math.min(k - 1, elegir);
    tl.fromTo(sel, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, t + .9);
    tl.to(sel, { y: dest * 92, duration: .25 + dest * .12, ease: "power2.inOut" }, t + 1.1);
    tl.to(ops[dest], { color: C.amarillo, duration: .15 }, t + 1.15 + dest * .12);
    return { el: card, opciones: ops };
  }

  /* Chat: una pregunta que se escribe, el cursor pulsa enviar y llega la respuesta línea por línea. */
  function chat(tl, donde, t, pregunta, respuesta, { top = 560, saludo = "¿Por dónde *empezamos*?" } = {}) {
    const caja = escena(donde), lineas = respuesta.slice(0, 7);
    const sal = saludo ? nuevo(caja, `<div class="k-t" style="top:${top}px;font-size:72px">${claves(saludo)}</div>`) : null;
    const barra = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:70px;top:${top + 150}px;width:940px;height:150px;border-radius:44px;display:flex;align-items:center;gap:22px;padding:0 20px 0 44px;color:#fff;font-size:${Math.max(30, Math.min(42, Math.round(1150 / Math.max(1, pregunta.length))))}px;z-index:5;white-space:nowrap;overflow:hidden">
      <span style="color:#94A3B8;font-size:56px">+</span><span class="k4-q" style="flex:1"></span><div class="k4-env" style="width:96px;height:96px;border-radius:50%;background:#FFFFFF;display:flex;align-items:center;justify-content:center;flex:none"><svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="#0A0E27" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></div></div>`);
    const resp = nuevo(caja, `<div style="position:absolute;left:90px;top:${top + 360}px;width:900px;color:#fff;font-size:38px;line-height:1.45;z-index:4">${lineas.map(l => `<div class="k4-l" style="margin:10px 0">${claves(l)}</div>`).join("")}</div>`);
    if (sal) tl.fromTo(sal, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .45, ease: "expo.out" }, t);
    tl.fromTo(barra, { autoAlpha: 0, y: 60, scaleX: .7 }, { autoAlpha: 1, y: 0, scaleX: 1, duration: .5, ease: "expo.out" }, t + .15);
    const dq = Math.min(1.4, .045 * pregunta.length + .2);
    tl.to(barra.querySelector(".k4-q"), { text: pregunta, duration: dq, ease: "none" }, t + .55);
    const tq = K.toca(tl, barra.querySelector(".k4-env"), t + .5 + dq, { llegada: .6 });
    const ls = resp.querySelectorAll(".k4-l");
    gsap.set(ls, { autoAlpha: 0 });
    ls.forEach((l, i) => tl.fromTo(l, { autoAlpha: 0, y: 24, filter: "blur(8px)" }, { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: .35, ease: "expo.out", immediateRender: false }, tq + .35 + i * .14));
    tl.to(resp, { y: -40, duration: 1.4, ease: "sine.inOut" }, tq + .4);
    return { barra, respuesta: resp, fin: tq + .35 + ls.length * .14 };
  }

  /* Postal: ventana con borde de luz que se abre en 3D y muestra una ciudad del futuro (capas con parallax). */
  function postal(tl, donde, t, { top = 600, texto = "" } = {}) {
    const caja = escena(donde), d = resto(donde, t);
    const torres = Array.from({ length: 9 }, (_, i) => { const x = 70 + i * 92 + rnd(i) * 20, h = 60 + rnd(i + 4) * 130, w = 34 + rnd(i + 8) * 22;
      return `<rect x="${x}" y="${470 - h}" width="${w}" height="${h}" rx="${w / 2.2}" fill="${i % 3 ? "#94A3B8" : "#FFFFFF"}"/>` + Array.from({ length: Math.floor(h / 34) }, (_, k) => `<rect x="${x + w / 2 - 4}" y="${470 - h + 20 + k * 34}" width="8" height="12" rx="3" fill="#FACC15"/>`).join(""); }).join("");
    const card = nuevo(caja, `<div class="k4-neon" style="position:absolute;left:90px;top:${top}px;width:900px;height:620px;border-radius:40px;overflow:hidden;z-index:4">
      <svg width="900" height="620" viewBox="0 0 900 620"><defs><linearGradient id="${uid("cielo")}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D1230"/><stop offset="1" stop-color="#2A3460"/></linearGradient></defs>
      <rect width="900" height="620" fill="#131A3A"/><rect width="900" height="620" fill="url(#cielo-k4-${n})"/>
      <circle class="k4-sol" cx="640" cy="170" r="70" fill="#FACC15" style="filter:drop-shadow(0 0 40px #FACC15)"/>
      <g class="k4-c1"><path d="M-40 430 L120 250 L220 340 L360 170 L520 380 L640 260 L800 400 L960 300 L960 620 L-40 620Z" fill="#2A3460"/><path d="M320 215 L360 170 L405 225 L380 215 L360 230Z M100 272 L120 250 L145 280Z" fill="#FFFFFF"/></g>
      <g class="k4-c2">${torres}</g>
      <g class="k4-c3"><path d="M-40 520 C200 470 380 560 520 520 S820 470 960 520 L960 620 L-40 620Z" fill="#0D1230"/><path class="k4-rio" d="M-40 560 C200 520 380 600 520 565 S820 520 960 560" stroke="#FACC15" stroke-width="14" fill="none" stroke-linecap="round" opacity=".85"/></g></svg></div>`);
    tl.fromTo(card, { autoAlpha: 0, scale: .35, rotationX: 50, rotationY: -30, transformPerspective: 1800 }, { autoAlpha: 1, scale: 1, rotationX: 14, rotationY: -10, duration: .9, ease: "expo.out" }, t);
    tl.to(card, { rotationX: 4, rotationY: 6, duration: Math.max(1, d - .9), ease: "sine.inOut" }, t + .9);
    tl.fromTo(card.querySelector(".k4-c1"), { x: 0 }, { x: -20, duration: d, ease: "sine.inOut" }, t);
    tl.fromTo(card.querySelector(".k4-c2"), { x: 30, y: 200 }, { x: -40, y: 0, duration: d, ease: "expo.out" }, t + .3);
    tl.fromTo(card.querySelector(".k4-c3"), { x: 0 }, { x: -70, duration: d, ease: "sine.inOut" }, t);
    tl.fromTo(card.querySelector(".k4-rio"), { drawSVG: "0%" }, { drawSVG: "100%", duration: 1.2, ease: "power2.inOut" }, t + .6);
    tl.fromTo(card.querySelector(".k4-sol"), { attr: { cy: 360 } }, { attr: { cy: 170 }, duration: 1.4, ease: "expo.out" }, t + .2);
    if (texto) { const tx = nuevo(caja, `<div class="k-t" style="top:${top + 680}px;font-size:64px">${claves(texto)}</div>`); K.ajustar(tx, 920); tl.fromTo(tx, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .4, ease: "expo.out" }, t + .8); }
    return { el: card };
  }

  /* Texto gigante desenfocado que se desliza detrás y una frase nítida encima. */
  function gigante(tl, donde, t, fondoTexto = "Imagínalo", encima = "nosotros lo *construimos*", { cy = 960 } = {}) {
    const caja = escena(donde), d = resto(donde, t);
    const g = nuevo(caja, `<div style="position:absolute;left:0;top:${cy - 260}px;font-size:420px;font-weight:900;letter-spacing:-.05em;line-height:1;white-space:nowrap;color:#2A3460;text-shadow:0 0 60px rgba(250,204,21,.35);filter:blur(5px);z-index:1">${claves(fondoTexto).replace(/color:#FACC15/g, "color:#EAB308")}</div>`);
    const e = nuevo(caja, `<div class="k-t" style="top:${cy - 50}px;font-size:84px;z-index:3">${claves(encima)}</div>`);
    K.ajustar(e, 920);
    tl.fromTo(g, { x: 400, scale: 1.25, autoAlpha: 0 }, { x: -Math.max(400, g.scrollWidth - 900), scale: 1, autoAlpha: 1, duration: d, ease: "power1.inOut" }, t);
    tl.fromTo(e, { autoAlpha: 0, filter: "blur(20px)", y: 40 }, { autoAlpha: 1, filter: "blur(0px)", y: 0, duration: .6, ease: "expo.out" }, t + Math.min(1, d * .35));
    return { fondo: g, texto: e };
  }

  /* ---------- Neuralink, Claude, Maps, McDonald's ---------- */

  const FORMAS = {
    onda: [[60, 420], [220, 180], [380, 420], [540, 180], [700, 420]],
    rayo: [[430, 60], [230, 420], [400, 420], [300, 740], [600, 300], [430, 300], [530, 60]],
    estrella: Array.from({ length: 11 }, (_, i) => { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 150 : 340; return [380 + Math.cos(a) * r, 400 + Math.sin(a) * r]; }),
    flecha: [[80, 640], [300, 420], [440, 540], [700, 180], [700, 340], [700, 180], [540, 180]],
    check: [[120, 420], [320, 620], [680, 200]],
  };
  /* Trazo con nodos: una línea luminosa dibuja una forma punto por punto (onda, rayo, estrella, flecha, check) o tus `puntos`. */
  function trazo(tl, donde, t, { forma = "onda", puntos = null, top = 600, dur = 1.6, texto = "" } = {}) {
    const caja = escena(donde), P = puntos || FORMAS[forma] || FORMAS.onda, id = uid("tr");
    const xs = P.map(p => p[0]), ys = P.map(p => p[1]), w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys), ox = 540 - (Math.min(...xs) + w / 2), oy = top - Math.min(...ys);
    const svg = nuevo(caja, `<svg width="1080" height="1920" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;overflow:visible;z-index:3">
      <path id="${id}" d="${P.map((p, i) => (i ? "L" : "M") + (p[0] + ox).toFixed(0) + " " + (p[1] + oy).toFixed(0)).join(" ")}" fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" style="filter:drop-shadow(0 0 14px rgba(255,255,255,.8))"/>
      ${P.map(p => `<circle class="k4-nd" cx="${(p[0] + ox).toFixed(0)}" cy="${(p[1] + oy).toFixed(0)}" r="14" fill="#0A0E27" stroke="#FACC15" stroke-width="6"/>`).join("")}
      <circle class="k4-pun" r="16" fill="#FACC15" cx="0" cy="0" style="filter:drop-shadow(0 0 20px #FACC15)"/></svg>`);
    const camino = svg.querySelector("#" + id), L = camino.getTotalLength();
    tl.fromTo(camino, { drawSVG: "0%" }, { drawSVG: "100%", duration: dur, ease: "power1.inOut" }, t);
    const pun = svg.querySelector(".k4-pun");
    tl.fromTo(pun, { motionPath: { path: camino, align: camino, alignOrigin: [.5, .5], start: 0, end: 0 } }, { motionPath: { path: camino, align: camino, alignOrigin: [.5, .5], start: 0, end: 1 }, duration: dur, ease: "power1.inOut", immediateRender: true }, t);
    let acum = 0;
    svg.querySelectorAll(".k4-nd").forEach((nd, i) => {
      if (i) acum += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]);
      const f = acum / L, at = t + dur * (f < .5 ? Math.sqrt(f / 2) : 1 - Math.sqrt((1 - f) / 2));     // aprox. del ease power1.inOut
      tl.fromTo(nd, { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .25, ease: "back.out(3)" }, at);
    });
    tl.to(pun, { scale: 2.5, autoAlpha: 0, transformOrigin: "50% 50%", duration: .4 }, t + dur);
    if (texto) { const tx = nuevo(caja, `<div class="k-t" style="top:${top + h + 80}px;font-size:80px">${claves(texto)}</div>`); K.ajustar(tx, 920); tl.fromTo(tx, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .4, ease: "expo.out" }, t + dur * .7); }
    return { el: svg, fin: t + dur };
  }

  /* Cintas diagonales con una palabra repetida que corren en sentidos opuestos (fondo pop con ritmo). */
  function cintas(tl, donde, t, palabra = "TOCA", { cuantas = 3, angulo = -16, z = 1 } = {}) {
    const caja = escena(donde), d = resto(donde, t);
    return Array.from({ length: cuantas }, (_, i) => {
      const y = 620 + i * (1050 / Math.max(1, cuantas - 1 || 1)), col = [C.amarillo, "#FFFFFF", "#2A3460"][i % 3], tx = i % 3 === 2 ? C.amarillo : C.fondo;
      const c = nuevo(caja, `<div style="position:absolute;left:-600px;top:${y}px;width:2400px;height:150px;background:${col};transform:rotate(${angulo * (i % 2 ? -1 : 1)}deg);z-index:${z};overflow:hidden;border-top:6px solid #0A0E27;border-bottom:6px solid #0A0E27">
        <div class="k4-cin" style="position:absolute;left:0;top:0;height:138px;display:flex;align-items:center;white-space:nowrap;font-size:96px;font-weight:900;color:${tx};letter-spacing:.02em">${Array.from({ length: 14 }, () => palabra + "  •  ").join("")}</div></div>`);
      tl.fromTo(c, { clipPath: "inset(0% 50% 0% 50%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: .5, ease: "expo.out" }, t + i * .1);
      tl.fromTo(c.querySelector(".k4-cin"), { x: i % 2 ? -800 : 0 }, { x: i % 2 ? 0 : -800, duration: d, ease: "none" }, t);
      return c;
    });
  }

  /* Túnel radial de palabras: cada palabra apunta hacia afuera, en anillos que giran alrededor del logo. */
  function radial(tl, donde, t, palabras, { cy = 960 } = {}) {
    const caja = escena(donde), d = resto(donde, t), anillos = [[210, 8], [340, 12], [470, 16]];
    const grupos = anillos.map(([r, k], j) => {
      const gr = nuevo(caja, `<div style="position:absolute;left:540px;top:${cy}px;width:0;height:0;z-index:3"></div>`);
      for (let i = 0; i < k; i++) {
        const a = i / k * 360 + j * 11, p = palabras[(i + j * 5) % palabras.length];
        const w = nuevo(gr, `<div style="position:absolute;left:0;top:0;transform:rotate(${a}deg) translateX(${r}px) translateY(-50%);transform-origin:0 0;white-space:nowrap;font-size:${34 - j * 3}px;font-weight:${j ? 600 : 900};color:${j === 0 ? C.amarillo : j === 1 ? "#FFFFFF" : C.gris};padding:6px 16px;border-radius:30px;border:2px solid ${j === 0 ? "rgba(250,204,21,.5)" : "rgba(255,255,255,.15)"}">${claves(p)}</div>`);
        tl.fromTo(w, { autoAlpha: 0 }, { autoAlpha: 1, duration: .25 }, t + .1 + j * .15 + i * .02);
      }
      tl.fromTo(gr, { scale: .5 }, { scale: 1, duration: .8, ease: "expo.out" }, t + j * .12);
      tl.to(gr, { rotation: (j % 2 ? -1 : 1) * (40 - j * 8), duration: d, ease: "sine.inOut" }, t);
      return gr;
    });
    const logo = nuevo(caja, `<img src="assets/logo.jpeg" style="position:absolute;left:460px;top:${cy - 80}px;width:160px;height:160px;border-radius:50%;border:5px solid #FACC15;box-shadow:0 0 90px 20px rgba(250,204,21,.5);z-index:4">`);
    tl.fromTo(logo, { scale: 0 }, { scale: 1, duration: .5, ease: "back.out(2.4)" }, t);
    return { anillos: grupos, logo };
  }

  /* Galaxia: brazos en espiral de estelas que giran alrededor de un núcleo brillante. */
  function galaxia(tl, donde, t, { cy = 960, cuantas = 520, brazos = 3 } = {}) {
    const caja = escena(donde), d = resto(donde, t), cv = nuevo(caja, `<canvas width="1080" height="1920" style="position:absolute;left:0;top:0;z-index:2"></canvas>`);
    const g = cv.getContext("2d"), reloj = { s: 0 };
    const ps = Array.from({ length: cuantas }, (_, i) => { const u = Math.pow(rnd(i + 2), .7); return [u, (i % brazos) / brazos * Math.PI * 2 + (rnd(i + 5) - .5) * .5, rnd(i + 9), i % 6 ? "255,255,255" : "250,204,21"]; });
    const dibujar = () => {
      const s = reloj.s, abre = 1 - Math.pow(1 - Math.min(1, s / 1.1), 3), rot = s * .9;
      g.clearRect(0, 0, 1080, 1920); g.lineCap = "round";
      ps.forEach(([u, b, k, c]) => {
        const r = (30 + u * 480) * abre, a = b + u * 4.2 + rot * (1.4 - u), largo = .05 + .12 * (1 - u);
        g.strokeStyle = "rgba(" + c + "," + (.25 + .6 * (1 - u) * (.6 + .4 * k)).toFixed(2) + ")"; g.lineWidth = 1.5 + (1 - u) * 3.5;
        g.beginPath(); g.arc(540, cy, Math.max(1, r), a, a + largo); g.stroke();
      });
      const gr = g.createRadialGradient(540, cy, 0, 540, cy, 140); gr.addColorStop(0, "rgba(255,255,255,.95)"); gr.addColorStop(.25, "rgba(250,204,21,.55)"); gr.addColorStop(1, "rgba(250,204,21,0)");
      g.fillStyle = gr; g.fillRect(400, cy - 140, 280, 280);
    };
    dibujar();
    tl.fromTo(cv, { autoAlpha: 0 }, { autoAlpha: 1, duration: .2 }, t);
    tl.to(reloj, { s: d, duration: d, ease: "none", onUpdate: dibujar }, t);
    return { el: cv };
  }

  /* Celular con mapa: la ruta se dibuja, cae el pin y a un lado crecen barras (resultados). */
  function celular(tl, donde, t, { valores = [35, 55, 80, 100], minutos = "8 min", top = 560 } = {}) {
    const caja = escena(donde), id = uid("ru");
    const tel = nuevo(caja, `<div style="position:absolute;left:110px;top:${top}px;width:440px;height:880px;border-radius:70px;background:#131A3A;padding:14px;box-shadow:0 60px 130px rgba(0,0,0,.6),inset 0 2px 0 rgba(255,255,255,.25);z-index:4">
      <div style="position:relative;width:100%;height:100%;border-radius:58px;overflow:hidden;background:#0D1230">
      <svg width="412" height="852" viewBox="0 0 412 852" style="position:absolute;left:0;top:0">${[90, 200, 310].map(x => `<path d="M${x} 0 L${x + 30} 852" stroke="#2A3460" stroke-width="10"/>`).join("")}${[180, 400, 620].map(y => `<path d="M0 ${y} L412 ${y - 30}" stroke="#2A3460" stroke-width="10"/>`).join("")}
      <path id="${id}" d="M110 760 L120 600 L230 588 L222 380 L330 368 L318 190" fill="none" stroke="#FACC15" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" style="filter:drop-shadow(0 0 10px #FACC15)"/>
      <circle cx="110" cy="760" r="16" fill="#FFFFFF" stroke="#0A0E27" stroke-width="5"/></svg>
      <svg class="k4-pin" width="70" height="96" viewBox="0 0 110 150" style="position:absolute;left:283px;top:94px"><path d="M55 146C55 146 6 86 6 55a49 49 0 0 1 98 0c0 31-49 91-49 91z" fill="#FACC15"/><circle cx="55" cy="55" r="22" fill="#0A0E27"/></svg>
      <div class="k4-eta" style="position:absolute;left:20px;right:20px;bottom:24px;height:110px;border-radius:30px;background:#FFFFFF;color:#0A0E27;display:flex;align-items:center;gap:18px;padding:0 24px;font-size:40px;font-weight:900">${icono("reloj", 48, C.fondo, 2.6)}<span>${claves(minutos)}</span></div></div></div>`);
    const mx = Math.max(...valores), k = Math.min(4, valores.length);
    const barras = valores.slice(0, k).map((v, i) => nuevo(caja, `<div style="position:absolute;left:${620 + i * 95}px;top:${top + 840 - v / mx * 560}px;width:70px;height:${v / mx * 560}px;border-radius:22px;background:${i === k - 1 ? C.amarillo : ["#2A3460", "#94A3B8", "#FFFFFF"][i % 3]};transform-origin:50% 100%;z-index:3"></div>`));
    tl.fromTo(tel, { y: 400, rotation: -10, autoAlpha: 0 }, { y: 0, rotation: -4, autoAlpha: 1, duration: .7, ease: "back.out(1.5)" }, t);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: 1.2, ease: "power2.inOut" }, t + .5);
    tl.fromTo(tel.querySelector(".k4-pin"), { y: -200, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .5, ease: "bounce.out" }, t + 1.5);
    tl.fromTo(tel.querySelector(".k4-eta"), { y: 160 }, { y: 0, duration: .45, ease: "back.out(1.8)" }, t + 1.7);
    tl.fromTo(barras, { scaleY: 0 }, { scaleY: 1, duration: .6, stagger: .12, ease: "back.out(1.8)" }, t + .8);
    return { telefono: tel, barras, fin: t + 2.2 };
  }

  Object.assign(K, { revelado, hielos, heroe, transicion, arcos, frase, menu3d, chat, postal, gigante, trazo, FORMAS, cintas, radial, galaxia, celular });
})();
