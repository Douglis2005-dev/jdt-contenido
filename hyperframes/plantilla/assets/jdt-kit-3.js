/* KIT de JDT, tanda 2 (McDonald's pop-art + Claude dark-tech). Se suma a window.KIT después de jdt-kit-2.js.
   Todo determinista y en la línea de tiempo `tl`. Solo colores de la marca. */
(() => {
  const K = window.KIT, C = K.C, rnd = K.rnd, escena = K.escena, icono = K.icono, posicion = K.posicion;
  const nuevo = (p, h, c) => { const e = K.nuevo(p, h, c); if (e.style) e.style.boxSizing = "border-box"; return e; };
  const raiz = () => document.querySelector('[data-composition-id="main"]');
  const elDe = x => (typeof x === "string" ? document.querySelector(x) : x);
  const aTexto = s => s == null ? "" : typeof s === "object" ? String(s.texto ?? s.text ?? s.titulo ?? s.label ?? s.nombre ?? Object.values(s).find(v => typeof v === "string") ?? "") : String(s);   // un objeto ya no sale como «[object Object]»
  const claves = s => aTexto(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])).replace(/\*([^*]+)\*/g, '<span style="color:' + C.amarillo + '">$1</span>');
  let n = 0; const uid = p => p + "-k3-" + (++n);
  const durEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].duracion : def; };
  const iniEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].inicio : def; };

  const css = document.createElement("style");
  css.textContent = `
  .k3-pop{border:6px solid #0A0E27;box-shadow:0 16px 0 #0A0E27}
  .k3-mono{font-family:"SFMono-Regular",Menlo,Consolas,monospace}
  .k3-eco{position:absolute;left:-200px;white-space:nowrap;font-weight:900;color:transparent;-webkit-text-stroke:2px rgba(255,255,255,.22);letter-spacing:-.03em}`;
  document.head.appendChild(css);

  /* ---------- piezas comunes ---------- */
  /* Aro de texto: banda circular con una palabra que se repite alrededor. */
  function aro(caja, cx, cy, r, palabra, { banda = 90, fondoBanda = C.amarillo, colorTexto = C.fondo, tam = 46, z = 3 } = {}) {
    const lado = 2 * r + banda + 20, id = uid("aro"), o = lado / 2;
    const largo = 2 * Math.PI * r, unidad = (palabra.length * .66 + 1.6) * tam, k = Math.max(2, Math.floor(largo / unidad));
    const texto = Array.from({ length: k }, () => palabra).join("  •  ") + "  •  ";
    const el = nuevo(caja, `<svg width="${lado}" height="${lado}" viewBox="0 0 ${lado} ${lado}" style="position:absolute;left:${cx - o}px;top:${cy - o}px;overflow:visible;z-index:${z}">
      <circle cx="${o}" cy="${o}" r="${r}" fill="none" stroke="${fondoBanda}" stroke-width="${banda}"/>${banda > 20 ? `<circle cx="${o}" cy="${o}" r="${r + banda / 2}" fill="none" stroke="#0A0E27" stroke-width="6"/><circle cx="${o}" cy="${o}" r="${r - banda / 2}" fill="none" stroke="#0A0E27" stroke-width="6"/>` : ""}
      <path id="${id}" d="M${o - r},${o} a${r},${r} 0 1,1 ${2 * r},0 a${r},${r} 0 1,1 ${-2 * r},0" fill="none"/>
      <text font-family="Montserrat,sans-serif" font-weight="900" font-size="${tam}" fill="${colorTexto}" dominant-baseline="central" letter-spacing="2"><textPath href="#${id}" textLength="${(largo * .995).toFixed(0)}" lengthAdjust="spacing">${texto}</textPath></text></svg>`);
    return el;
  }

  /* Mano de caricatura (contorno grueso) que llega, toca `objetivo` y se va. Devuelve el segundo del toque. */
  function mano(tl, objetivo, t, { llegada = .6, desde = [900, 2100], z = 40 } = {}) {
    objetivo = elDe(objetivo);
    const r = K.enCuadro(objetivo), cx0 = /translateX\(-50%\)/.test(objetivo.getAttribute("style") || "") ? r.w / 2 : 0, x = r.x - cx0 + r.w * .5, y = r.y + r.h * .5;
    const m = nuevo(raiz(), K.CURSOR.mano(240)); m.style.zIndex = z;
    const tx = x - 87.5, ty = y - 52.5;                                    // punta del dedo
    gsap.set(m, { x: desde[0], y: desde[1], autoAlpha: 0, rotation: -14, transformOrigin: "87.5px 52.5px" });
    const toque = t + llegada;
    tl.set(m, { autoAlpha: 1 }, t);
    tl.to(m, { x: tx, y: ty + 40, rotation: 0, duration: llegada - .12, ease: "back.out(1.4)" }, t);
    tl.to(m, { y: ty, scaleY: .9, duration: .1, ease: "power2.in" }, toque - .1);
    tl.to(m, { y: ty + 40, scaleY: 1, duration: .16, ease: "back.out(3)" }, toque);
    tl.to(objetivo, { scale: .92, duration: .08, yoyo: true, repeat: 1 }, toque - .04);
    const onda = nuevo(raiz(), `<div style="position:absolute;left:${x - 30}px;top:${y - 30}px;width:60px;height:60px;border-radius:50%;border:10px solid #FFFFFF;z-index:${z - 1}"></div>`);
    gsap.set(onda, { autoAlpha: 0 });
    tl.fromTo(onda, { scale: 1, autoAlpha: 1 }, { scale: 6, autoAlpha: 0, duration: .5, ease: "expo.out", immediateRender: false }, toque);
    tl.to(m, { x: desde[0], y: desde[1], autoAlpha: 0, duration: .45, ease: "power3.in" }, toque + .5);
    return toque;
  }

  /* ---------- McDonald's (pop-art plano, contorno grueso) ---------- */

  /* Rayos psicodélicos vivos detrás de la escena: salen del centro, se curvan en remolino, respiran y giran
     con velocidad que acelera y frena (nada de giro mecánico). tono "oro" (amarillo) u "oscuro". */
  function rayos(tl, donde, t, { tono = "oscuro", cuantos = 22, cx = 540, cy = 960, fuerza = 1 } = {}) {
    const caja = escena(donde), d = Math.max(1, durEsc(donde, 4) - (t - iniEsc(donde, t)));
    const cv = nuevo(caja, `<canvas width="1080" height="1920" style="position:absolute;left:0;top:0;z-index:0"></canvas>`);
    caja.prepend(cv);                                                         // siempre detrás de todo lo de la escena
    const g = cv.getContext("2d"), reloj = { s: 0 }, Rmax = 1500, PASOS = 14;
    const [ca, cb, luz] = tono === "oro" ? [C.amarillo, C.dorado, "255,255,255"] : ["#131A3A", "#0D1230", "250,204,21"];
    const sal = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 4);           // expo-ish out
    const dibujar = () => {
      const s = reloj.s;
      g.fillStyle = cb; g.fillRect(0, 0, 1080, 1920);
      const giro = s * .42 * fuerza + .22 * Math.sin(s * 1.6) + .35 * (1 - sal(s / .9)) * -1;   // acelera, frena y se mece
      const remolino = (.55 + .35 * Math.sin(s * 1.1)) * fuerza;                                 // curvatura que respira
      const pulso = 1 + .04 * Math.sin(s * 5.2) + .1 * Math.max(0, 1 - Math.abs(s - .55) * 4);  // golpe al entrar y latido
      const bordes = Array.from({ length: cuantos + 1 }, (_, k) => k / cuantos * Math.PI * 2 + .07 * Math.sin(s * 2.1 + k * 1.7));
      g.fillStyle = ca;
      for (let i = 0; i < cuantos; i += 2) {
        const R = Rmax * sal((s - i * .012) / .7) * pulso;
        if (R < 2) continue;
        g.beginPath(); g.moveTo(cx, cy);
        for (let k = 1; k <= PASOS; k++) { const r = R * k / PASOS, a = bordes[i] + giro + remolino * Math.pow(r / Rmax, 1.25); g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); }
        for (let k = PASOS; k >= 1; k--) { const r = R * k / PASOS, a = bordes[i + 1] + giro + remolino * Math.pow(r / Rmax, 1.25); g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); }
        g.closePath(); g.fill();
      }
      const brillo = .22 + .1 * Math.sin(s * 3.1);
      const gr = g.createRadialGradient(cx, cy, 0, cx, cy, 620); gr.addColorStop(0, "rgba(" + luz + "," + brillo.toFixed(2) + ")"); gr.addColorStop(1, "rgba(" + luz + ",0)");
      g.fillStyle = gr; g.fillRect(0, 0, 1080, 1920);
      const vi = g.createRadialGradient(cx, cy, 500, cx, cy, 1400); vi.addColorStop(0, "rgba(10,14,39,0)"); vi.addColorStop(1, "rgba(10,14,39,.55)");
      g.fillStyle = vi; g.fillRect(0, 0, 1080, 1920);
    };
    dibujar();
    tl.fromTo(cv, { autoAlpha: 0 }, { autoAlpha: 1, duration: .15 }, t);
    tl.to(reloj, { s: d, duration: d, ease: "none", onUpdate: dibujar }, t);
    return cv;
  }

  /* Diana: aros con una palabra (p. ej. "TOCA"); la mano toca el centro y todo cambia a `despues` (p. ej. "LISTO"). */
  function diana(tl, donde, t, { palabra = "TOCA", despues = "LISTO", ic = "telefono", cy = 1000, toque = 1.2 } = {}) {
    const caja = escena(donde), radios = [175, 285, 395, 505].filter(r => r < 530);
    const aros = radios.map((r, i) => aro(caja, 540, cy, r, palabra, { banda: 92, fondoBanda: i % 2 ? "#131A3A" : C.amarillo, colorTexto: i % 2 ? C.amarillo : C.fondo, tam: 44, z: 2 + (4 - i) }));
    const centro = nuevo(caja, `<div class="k3-pop" style="position:absolute;left:420px;top:${cy - 120}px;width:240px;height:240px;border-radius:50%;background:#FFFFFF;display:flex;align-items:center;justify-content:center;z-index:8"><div class="k3-a" style="position:absolute">${icono(ic, 120, C.fondo, 2.6)}</div><div class="k3-b" style="position:absolute;opacity:0">${icono("check", 130, C.fondo, 3)}</div></div>`);
    aros.forEach((a, i) => {
      tl.fromTo(a, { scale: 0, rotation: -90 }, { scale: 1, rotation: 0, duration: .6, ease: "back.out(1.6)" }, t + i * .07);
      tl.to(a, { rotation: (i % 2 ? -1 : 1) * 120, duration: 4, ease: "none" }, t + .6);
    });
    tl.fromTo(centro, { scale: 0 }, { scale: 1, duration: .45, ease: "back.out(2.6)" }, t + .3);
    const tq = mano(tl, centro, t + toque - .6);
    aros.forEach((a, i) => {
      tl.set(a.querySelector("textPath"), { text: a.querySelector("textPath").textContent.split(palabra).join(despues) }, tq);
      tl.set(a.querySelector("circle"), { attr: { stroke: i % 2 ? C.amarillo : "#131A3A" } }, tq);
      tl.set(a.querySelector("text"), { attr: { fill: i % 2 ? C.fondo : C.amarillo } }, tq);
    });
    tl.set(centro, { background: C.amarillo }, tq);
    aros.forEach((a, i) => tl.fromTo(a, { scale: 1.14 }, { scale: 1, duration: .7, ease: "elastic.out(1,.45)", immediateRender: false }, tq + i * .04));
    tl.set(centro.querySelector(".k3-a"), { autoAlpha: 0 }, tq); tl.fromTo(centro.querySelector(".k3-b"), { autoAlpha: 1, scale: .3 }, { scale: 1, duration: .35, ease: "back.out(3)", immediateRender: false }, tq);
    K.destello(tl, tq, .35);
    return { centro, aros, toque: tq };
  }

  /* Túnel tipográfico: aros con la frase que giran en sentidos opuestos mientras la cámara entra. */
  function tunel(tl, donde, t, frase = "A DOMICILIO", { ic = "carrito", dur = null, cy = 980 } = {}) {
    const caja = escena(donde), d = dur || Math.max(1.5, durEsc(donde, 3.5) - (t - iniEsc(donde, t)) - .3);
    const grupo = nuevo(caja, `<div style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:2"></div>`);
    const aros = [150, 255, 360, 465, 570, 675].map((r, i) => aro(grupo, 540, cy, r, frase, { banda: 86, fondoBanda: i % 2 ? "#FFFFFF" : C.amarillo, colorTexto: C.fondo, tam: 40, z: 10 - i }));
    const nucleo = nuevo(grupo, `<div class="k3-pop" style="position:absolute;left:440px;top:${cy - 100}px;width:200px;height:200px;border-radius:50%;background:#0A0E27;border-color:#FACC15;display:flex;align-items:center;justify-content:center;z-index:12">${icono(ic, 100, C.amarillo, 2.4)}</div>`);
    aros.forEach((a, i) => {
      tl.fromTo(a, { scale: .1, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .5, ease: "expo.out" }, t + i * .05);
      tl.to(a, { rotation: (i % 2 ? -1 : 1) * 160, duration: d, ease: "none" }, t);
    });
    tl.fromTo(nucleo, { scale: 0 }, { scale: 1, duration: .5, ease: "back.out(2.4)" }, t + .2);
    tl.fromTo(grupo, { scale: .8 }, { scale: 1.6, duration: d, ease: "power1.in", transformOrigin: "540px " + cy + "px" }, t);
    return { el: grupo, nucleo };
  }

  /* Íconos que caen uno a uno dentro de una bolsa/caja con el logo (pedido armado). items = ["moneda","documento",...]. */
  function caen(tl, donde, t, items, { cy = 1250, paso = .4, etiqueta = "" } = {}) {
    const caja = escena(donde), k = Math.min(5, items.length);
    const fondoBolsa = nuevo(caja, `<div class="k3-pop" style="position:absolute;left:300px;top:${cy - 120}px;width:480px;height:80px;border-radius:20px;background:#EAB308;z-index:3"></div>`);
    const bolsa = nuevo(caja, `<div class="k3-pop" style="position:absolute;left:280px;top:${cy - 60}px;width:520px;height:460px;border-radius:24px 24px 60px 60px;background:#FACC15;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;z-index:6">
      <img src="assets/logo.jpeg" style="width:170px;height:170px;border-radius:50%;border:6px solid #0A0E27">${etiqueta ? `<div style="font-size:48px;font-weight:900;color:#0A0E27">${claves(etiqueta)}</div>` : ""}</div>`);
    tl.fromTo([fondoBolsa, bolsa], { y: 700 }, { y: 0, duration: .6, ease: "back.out(1.5)" }, t);
    const fichas = items.slice(0, k).map((ic, i) => {
      const x = 540 + (i - (k - 1) / 2) * 190;
      const f = nuevo(caja, `<div class="k3-pop" style="position:absolute;left:${x - 85}px;top:540px;width:170px;height:170px;border-radius:50%;background:#FFFFFF;display:flex;align-items:center;justify-content:center;z-index:4">${icono(ic, 90, C.fondo, 2.6)}</div>`);
      tl.fromTo(f, { scale: 0, rotation: -30 }, { scale: 1, rotation: 0, duration: .4, ease: "back.out(2.4)" }, t + .2 + i * .08);
      const at = t + .9 + i * paso;
      tl.to(f, { x: 540 - x, y: cy - 540 - 160, scale: .8, rotation: (i % 2 ? 1 : -1) * 25, duration: .35, ease: "power2.in" }, at);
      tl.to(f, { y: cy - 540 + 40, autoAlpha: 0, duration: .15, ease: "none" }, at + .35);
      tl.to(bolsa, { scaleY: .9, scaleX: 1.06, duration: .08, yoyo: true, repeat: 1, transformOrigin: "50% 100%" }, at + .35);
      return f;
    });
    return { bolsa, fichas, fin: t + .9 + k * paso + .3 };
  }

  /* Repartidor en moto que cruza en diagonal por una carretera, con la caja de JDT y líneas de velocidad. */
  function repartidor(tl, donde, t, { texto = "A *DOMICILIO*", dur = 2.2, top = 1180 } = {}) {
    const caja = escena(donde);
    const via = nuevo(caja, `<div style="position:absolute;left:-400px;top:${top + 40}px;width:1900px;height:260px;background:#FFFFFF;border-top:18px solid #FACC15;border-bottom:18px solid #FACC15;transform:rotate(-18deg);z-index:1"><div style="position:absolute;left:0;right:0;top:110px;height:12px;background:repeating-linear-gradient(90deg,#0A0E27 0 80px,transparent 80px 150px)"></div></div>`);
    const moto = nuevo(caja, `<svg width="560" height="440" viewBox="0 0 300 236" style="position:absolute;left:0;top:${top - 200}px;z-index:4;overflow:visible">
      <g stroke="#0A0E27" stroke-width="7" stroke-linejoin="round" stroke-linecap="round">
      <path d="M-60 150h70M-90 120h80M-40 180h60" stroke="#FACC15" stroke-width="10" class="k3-vel"/>
      <rect x="14" y="44" width="112" height="96" rx="12" fill="#EAB308"/>
      <path d="M40 170 L210 170 L250 110 L215 100 L190 140 L70 140 Z" fill="#FACC15"/>
      <path d="M190 140 L230 70 L262 64" fill="none"/>
      <circle cx="168" cy="40" r="26" fill="#FFFFFF"/><path d="M150 30 q18 -26 40 -4" fill="#2A3460"/>
      <path d="M160 66 L140 140 M162 82 L222 74" fill="none"/>
      <circle cx="70" cy="190" r="36" fill="#0A0E27"/><circle cx="70" cy="190" r="12" fill="#FFFFFF"/>
      <circle cx="236" cy="190" r="36" fill="#0A0E27"/><circle cx="236" cy="190" r="12" fill="#FFFFFF"/></g>
      <image href="assets/logo.jpeg" x="38" y="60" width="64" height="64"/></svg>`);
    const txt = nuevo(caja, `<div class="k-t" style="top:${top - 640}px;font-size:130px;line-height:1;transform:rotate(-8deg)">${claves(texto)}</div>`);
    K.ajustar(txt, 920);
    tl.fromTo(via, { clipPath: "inset(0% 100% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: .5, ease: "expo.out" }, t);
    tl.fromTo(moto, { x: -620, y: 360, rotation: -18 }, { x: 1150, y: -220, rotation: -18, duration: dur, ease: "power1.inOut" }, t + .2);
    tl.fromTo(moto, { scaleY: 1 }, { scaleY: .96, duration: .12, yoyo: true, repeat: Math.floor(dur / .24) * 2 - 1, transformOrigin: "50% 100%" }, t + .2);
    tl.fromTo(moto.querySelectorAll(".k3-vel"), { drawSVG: "100% 100%" }, { drawSVG: "0% 100%", duration: .3, stagger: .05 }, t + .3);
    const sp = SplitText.create(txt, { type: "chars" });
    tl.fromTo(sp.chars, { scale: 0, rotation: () => 0 }, { scale: 1, duration: .4, stagger: .04, ease: "back.out(3)" }, t + .5);
    return { moto, texto: txt, fin: t + .2 + dur };
  }

  /* Botón grande estilo pop (sombra sólida) que la mano presiona. Devuelve {el, toque}. */
  function boton(tl, donde, t, texto = "DESCÁRGALA", { top = 1100, ic = "rayo", toque = 1.1 } = {}) {
    const caja = escena(donde);
    const b = nuevo(caja, `<div class="k3-pop" style="position:absolute;left:540px;top:${top}px;transform:translateX(-50%);height:190px;padding:0 70px 0 40px;border-radius:95px;background:#FACC15;display:flex;align-items:center;gap:30px;font-size:76px;font-weight:900;color:#0A0E27;white-space:nowrap;z-index:6">
      <div style="width:120px;height:120px;border-radius:50%;background:#0A0E27;display:flex;align-items:center;justify-content:center">${icono(ic, 70, C.amarillo, 2.6)}</div><span>${claves(texto)}</span></div>`);
    K.ajustar(b, 960);
    tl.fromTo(b, { scale: 0, rotation: -8 }, { scale: 1, rotation: 0, duration: .5, ease: "back.out(2.4)" }, t);
    tl.to(b, { scale: 1.05, duration: .25, yoyo: true, repeat: 1, ease: "sine.inOut" }, t + .5);
    const tq = mano(tl, b, t + toque - .6);
    tl.to(b, { y: 14, boxShadow: "0 2px 0 #0A0E27", duration: .06 }, tq - .03);
    tl.to(b, { y: 0, boxShadow: "0 16px 0 #0A0E27", duration: .2, ease: "back.out(3)" }, tq + .08);
    K.chispas(tl, 540, top + 95, tq);
    return { el: b, toque: tq };
  }

  /* ---------- Claude (dark-tech premium) ---------- */

  /* Vórtice: un punto se abre en un remolino de estelas y colapsa al centro con destello. */
  function vortice(tl, donde, t, { dur = 2, cy = 960, cuantas = 620 } = {}) {
    const caja = escena(donde), cv = nuevo(caja, `<canvas width="1080" height="1920" style="position:absolute;left:0;top:0;z-index:2"></canvas>`);
    const g = cv.getContext("2d"), reloj = { s: 0 };
    const ps = Array.from({ length: cuantas }, (_, i) => [rnd(i + 3) * Math.PI * 2, 120 + rnd(i + 9) * 520, .6 + rnd(i + 21) * 1.4, i % 5 ? "255,255,255" : "250,204,21"]);
    const dibujar = () => {
      const s = reloj.s, f = Math.min(1, s / dur), e = Math.sin(f * Math.PI), giro = s * 2.6 + f * f * 4;
      g.clearRect(0, 0, 1080, 1920); g.lineCap = "round";
      ps.forEach(([a0, R0, v, c], i) => {
        const r = R0 * e * (1 - .25 * Math.sin(f * Math.PI * 2)), a = a0 + giro * (1.6 - R0 / 700) + R0 / 140, largo = .25 + .5 * (1 - R0 / 700);
        g.strokeStyle = "rgba(" + c + "," + ((.2 + .75 * e) * (.5 + .5 * (1 - R0 / 700))).toFixed(2) + ")"; g.lineWidth = 1.5 + v * 1.8;
        g.save(); g.translate(540, cy); g.scale(1, .82); g.beginPath(); g.arc(0, 0, Math.max(1, r), a, a + largo); g.restore(); g.stroke();
      });
      const nuc = Math.max(0, 1 - Math.abs(s - dur) * 4) * 60 + (s < .3 ? (1 - s / .3) * 30 : 0) + 8;
      const gr = g.createRadialGradient(540, cy, 0, 540, cy, nuc * 3); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(.3, "rgba(250,204,21,.6)"); gr.addColorStop(1, "rgba(250,204,21,0)");
      g.fillStyle = gr; g.fillRect(540 - nuc * 3, cy - nuc * 3, nuc * 6, nuc * 6);
    };
    dibujar();
    tl.to(reloj, { s: dur + .3, duration: dur + .3, ease: "none", onUpdate: dibujar }, t);
    K.destello(tl, t + dur, .6);
    return { el: cv, fin: t + dur };
  }

  /* Eco tipográfico: la palabra repetida en contorno llena la pantalla y la del centro se enciende con destello. */
  function eco(tl, donde, t, palabra = "Construye.", { cy = 960, tam = 150 } = {}) {
    const caja = escena(donde), filas = [];
    for (let i = -5; i <= 5; i++) {
      if (i === 0) continue;
      const f = nuevo(caja, `<div class="k3-eco" style="top:${cy + i * tam * 1.05 - tam / 2}px;font-size:${tam}px;z-index:1">${Array.from({ length: 4 }, () => palabra).join(" ")}</div>`);
      tl.fromTo(f, { x: (i % 2 ? -1 : 1) * 160, autoAlpha: 0 }, { x: (i % 2 ? 1 : -1) * 60, autoAlpha: 1, duration: 2.6, ease: "power1.out" }, t + Math.abs(i) * .04);
      filas.push(f);
    }
    const c = nuevo(caja, `<div class="k-t" style="top:${cy - tam * .6}px;font-size:${tam}px;z-index:3">${claves(palabra)}</div>`);
    K.ajustar(c, 920);
    tl.fromTo(c, { autoAlpha: 0, scale: 1.4, filter: "blur(20px)" }, { autoAlpha: 1, scale: 1, filter: "blur(0px)", duration: .5, ease: "expo.out" }, t + .4);
    tl.to(c, { color: C.amarillo, textShadow: "0 0 60px rgba(250,204,21,.8)", duration: .2 }, t + .9);
    K.destello(tl, t + .9, .3);
    return { el: c, filas };
  }

  /* Barra de chat que escribe un pedido y debajo una tarjeta-plan con subtareas que se marcan. */
  function tareas(tl, donde, t, pedido, titulo, items, { top = 520, paso = .4, estilo } = {}) {
    const caja = escena(donde), k = Math.min(5, items.length);
    const barra = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:80px;top:${top}px;box-sizing:border-box;width:920px;height:130px;border-radius:65px;display:flex;align-items:center;gap:24px;padding:0 20px 0 48px;color:#fff;font-size:${Math.max(30, Math.min(44, Math.round(1200 / Math.max(1, pedido.length))))}px;font-weight:600;z-index:5;white-space:nowrap;overflow:hidden">
      <span style="flex:1"></span><div class="k3-env" style="width:92px;height:92px;border-radius:50%;background:#FACC15;display:flex;align-items:center;justify-content:center;flex:none"><svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#0A0E27" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></div></div>`);
    const tarjeta = nuevo(caja, `<div class="${estilo === "solido" ? "k2-solido" : "k-vidrio"}" style="position:absolute;left:80px;top:${top + 180}px;box-sizing:border-box;width:920px;padding:50px 54px;border-radius:50px;color:#fff;z-index:4">
      <div class="k3-mono" style="font-size:24px;color:#94A3B8;letter-spacing:.12em;text-transform:uppercase">Plan</div><div style="font-size:52px;font-weight:900;margin:8px 0 26px">${claves(titulo)}</div>
      ${items.slice(0, k).map((it, i) => `<div class="k3-it" style="display:flex;align-items:center;gap:26px;padding:20px 0;border-top:2px solid rgba(255,255,255,.1);font-size:40px;font-weight:600"><svg width="58" height="58" viewBox="0 0 24 24" style="flex:none"><rect class="k3-cb" x="2" y="2" width="20" height="20" rx="6" fill="none" stroke="#2A3460" stroke-width="2.4"/><path class="k3-ck" d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#0A0E27" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg><span>${claves(it)}</span></div>`).join("")}</div>`);
    const s = barra.querySelector("span"), dEsc = Math.min(1.3, .045 * pedido.length + .2);
    tl.fromTo(barra, { y: 60, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .45, ease: "expo.out" }, t);
    tl.to(s, { text: pedido, duration: dEsc, ease: "none" }, t + .3);
    const env = barra.querySelector(".k3-env"), te = t + .4 + dEsc;
    tl.to(env, { scale: .85, duration: .08, yoyo: true, repeat: 1 }, te);
    const pe = posicion(env), ola = nuevo(caja, `<div style="position:absolute;left:${pe.x + pe.w / 2 - 50}px;top:${pe.y + pe.h / 2 - 50}px;width:100px;height:100px;border-radius:50%;background:#FACC15;z-index:7"></div>`);
    gsap.set(ola, { autoAlpha: 0 });
    tl.fromTo(ola, { scale: 0, autoAlpha: .9 }, { scale: 26, autoAlpha: 0, duration: .55, ease: "power2.out", immediateRender: false }, te + .05);
    tl.fromTo(tarjeta, { y: 80, autoAlpha: 0, clipPath: "inset(0% 0% 100% 0% round 50px)" }, { y: 0, autoAlpha: 1, clipPath: "inset(0% 0% 0% 0% round 50px)", duration: .6, ease: "expo.out" }, te + .15);
    const filas = tarjeta.querySelectorAll(".k3-it");
    tl.fromTo(filas, { x: 40, autoAlpha: 0 }, { x: 0, autoAlpha: 1, duration: .35, stagger: .06, ease: "expo.out" }, te + .35);
    filas.forEach((f, i) => {
      const at = te + .8 + i * paso;
      tl.to(f.querySelector(".k3-cb"), { attr: { fill: C.amarillo, stroke: C.amarillo }, duration: .12 }, at);
      tl.fromTo(f.querySelector(".k3-ck"), { drawSVG: "0%" }, { drawSVG: "100%", duration: .2 }, at + .05);
    });
    gsap.set(tarjeta.querySelectorAll(".k3-ck"), { drawSVG: "0%" });
    return { barra, tarjeta, fin: te + .8 + k * paso };
  }

  /* Tarjeta "manos a la obra": barra de progreso que avanza y tacha tareas. */
  function progreso(tl, donde, t, titulo, items, { top = 620, dur = 2, estilo, entrada: ent } = {}) {
    const caja = escena(donde), k = Math.min(5, items.length);
    const card = nuevo(caja, `<div class="${estilo === "contorno" ? "k2-contorno" : "k-vidrio"}" style="position:absolute;left:80px;top:${top}px;box-sizing:border-box;width:920px;padding:54px;border-radius:50px;color:#fff;z-index:4">
      <div style="display:flex;justify-content:space-between;align-items:baseline"><div style="font-size:54px;font-weight:900">${claves(titulo)}</div><div class="k3-pct k3-mono" style="font-size:36px;color:#FACC15;font-weight:700">0%</div></div>
      <div style="height:20px;border-radius:10px;background:#2A3460;margin:26px 0 20px;overflow:hidden"><div class="k3-bar" style="height:100%;background:linear-gradient(90deg,#EAB308,#FACC15);transform-origin:0 50%;transform:scaleX(0)"></div></div>
      ${items.slice(0, k).map(it => `<div class="k3-pt" style="position:relative;display:inline-block;font-size:40px;font-weight:600;margin:16px 0;padding-left:46px"><span style="position:absolute;left:0;top:14px;width:22px;height:22px;border-radius:50%;border:4px solid #FACC15"></span>${claves(it)}<i style="position:absolute;left:40px;right:-6px;top:52%;height:5px;background:#FACC15;transform-origin:0 50%;transform:scaleX(0)"></i></div><br>`).join("")}</div>`);
    if (K.entrada) K.entrada(tl, card, t, ent || "zoom"); else tl.fromTo(card, { autoAlpha: 0 }, { autoAlpha: 1, duration: .4 }, t);
    const pct = card.querySelector(".k3-pct"), o = { v: 0 }, t0 = t + .5;
    tl.to(card.querySelector(".k3-bar"), { scaleX: 1, duration: dur, ease: "power1.inOut" }, t0);
    tl.to(o, { v: 100, duration: dur, ease: "power1.inOut", onUpdate: () => { pct.textContent = Math.round(o.v) + "%"; } }, t0);
    card.querySelectorAll(".k3-pt").forEach((p, i) => {
      const at = t0 + (i + .7) * dur / k;
      tl.to(p.querySelector("i"), { scaleX: 1, duration: .25, ease: "power2.out" }, at);
      tl.to(p, { color: C.gris, duration: .25 }, at);
      tl.to(p.querySelector("span"), { background: C.amarillo, duration: .15 }, at);
    });
    return { el: card, fin: t0 + dur };
  }

  /* Terminal que escribe un comando y suelta logs en vivo; termina con un contador de pruebas. */
  function terminal(tl, donde, t, comando, logs, { top = 620, pruebas = 32, paso = .28 } = {}) {
    // Lia a veces pasa los logs como texto («a | b») o un solo objeto: antes «logs.slice is not a function» tumbaba el Reel entero.
    logs = Array.isArray(logs) ? logs : logs == null ? [] : typeof logs === "string" ? logs.split(/\n|\|/).map(x => x.trim()).filter(Boolean) : [logs];
    comando = aTexto(comando);
    const caja = escena(donde), k = Math.min(6, logs.length);
    const w = nuevo(caja, `<div class="k2-solido" style="position:absolute;left:70px;top:${top}px;width:940px;border-radius:40px;overflow:hidden;z-index:4;box-shadow:0 60px 140px rgba(0,0,0,.6)">
      <div style="height:80px;background:#131A3A;display:flex;align-items:center;gap:14px;padding:0 34px;border-bottom:2px solid #2A3460"><i style="width:22px;height:22px;border-radius:50%;background:#FACC15"></i><i style="width:22px;height:22px;border-radius:50%;background:#EAB308"></i><i style="width:22px;height:22px;border-radius:50%;background:#2A3460"></i>
      <img src="assets/logo.jpeg" style="margin-left:auto;width:48px;height:48px;border-radius:12px"></div>
      <div class="k3-mono" style="padding:40px 44px 46px;font-size:34px;line-height:1.55;color:#FFFFFF">
      <div><span style="color:#FACC15">&gt;</span> <span class="k3-cmd"></span><span class="k3-car" style="display:inline-block;width:18px;height:38px;background:#FACC15;vertical-align:-6px;margin-left:4px"></span></div>
      ${logs.slice(0, k).map(l => `<div class="k3-log" style="color:#94A3B8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis"><span style="color:#FACC15">✓</span> ${claves(l)}</div>`).join("")}
      ${pruebas ? `<div class="k3-pr" style="margin-top:14px;color:#FFFFFF;font-weight:700">pruebas <span style="color:#FACC15">0/${pruebas}</span></div>` : ""}</div></div>`);
    tl.fromTo(w, { y: 120, autoAlpha: 0, rotationX: 18, transformPerspective: 1600 }, { y: 0, autoAlpha: 1, rotationX: 0, duration: .6, ease: "expo.out" }, t);
    const dC = Math.min(1.2, .05 * comando.length + .2);
    tl.to(w.querySelector(".k3-cmd"), { text: comando, duration: dC, ease: "none" }, t + .4);
    const t1 = t + .5 + dC, ls = w.querySelectorAll(".k3-log");
    gsap.set(ls, { autoAlpha: 0 });
    ls.forEach((l, i) => tl.fromTo(l, { autoAlpha: 0, x: -20 }, { autoAlpha: 1, x: 0, duration: .15, immediateRender: false }, t1 + i * paso));
    const pr = w.querySelector(".k3-pr");
    if (pr) {
      gsap.set(pr, { autoAlpha: 0 });
      const o = { v: 0 }, sp = pr.querySelector("span"), tp = t1 + k * paso;
      tl.fromTo(pr, { autoAlpha: 0 }, { autoAlpha: 1, duration: .15, immediateRender: false }, tp);
      tl.to(o, { v: pruebas, duration: .8, ease: "power2.out", onUpdate: () => { sp.textContent = Math.round(o.v) + "/" + pruebas; } }, tp);
    }
    return { el: w, fin: t1 + k * paso + .9 };
  }

  /* Órbitas de palabras: anillos finos con verbos que giran alrededor del logo que brilla. anillos = [["imagina","diseña"], ["construye","prueba"]]. */
  function orbitas(tl, donde, t, anillos, { cy = 980, dur = null } = {}) {
    const caja = escena(donde), d = dur || Math.max(1.5, durEsc(donde, 3.5) - (t - iniEsc(donde, t)) - .2);
    // Tolera lo que a veces manda Lia: ["imagina","diseña"] (sin anillos) o un anillo como texto suelto.
    const lista = Array.isArray(anillos) ? anillos : [String(anillos || "")];
    const norm = lista.every(x => !Array.isArray(x)) && lista.length > 1 && lista.every(x => typeof x === "string")
      ? lista.reduce((acc, x, k) => (k % 2 ? acc[acc.length - 1].push(x) : acc.push([x]), acc), [])
      : lista.map(x => (Array.isArray(x) ? x : [String(x)]));
    const aros = norm.slice(0, 4).map((pal, i) => {
      const r = 220 + i * 110, el = aro(caja, 540, cy, r, pal.join("  ·  "), { banda: 2, fondoBanda: "rgba(255,255,255,.18)", colorTexto: i % 2 ? C.gris : C.blanco, tam: 34 - i * 2, z: 3 });
      el.querySelector("text").setAttribute("dy", "-26");
      tl.fromTo(el, { scale: .6, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .7, ease: "expo.out" }, t + i * .08);
      tl.to(el, { rotation: (i % 2 ? -1 : 1) * (70 - i * 10), duration: d, ease: "none" }, t);
      return el;
    });
    const logo = nuevo(caja, `<div style="position:absolute;left:440px;top:${cy - 100}px;width:200px;height:200px;border-radius:50%;overflow:hidden;border:5px solid #FACC15;box-shadow:0 0 80px 20px rgba(250,204,21,.45);z-index:5"><img src="assets/logo.jpeg" style="width:100%;height:100%"></div>`);
    tl.fromTo(logo, { scale: 0, rotation: -180 }, { scale: 1, rotation: 0, duration: .7, ease: "back.out(1.8)" }, t + .1);
    tl.to(logo, { boxShadow: "0 0 140px 40px rgba(250,204,21,.6)", duration: .8, yoyo: true, repeat: 1, ease: "sine.inOut" }, t + .8);
    return { aros, logo };
  }

  /* Píldora sobre matriz de puntos que luego se deshace en partículas. */
  function pildora(tl, donde, t, texto = "a cualquier *escala*", { cy = 960, suelta = 1.6 } = {}) {
    const caja = escena(donde);
    const matriz = nuevo(caja, `<div style="position:absolute;left:60px;top:${cy - 520}px;width:960px;height:1040px;border-radius:60px;background-image:radial-gradient(rgba(255,255,255,.22) 3px,transparent 3.5px);background-size:48px 48px;z-index:1"></div>`);
    const p = nuevo(caja, `<div style="position:absolute;left:540px;top:${cy - 85}px;transform:translateX(-50%);height:170px;padding:0 70px;border-radius:85px;background:#FACC15;color:#0A0E27;font-size:66px;font-weight:900;display:flex;align-items:center;white-space:nowrap;box-shadow:0 0 90px rgba(250,204,21,.55);z-index:4"><span>${claves(texto).replace(/color:#FACC15/g, "color:#FFFFFF")}</span></div>`);
    K.ajustar(p, 940);
    tl.fromTo(matriz, { autoAlpha: 0, scale: 1.2 }, { autoAlpha: 1, scale: 1, duration: .6, ease: "expo.out" }, t);
    tl.fromTo(p, { scaleX: 0, autoAlpha: 0 }, { scaleX: 1, autoAlpha: 1, duration: .5, ease: "expo.out" }, t + .2);
    const ts = t + suelta, ps = [];
    for (let i = 0; i < 70; i++) {
      const q = nuevo(caja, `<div style="position:absolute;left:${540 - 380 + rnd(i) * 760}px;top:${cy - 70 + rnd(i + 50) * 140}px;width:${8 + rnd(i + 3) * 14}px;height:${8 + rnd(i + 3) * 14}px;border-radius:50%;background:${i % 3 ? C.amarillo : "#FFFFFF"};z-index:5"></div>`);
      gsap.set(q, { autoAlpha: 0 }); ps.push(q);
      const a = rnd(i + 7) * Math.PI * 2, dd = 300 + rnd(i + 11) * 700;
      tl.fromTo(q, { autoAlpha: 1, x: 0, y: 0 }, { x: Math.cos(a) * dd, y: Math.sin(a) * dd, autoAlpha: 0, duration: 1.2 + rnd(i) * .6, ease: "power2.out", immediateRender: false }, ts + rnd(i + 2) * .15);
    }
    tl.to(p, { scale: 1.1, autoAlpha: 0, filter: "blur(16px)", duration: .3, ease: "power2.in" }, ts);
    return { el: p, fin: ts + 1.2 };
  }

  /* Bombilla que se dibuja con el logo de JDT como filamento; rayos salen hacia afuera. */
  function bombilla(tl, donde, t, { top = 520, texto = "De la *idea* a la realidad" } = {}) {
    const caja = escena(donde), id = uid("bomb");
    const svg = nuevo(caja, `<svg width="600" height="640" viewBox="0 0 600 640" style="position:absolute;left:240px;top:${top}px;overflow:visible;z-index:3">
      ${Array.from({ length: 14 }, (_, i) => { const a = i / 14 * Math.PI * 2 - Math.PI / 2, x0 = 300 + Math.cos(a) * 200, y0 = 260 + Math.sin(a) * 200, x1 = 300 + Math.cos(a) * 330, y1 = 260 + Math.sin(a) * 330; return `<line class="k3-ry" x1="${x0.toFixed(0)}" y1="${y0.toFixed(0)}" x2="${x1.toFixed(0)}" y2="${y1.toFixed(0)}" stroke="#FACC15" stroke-width="8" stroke-linecap="round"/>`; }).join("")}
      <path id="${id}" d="M240 470 L240 420 C240 380 160 340 160 250 A140 140 0 1 1 440 250 C440 340 360 380 360 420 L360 470 Z" fill="rgba(255,255,255,.04)" stroke="#FFFFFF" stroke-width="10" stroke-linejoin="round"/>
      <path class="k3-bs" d="M245 500 H355 M255 532 H345 M280 562 H320" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round"/></svg>`);
    const fil = nuevo(caja, `<img src="assets/logo.jpeg" style="position:absolute;left:470px;top:${top + 190}px;width:140px;height:140px;border-radius:50%;z-index:4">`);
    const txt = nuevo(caja, `<div class="k-t" style="top:${top + 700}px;font-size:76px">${claves(texto)}</div>`);
    K.ajustar(txt, 920);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: .8, ease: "power2.inOut" }, t);
    tl.fromTo(svg.querySelectorAll(".k3-bs"), { drawSVG: "0%" }, { drawSVG: "100%", duration: .4 }, t + .5);
    tl.fromTo(fil, { scale: 0, autoAlpha: 0, filter: "brightness(.4)" }, { scale: 1, autoAlpha: 1, filter: "brightness(1)", duration: .5, ease: "back.out(2)" }, t + .7);
    tl.to(fil, { boxShadow: "0 0 120px 40px rgba(250,204,21,.7)", duration: .3 }, t + 1.1);
    tl.to("#" + id, { attr: { fill: "rgba(250,204,21,.18)" }, duration: .3 }, t + 1.1);
    tl.fromTo(svg.querySelectorAll(".k3-ry"), { drawSVG: "0% 0%" }, { drawSVG: "0% 100%", duration: .3, stagger: .02, ease: "expo.out" }, t + 1.15);
    tl.to(svg.querySelectorAll(".k3-ry"), { drawSVG: "100% 100%", duration: .4, stagger: .02, ease: "power2.in" }, t + 1.55);
    K.destello(tl, t + 1.1, .3);
    const sp = SplitText.create(txt, { type: "words" });
    tl.fromTo(sp.words, { y: 40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .4, stagger: .06, ease: "expo.out" }, t + 1.3);
    gsap.set(svg.querySelectorAll(".k3-ry"), { drawSVG: "0% 0%" });
    return { el: svg, fin: t + 1.9 };
  }

  Object.assign(K, { aro, mano, rayos, diana, tunel, caen, repartidor, boton, vortice, eco, tareas, progreso, terminal, orbitas, pildora, bombilla });
})();
