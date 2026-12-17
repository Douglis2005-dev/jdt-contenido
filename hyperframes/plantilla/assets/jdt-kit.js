/* KIT de JDT para Lía (motor 3: HyperFrames + GSAP). Componentes premium listos: cada función arma el DOM y
   agrega sus animaciones a la línea de tiempo `tl` en el segundo `t` que le digas. Todo determinista.
   Colores solo de la marca. Ver hyperframes/LIA.md. */
(() => {
  const W = 1080, H = 1920;
  const C = { fondo: "#0A0E27", fondo2: "#0D1230", sup: "#131A3A", borde: "#2A3460", amarillo: "#FACC15", dorado: "#EAB308", blanco: "#FFFFFF", gris: "#94A3B8" };
  const rnd = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const raiz = () => document.querySelector('[data-composition-id="main"]');
  const elDe = x => (typeof x === "string" ? document.querySelector(x) : x);
  const escena = n => (typeof n === "number" ? document.querySelector("[data-escena=\"" + n + "\"]") : elDe(n));
  const nuevo = (padre, html, css = "") => { const d = document.createElement("div"); d.innerHTML = html.trim(); const e = d.firstElementChild; if (css) e.style.cssText += ";" + css; elDe(padre).appendChild(e); return e; };
  const claves = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])).replace(/\*([^*]+)\*/g, `<span style="color:${C.amarillo}">$1</span>`);
  let n = 0; const uid = p => `${p}-${++n}`;
  if (window.CustomWiggle) CustomWiggle.create("jdtSacude", { wiggles: 9, type: "easeOut" });
  /* Posición de un elemento en el lienzo SIN transformaciones (las animaciones aún no corren al armar). */
  const posicion = el => { let x = 0, y = 0, e = el; const r = raiz(); while (e && e !== r && e !== document.body) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; } return { x, y, w: el.offsetWidth, h: el.offsetHeight }; };

  const css = document.createElement("style");
  css.textContent = `
  .k-vidrio{background:linear-gradient(145deg,rgba(255,255,255,.16),rgba(255,255,255,.04));border:2px solid rgba(255,255,255,.22);box-shadow:0 40px 120px rgba(0,0,0,.55),inset 0 2px 0 rgba(255,255,255,.25);backdrop-filter:blur(22px)}
  .k-oro{background:linear-gradient(145deg,rgba(250,204,21,.22),rgba(250,204,21,.05));border-color:rgba(250,204,21,.5)}
  .k-t{position:absolute;left:80px;right:80px;text-align:center;font-weight:900;letter-spacing:-.035em;line-height:1.12;color:#fff}
  .k-tel{position:absolute;width:680px;height:1060px;border-radius:92px;background:linear-gradient(160deg,#2A3460,#0D1230);padding:18px;box-shadow:0 80px 160px rgba(0,0,0,.65),inset 0 2px 0 rgba(255,255,255,.25)}
  .k-pant{position:relative;width:100%;height:100%;border-radius:76px;background:linear-gradient(180deg,#131A3A,#0A0E27);overflow:hidden}
  .k-fila{position:absolute;left:30px;right:30px;height:118px;border-radius:30px;background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.10);display:flex;align-items:center;padding:0 26px;gap:22px;color:#fff}
  .k-av{width:62px;height:62px;border-radius:50%;background:#2A3460;flex:none}
  .k-nom{font-size:36px;font-weight:700;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .k-est{white-space:nowrap;padding:10px 22px;border-radius:30px;font-size:26px;font-weight:800;background:#2A3460;color:#94A3B8}
  .k-est.ok{background:#FACC15;color:#0A0E27}
  .k-nota{position:absolute;left:390px;top:830px;width:300px;height:260px;font-weight:800;font-size:52px;color:#0A0E27;display:flex;align-items:center;justify-content:center;text-align:center;box-shadow:0 30px 60px rgba(0,0,0,.5);border-radius:6px;padding:20px}
  .k-pil{position:absolute;left:540px;height:150px;border-radius:75px;background:#fff;color:#0A0E27;display:flex;align-items:center;gap:28px;padding:0 54px 0 24px;font-size:58px;font-weight:900;white-space:nowrap;transform:translateX(-50%)}
  .k-pil .k-ic{width:110px;height:110px;border-radius:50%;background:#FACC15;display:flex;align-items:center;justify-content:center;flex:none}`;
  document.head.appendChild(css);

  /* Íconos (trazo, 24x24). KIT.icono("moneda", 64, "#0A0E27") -> HTML <svg> */
  const ICONOS = {
    moneda: '<circle cx="12" cy="12" r="9"/><path d="M12 6.5v11M14.8 9.4c-.6-.9-1.6-1.3-2.8-1.3-1.5 0-2.6.8-2.6 1.9 0 2.6 5.6 1.4 5.6 4 0 1.1-1.2 2-2.8 2-1.2 0-2.3-.5-2.9-1.4"/>',
    grafica: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>', campana: '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    documento: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>', check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    alerta: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>', candado: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    usuario: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>', chat: '<path d="M4 5h16v11H9l-5 4z"/>', rayo: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    nube: '<path d="M7 18h10a4 4 0 0 0 0-8 6 6 0 0 0-11.5 1.5A3.5 3.5 0 0 0 7 18z"/>', engranaje: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    escudo: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>', reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', carrito: '<path d="M3 4h2l2.5 11h11L21 7H7"/><circle cx="9" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
    calendario: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>', lupa: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
    tabla: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16M15 4v16"/>', telefono: '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
    datos: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>', correo: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
  };
  const icono = (nombre, tam = 64, color = C.fondo, grosor = 2.4) =>
    `<svg width="${tam}" height="${tam}" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${grosor}" stroke-linecap="round" stroke-linejoin="round">${ICONOS[nombre] || ICONOS.rayo}</svg>`;

  /* Ajusta un texto para que quepa en `ancho` px (baja el tamaño de letra). */
  function ajustar(el, ancho = 920) {
    el = elDe(el); if (!el) return el;
    let tam = parseFloat(getComputedStyle(el).fontSize) || 100;
    for (let i = 0; i < 30 && el.scrollWidth > ancho + 2 && tam > 30; i++) { tam *= .93; el.style.fontSize = tam.toFixed(1) + "px"; }
    return el;
  }

  /* Achica los textos que no caben en el lienzo (los que escribió Lía a mano). Se corre solo antes de su código. */
  function ajustarTodo() {
    const r = raiz(); if (!r) return;
    r.querySelectorAll("[data-escena] *").forEach(el => {
      if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
      const p = posicion(el), cs = getComputedStyle(el);
      const centrado = /translate\(-50%/.test(el.getAttribute("style") || "") ? p.w / 2 : 0;
      const x0 = p.x - centrado;
      if (p.w > 960 || x0 < 20 || x0 + p.w > 1060) {
        let tam = parseFloat(cs.fontSize) || 60;
        for (let i = 0; i < 30 && el.offsetWidth > 920 && tam > 28; i++) { tam *= .92; el.style.fontSize = tam.toFixed(1) + "px"; }
        if (el.offsetWidth > 920) { el.style.whiteSpace = "normal"; el.style.maxWidth = "920px"; }
      }
    });
  }

  /* Fondo vivo: luces que se mueven, retícula y polvo dorado (se anima con tl, en todo el video). */
  function fondo(tl, { oro = .14 } = {}) {
    const cv = document.createElement("canvas"); cv.width = W; cv.height = H; cv.style.cssText = "position:absolute;inset:0;z-index:0";
    raiz().prepend(cv);
    const g = cv.getContext("2d"), reloj = { t: 0 };
    const dibujar = () => {
      const t = reloj.t; g.fillStyle = C.fondo; g.fillRect(0, 0, W, H);
      [[.18, .22, 900, "42,52,96", .9], [.85, .62, 850, "250,204,21", oro], [.35, .95, 1000, "28,37,80", .9]].forEach(([x, y, r, c, a], i) => {
        const cx = W * x + Math.sin(t * .35 + i * 2) * 110, cy = H * y + Math.cos(t * .3 + i) * 130;
        const gr = g.createRadialGradient(cx, cy, 0, cx, cy, r); gr.addColorStop(0, `rgba(${c},${a})`); gr.addColorStop(1, `rgba(${c},0)`);
        g.fillStyle = gr; g.fillRect(0, 0, W, H); });
      g.fillStyle = "rgba(255,255,255,.06)"; for (let x = 30; x < W; x += 60) for (let y = 30; y < H; y += 60) g.fillRect(x, y, 3, 3);
      for (let i = 0; i < 50; i++) {
        const x = (rnd(i) * W + Math.sin(t * .6 + i) * 30) % W, y = ((rnd(i + 99) * H - t * (20 + rnd(i + 5) * 60)) % H + H) % H;
        g.fillStyle = i % 4 ? "rgba(255,255,255,.30)" : "rgba(250,204,21,.6)"; g.beginPath(); g.arc(x, y, 2 + rnd(i + 7) * 3, 0, 7); g.fill(); }
    };
    tl.to(reloj, { t: (window.JDT && JDT.duracion) || 30, duration: (window.JDT && JDT.duracion) || 30, ease: "none", onUpdate: dibujar }, 0);
    dibujar(); return cv;
  }

  /* Titular cinético: entra letra por letra con máscara; *palabras* en amarillo; se ajusta al ancho. */
  function titular(tl, donde, texto, t, { top = 240, tam = 118, sale = null } = {}) {
    const el = nuevo(escena(donde), `<div class="k-t" style="top:${top}px;font-size:${tam}px">${claves(texto)}</div>`);
    ajustar(el, 920);
    const sp = SplitText.create(el, { type: "lines,chars", mask: "lines" });
    tl.fromTo(sp.chars, { yPercent: 105 }, { yPercent: 0, duration: .5, stagger: .014, ease: "expo.out" }, t);
    const clave = sp.chars.filter(c => c.closest("span[style*='FACC15']"));
    if (clave.length) tl.fromTo(clave, { filter: "blur(14px)", scale: 1.35 }, { filter: "blur(0px)", scale: 1, duration: .55, stagger: .014, ease: "expo.out", immediateRender: false }, t + .05);
    if (sale != null) tl.to(el, { autoAlpha: 0, y: -40, duration: .3, ease: "power2.in" }, sale);
    return el;
  }

  /* Teléfono con una app: filas [nombre, estado] (estado "ok:Pagado" sale en amarillo). Entra con resorte y giro 3D. */
  function telefono(tl, donde, t, { app = "App", filas = [], top = 560, x = 200, girar = true } = {}) {
    const tel = nuevo(escena(donde), `<div class="k-tel" style="left:${x}px;top:${top}px"><div class="k-pant">
      <div style="position:absolute;left:50%;top:22px;width:170px;height:46px;margin-left:-85px;border-radius:23px;background:#05081a"></div>
      <div style="position:absolute;left:44px;top:110px;font-size:54px;font-weight:900;color:#fff">${claves(app)}</div>
      <img src="assets/logo.jpeg" style="position:absolute;right:40px;top:100px;width:80px;height:80px;border-radius:22px"></div></div>`);
    const pant = tel.firstElementChild;
    const els = filas.slice(0, 6).map(([nom, est], i) => {
      const ok = String(est || "").startsWith("ok:"), txt = String(est || "").replace(/^ok:/, "");
      return nuevo(pant, `<div class="k-fila" style="top:${220 + i * 136}px"><div class="k-av" ${ok ? 'style="background:#FACC15"' : ""}></div><div class="k-nom">${claves(nom)}</div>${txt ? `<div class="k-est ${ok ? "ok" : ""}">${claves(txt)}</div>` : ""}</div>`);
    });
    tl.fromTo(tel, { y: 1300, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .8, ease: "back.out(1.3)" }, t);
    if (girar) tl.fromTo(tel, { rotationY: -30, rotationX: 14, transformPerspective: 1800 }, { rotationY: -8, rotationX: 4, duration: 3, ease: "sine.inOut" }, t);
    if (els.length) tl.fromTo(els, { x: 140, autoAlpha: 0 }, { x: 0, autoAlpha: 1, duration: .45, stagger: .06, ease: "expo.out" }, t + .35);
    return { el: tel, pantalla: pant, filas: els };
  }

  /* Cursor que llega en curva a `objetivo`, presiona (se hunde y rebota), deja una onda y se va. Devuelve el segundo del toque. */
  function toca(tl, objetivo, t, { llegada = .8, desde = [1150, 1900] } = {}) {
    objetivo = elDe(objetivo);
    const r = posicion(objetivo), x = r.x + r.w * .72, y = r.y + r.h * .5;
    const cur = nuevo(raiz(), `<svg width="120" height="140" viewBox="0 0 120 140" style="position:absolute;left:0;top:0;z-index:40;filter:drop-shadow(0 12px 18px rgba(0,0,0,.55))"><path d="M20 10v100l25-24 17 40 18-8-17-38h35z" fill="#fff" stroke="#0A0E27" stroke-width="6" stroke-linejoin="round"/></svg>`);
    const onda = nuevo(raiz(), `<div style="position:absolute;left:${x - 20}px;top:${y - 20}px;width:40px;height:40px;border-radius:50%;border:8px solid #FACC15;z-index:39"></div>`);
    gsap.set(cur, { x: desde[0], y: desde[1], autoAlpha: 0 }); gsap.set(onda, { autoAlpha: 0 });
    const toque = t + llegada;
    tl.set(cur, { autoAlpha: 1 }, t);
    tl.to(cur, { motionPath: { path: [{ x: desde[0], y: desde[1] }, { x: (desde[0] + x) / 2 + 120, y: (desde[1] + y) / 2 }, { x: x - 20, y: y - 10 }], curviness: 1.4 }, duration: llegada, ease: "power3.inOut" }, t);
    tl.to(cur, { scale: .85, duration: .1, yoyo: true, repeat: 1, transformOrigin: "20px 10px" }, toque - .05);
    tl.to(objetivo, { scale: .95, duration: .1, yoyo: true, repeat: 1, ease: "power2.inOut" }, toque - .05);
    tl.fromTo(onda, { scale: 1, autoAlpha: 1 }, { scale: 6, autoAlpha: 0, duration: .5, ease: "expo.out", immediateRender: false }, toque);
    tl.to(cur, { x: "+=420", y: "+=380", autoAlpha: 0, duration: .5, ease: "power3.in" }, toque + .4);
    return toque;
  }

  /* Cambia el estado de una fila del teléfono (p. ej. Pendiente -> Pagado) con un pop. */
  function estado(tl, fila, t, texto = "Listo") {
    fila = elDe(fila); const est = fila.querySelector(".k-est"), av = fila.querySelector(".k-av");
    tl.set(fila, { borderColor: C.amarillo, background: "rgba(250,204,21,.10)" }, t);
    if (av) tl.set(av, { background: C.amarillo }, t);
    if (est) { tl.set(est, { className: "k-est ok", text: texto }, t); tl.fromTo(est, { scale: 1.4 }, { scale: 1, duration: .35, ease: "back.out(3)", immediateRender: false }, t); }
  }

  /* Franja de éxito con check que se dibuja (dentro de un teléfono o de la escena). */
  function exito(tl, dentro, t, texto = "¡Listo!") {
    const caja = elDe(dentro) || escena(dentro);
    const id = uid("chk");
    const el = nuevo(caja, `<div style="position:absolute;left:30px;right:30px;bottom:40px;height:120px;border-radius:36px;background:#FACC15;color:#0A0E27;font-size:40px;font-weight:900;display:flex;align-items:center;gap:24px;padding:0 34px;z-index:5">
      <svg width="64" height="64" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#0A0E27"/><path id="${id}" d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#FACC15" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>${claves(texto)}</span></div>`);
    tl.fromTo(el, { y: 220, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .45, ease: "back.out(1.7)" }, t);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: .3 }, t + .2);
    return el;
  }

  /* Notificación de vidrio que cae desde arriba con el logo de JDT (rebote elástico). */
  function notificacion(tl, donde, t, { titulo = "Listo", texto = "" , top = 300 } = {}) {
    const el = nuevo(escena(donde), `<div class="k-vidrio" style="position:absolute;left:110px;top:${top}px;width:860px;height:170px;border-radius:46px;display:flex;align-items:center;gap:28px;padding:0 34px;z-index:30;color:#fff">
      <img src="assets/logo.jpeg" style="width:104px;height:104px;border-radius:26px"><div><div style="font-size:42px;font-weight:900">${claves(titulo)}</div>
      <div style="font-size:32px;color:#94A3B8;font-weight:400;margin-top:6px">${claves(texto)}</div></div></div>`);
    const titulos = escena(donde).querySelectorAll(".k-t");                 // el titular de la escena le deja el sitio
    if (titulos.length) tl.to(titulos, { autoAlpha: 0, y: -40, duration: .3, ease: "power2.in" }, t - .15);
    tl.fromTo(el, { y: -260, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .7, ease: "elastic.out(1,.6)" }, t);
    return el;
  }

  /* Buscador de vidrio que escribe una consulta y responde (p. ej. "0 resultados") con sacudida. */
  function buscador(tl, donde, t, consulta, { resultado = "0 resultados", top = 330 } = {}) {
    const caja = escena(donde);
    const barra = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:90px;top:${top}px;width:900px;height:140px;border-radius:70px;padding:0 50px;display:flex;align-items:center;gap:30px;font-size:${Math.max(30, Math.min(48, Math.round(1300 / Math.max(1, consulta.length))))}px;font-weight:700;color:#fff;z-index:20;white-space:nowrap;overflow:hidden">${icono("lupa", 62, C.amarillo, 2.6)}<span></span></div>`);
    const res = nuevo(caja, `<div class="k-vidrio k-oro" style="position:absolute;left:140px;top:${top + 170}px;width:800px;height:110px;border-radius:30px;display:flex;align-items:center;justify-content:center;font-size:44px;font-weight:800;color:#FACC15;z-index:20"><span>${claves(resultado)}</span></div>`);
    tl.fromTo(barra, { y: -220, autoAlpha: 0, scale: .9 }, { y: 0, autoAlpha: 1, scale: 1, duration: .5, ease: "back.out(1.8)" }, t);
    tl.to(barra.querySelector("span"), { text: consulta, duration: Math.min(1.2, .05 * consulta.length + .2), ease: "none" }, t + .3);
    const tr = t + .4 + Math.min(1.2, .05 * consulta.length + .2);
    tl.fromTo(res, { autoAlpha: 0, scale: .6 }, { autoAlpha: 1, scale: 1, duration: .35, ease: "back.out(2.4)" }, tr);
    if (window.CustomWiggle) tl.to(res, { x: 22, duration: .5, ease: "jdtSacude" }, tr + .3);
    return { barra, resultado: res };
  }

  /* Notas adhesivas que vuelan en 3D hacia la cámara (caos, desorden, cosas perdidas). */
  function notas(tl, donde, palabras, t, dur = 2.6) {
    const caja = escena(donde);
    const capa = nuevo(caja, `<div data-layout-allow-overflow style="position:absolute;inset:0;perspective:1200px;z-index:2"></div>`);
    return palabras.map((p, i) => {
      const nota = nuevo(capa, `<div class="k-nota" data-layout-allow-overflow style="background:${["#fff", C.amarillo, C.dorado][i % 3]}">${claves(p)}</div>`);
      const x = (rnd(i + 21) - .5) * 1400, y = (rnd(i + 41) - .5) * 1500 + 120, r = (rnd(i + 61) - .5) * 70, z0 = -1900 + rnd(i + 11) * 1300;
      tl.fromTo(nota, { x, y, z: z0, rotation: r, filter: "blur(10px)", autoAlpha: 0 },
        { z: z0 + 1900 + rnd(i + 3) * 1400, rotation: r + (rnd(i) - .5) * 160, filter: "blur(0px)", autoAlpha: 1, duration: dur, ease: "power1.in" }, t + rnd(i + 8) * .25);
      return nota;
    });
  }

  /* Panel de vidrio con anillo que se llena, barras que crecen y al final núcleo + check + estallido de chispas. */
  function anillo(tl, donde, t, { lleno = 1.9, etiqueta = "En vivo", top = 520 } = {}) {
    const caja = escena(donde), id = uid("arco"), idn = uid("nuc"), idc = uid("chk");
    const panel = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:90px;top:${top}px;width:900px;height:980px;border-radius:60px;padding:60px">
      <div style="font-family:monospace;letter-spacing:.18em;text-transform:uppercase;font-size:26px;color:#94A3B8">${claves(etiqueta)}</div>
      <svg width="560" height="560" viewBox="0 0 560 560" style="position:absolute;left:170px;top:120px">
      <circle cx="280" cy="280" r="220" fill="none" stroke="rgba(255,255,255,.10)" stroke-width="46"/>
      <circle id="${id}" cx="280" cy="280" r="220" fill="none" stroke="#FACC15" stroke-width="46" stroke-linecap="round" transform="rotate(-90 280 280)" style="filter:drop-shadow(0 0 18px rgba(250,204,21,.8))"/>
      <circle id="${idn}" cx="280" cy="280" r="0" fill="#FACC15"/>
      <path id="${idc}" d="M215 285l45 45 90-95" fill="none" stroke="#0A0E27" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <div style="position:absolute;left:110px;right:110px;bottom:70px;height:170px;display:flex;align-items:flex-end;gap:34px">
      ${[70, 100, 85, 125, 110, 160].map((h, i) => `<div class="k-barra" style="flex:1;height:${h}px;border-radius:16px;background:${i === 5 ? C.amarillo : C.borde};transform-origin:50% 100%"></div>`).join("")}</div></div>`);
    tl.fromTo(panel, { rotationX: 28, scale: 1.5, filter: "blur(14px)", autoAlpha: 0, transformPerspective: 1600 }, { rotationX: 6, scale: 1, filter: "blur(0px)", autoAlpha: 1, duration: .7, ease: "expo.out" }, t);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: lleno, ease: "power2.inOut" }, t + .3);
    tl.fromTo(panel.querySelectorAll(".k-barra"), { scaleY: 0 }, { scaleY: 1, duration: .7, stagger: .07, ease: "back.out(2)" }, t + .3);
    const fin = t + .3 + lleno;
    tl.fromTo("#" + idn, { attr: { r: 0 } }, { attr: { r: 150 }, duration: .45, ease: "back.out(2)" }, fin);
    tl.fromTo("#" + idc, { drawSVG: "0%" }, { drawSVG: "100%", duration: .3 }, fin + .2);
    const r = posicion(panel);
    chispas(tl, r.x + 450, r.y + 400, fin);
    destello(tl, fin, .3);
    return { el: panel, fin };
  }

  /* Estallido de chispas doradas y blancas desde (x, y). */
  function chispas(tl, x, y, t, cuantas = 34) {
    const ps = [];
    for (let i = 0; i < cuantas; i++) ps.push(nuevo(raiz(), `<div style="position:absolute;left:${x - 8}px;top:${y - 8}px;width:16px;height:16px;border-radius:50%;background:${i % 3 ? C.amarillo : "#fff"};z-index:35"></div>`));
    gsap.set(ps, { autoAlpha: 0 });
    tl.fromTo(ps, { x: 0, y: 0, autoAlpha: 1, scale: i => .6 + rnd(i) * 1.2 },
      { immediateRender: false, physics2D: { velocity: i => 700 + rnd(i + 3) * 900, angle: i => i * (360 / cuantas) + rnd(i) * 8, gravity: 900 }, autoAlpha: 0, duration: 1.1, ease: "none" }, t);
    return ps;
  }

  /* Píldora carrusel: cambia texto e ícono al ritmo. items = [["Pagos","moneda"], ...]. Devuelve el segundo en que termina. */
  function carrusel(tl, donde, items, t, { paso = .45, top = 1080 } = {}) {
    const pil = nuevo(escena(donde), `<div class="k-pil" style="top:${top}px"><div class="k-ic"></div><span></span></div>`);
    const ic = pil.querySelector(".k-ic"), tx = pil.querySelector("span");
    ic.innerHTML = items.map(([, i], k) => `<div class="k-i${k}" style="position:absolute">${icono(i, 64)}</div>`).join("");
    ic.style.position = "relative"; ic.querySelectorAll("div").forEach(d => { d.style.cssText += ";left:23px;top:23px"; });
    gsap.set(ic.querySelectorAll("div"), { autoAlpha: 0 });
    tl.fromTo(pil, { scale: 0 }, { scale: 1, duration: .4, ease: "back.out(2)" }, t);
    items.forEach(([texto], k) => {
      const at = t + .1 + k * paso;
      tl.set(tx, { text: texto }, at); tl.set(ic.querySelectorAll("div"), { autoAlpha: 0 }, at); tl.set(ic.querySelector(".k-i" + k), { autoAlpha: 1 }, at);
      if (k) tl.fromTo(pil, { scale: 1.08 }, { scale: 1, duration: .3, ease: "back.out(3)", immediateRender: false }, at);
    });
    return { el: pil, fin: t + .1 + items.length * paso };
  }

  /* Sacudida corta (impacto) y destello blanco a pantalla completa. */
  function sacudir(tl, el, t, fuerza = 18) { if (window.CustomWiggle) tl.to(elDe(el), { x: fuerza, y: fuerza * .55, duration: .4, ease: "jdtSacude" }, t); }
  let flash = null;
  function destello(tl, t, fuerza = .5) {
    if (!flash) { flash = nuevo(raiz(), `<div style="position:absolute;inset:0;background:#fff;opacity:0;z-index:45;pointer-events:none"></div>`); }
    tl.fromTo(flash, { opacity: fuerza }, { opacity: 0, duration: .25, immediateRender: false }, t);
  }

  /* Tarjetas de vidrio desenfocadas que flotan detrás (profundidad). */
  function profundidad(tl, donde, t) {
    const caja = escena(donde);
    return [[-120, 700, 340, 420], [820, 560, 360, 300], [-60, 1380, 300, 260], [840, 1300, 330, 380]].map((a, i) => {
      const f = nuevo(caja, `<div class="k-vidrio ${i % 2 ? "k-oro" : ""}" style="position:absolute;left:${a[0]}px;top:${a[1]}px;width:${a[2]}px;height:${a[3]}px;border-radius:40px;filter:blur(7px);z-index:0"></div>`);
      tl.fromTo(f, { autoAlpha: 0, y: 60, rotation: (i % 2 ? 1 : -1) * 6 }, { autoAlpha: .75, y: 0, rotation: (i % 2 ? 1 : -1) * 10, duration: 1.2, ease: "expo.out" }, t + i * .08);
      return f;
    });
  }

  /* Contador que sube (solo con cifras que diga la voz). */
  function contador(tl, donde, t, hasta, { desde = 0, top = 820, tam = 260, sufijo = "", dur = 1.2 } = {}) {
    const el = nuevo(escena(donde), `<div class="k-t" style="top:${top}px;font-size:${tam}px;color:#FACC15">${desde}${sufijo}</div>`);
    const o = { v: desde };
    tl.to(o, { v: hasta, duration: dur, ease: "power2.out", onUpdate: () => { el.textContent = Math.round(o.v).toLocaleString("es-CO") + sufijo; } }, t);
    tl.fromTo(el, { scale: .6, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .45, ease: "back.out(2)" }, t);
    return el;
  }

  window.KIT = { C, rnd, icono, ajustar, ajustarTodo, posicion, fondo, titular, telefono, toca, estado, exito, notificacion, buscador, notas, anillo, chispas, carrusel, sacudir, destello, profundidad, contador, escena, nuevo };
})();
