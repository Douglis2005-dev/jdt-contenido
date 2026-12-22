/* KIT de JDT, tanda 4: estilo isométrico claro (fondo crema, cubos 3D, tableros y tarjetas en perspectiva,
   subtítulo con la palabra seleccionada). Se suma a window.KIT después de jdt-kit-4.js.
   Todo determinista, en `tl`, con colores de la marca (azul, dorado, blanco y grises sobre crema). */
(() => {
  const K = window.KIT, C = K.C, rnd = K.rnd, escena = K.escena, icono = K.icono;
  /* En los planos isométricos la caja de un texto inclinado es más grande que el texto y el auditor de HyperFrames lo cree
     tapado por su propia tarjeta: esos textos se marcan como capa intencional (el contraste se sigue revisando). */
  const marcarPlano = e => {
    if (!e.closest || !e.closest("[data-k5-plano]")) return;
    [e, ...e.querySelectorAll("*")].forEach(x => { if ([...x.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) x.setAttribute("data-layout-allow-occlusion", ""); });
  };
  const nuevo = (p, h, c) => { const e = K.nuevo(p, h, c); if (e.style) e.style.boxSizing = "border-box"; marcarPlano(e); return e; };
  const aTexto = s => s == null ? "" : typeof s === "object" ? String(s.texto ?? s.text ?? s.titulo ?? s.label ?? s.nombre ?? Object.values(s).find(v => typeof v === "string") ?? "") : String(s);   // un objeto ya no sale como «[object Object]»
  const esc = s => aTexto(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  let n = 0; const uid = p => p + "-k5-" + (++n);
  const durEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].duracion : def; };
  const iniEsc = (donde, def) => { const i = Number(donde) - 1; return (window.JDT && JDT.escenas && JDT.escenas[i]) ? JDT.escenas[i].inicio : def; };
  const resto = (donde, t, def = 3) => Math.max(.8, durEsc(donde, def + (t - iniEsc(donde, t))) - (t - iniEsc(donde, t)));

  /* Paleta clara de la tanda (todo dentro de la marca: crema y grises de baja saturación, azul 215°, dorado 44°). */
  const P = { crema: "#F2EDE3", baldosa: "#E6DFD1", tinta: "#0A0E27", gris: "#94A3B8", linea: "#3F64A0", sombra: "rgba(10,14,39,.16)" };
  const TONOS = {
    azul: { arriba: "#6B8CC2", izq: "#3F64A0", der: "#2C4A7C", texto: "#FFFFFF", borde: "#2C4A7C" },
    oro: { arriba: "#FBD759", izq: "#EAB308", der: "#B98A06", texto: "#0A0E27", borde: "#B98A06" },
    marino: { arriba: "#2A3460", izq: "#131A3A", der: "#0A0E27", texto: "#FACC15", borde: "#0A0E27" },
  };
  const tono = t => TONOS[t] || TONOS.azul;

  /* Proyección isométrica: (u, v) en el suelo y z hacia arriba -> punto en pantalla desde el origen (ox, oy). */
  const CS = 0.866, SN = 0.5;
  const iso = (ox, oy, u, v, z = 0) => [ox + (u - v) * CS, oy + (u + v) * SN - z];
  const MATRIZ = { suelo: `matrix(${CS},${SN},${-CS},${SN},0,0)`, izq: `matrix(${CS},${SN},0,1,0,0)`, der: `matrix(${CS},${-SN},0,1,0,0)` };
  /* Plano isométrico: `caja` se puede animar (x, y, autoAlpha); dentro, `pl` usa coordenadas del plano (u a la derecha-abajo, v a la izquierda-abajo). */
  function plano(padre, ox, oy, { w = 1000, h = 1000, z = 0, cara = "suelo", zi = 2 } = {}) {
    const caja = nuevo(padre, `<div style="position:absolute;left:${ox}px;top:${oy - z}px;width:0;height:0;z-index:${zi}"></div>`);
    const pl = nuevo(caja, `<div data-k5-plano data-layout-allow-overlap style="position:absolute;left:0;top:0;width:${w}px;height:${h}px;transform-origin:0 0;transform:${MATRIZ[cara] || MATRIZ.suelo}"></div>`);
    return { caja, pl };
  }

  /* Cubo isométrico en SVG (arista s). Su punto de apoyo (vértice de abajo) queda en (s·0,866 ; 2s). */
  function cuboHTML(s, t = "azul", texto = "") {
    const c = tono(t), w = s * 2 * CS, a = s * SN, h = 2 * s, f = Math.max(14, s * .27);
    const rotulo = texto ? `<text transform="matrix(${CS},${SN},0,1,0,${a})" x="${s / 2}" y="${s / 2 + f * .36}" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="900" font-size="${f}" fill="${c.texto}">${esc(texto)}</text>` : "";
    return `<svg width="${w.toFixed(1)}" height="${h}" viewBox="0 0 ${w.toFixed(1)} ${h}" style="position:absolute;left:0;top:0;overflow:visible">
      <polygon points="${w / 2},0 ${w},${a} ${w / 2},${2 * a} 0,${a}" fill="${c.arriba}"/>
      <polygon points="0,${a} ${w / 2},${2 * a} ${w / 2},${h} 0,${a + s}" fill="${c.izq}"/>
      <polygon points="${w / 2},${2 * a} ${w},${a} ${w},${a + s} ${w / 2},${h}" fill="${c.der}"/>
      <polyline points="0,${a} ${w / 2},0 ${w},${a}" fill="none" stroke="rgba(255,255,255,.55)" stroke-width="${Math.max(1.5, s / 70)}"/>
      ${rotulo}</svg>`;
  }
  /* Pone un cubo con su sombra apoyado en (x, y) de la pantalla. */
  function ponerCubo(padre, x, y, s, t, texto, zi = 6) {
    const w = s * 2 * CS;
    const sombra = nuevo(padre, `<div style="position:absolute;left:${x - w * .75}px;top:${y - s * .45}px;width:${w * 1.5}px;height:${s * .9}px;border-radius:50%;background:radial-gradient(closest-side,rgba(10,14,39,.28),rgba(10,14,39,0));z-index:${zi - 1}"></div>`);
    const el = nuevo(padre, `<div style="position:absolute;left:${x - w / 2}px;top:${y - 2 * s}px;width:${w}px;height:${2 * s}px;z-index:${zi};transform-origin:50% 100%">${cuboHTML(s, t, texto)}</div>`);
    return { el, sombra, w, arriba: [x, y - 2 * s + s * SN], abajo: [x, y] };
  }

  const css = document.createElement("style");
  css.textContent = `
  .k5-tarj{position:absolute;background:#FFFFFF;border-radius:14px;border:2px solid #D9D2C4;box-shadow:10px 10px 0 rgba(10,14,39,.10);font-family:Montserrat,sans-serif;color:#0A0E27;overflow:hidden}
  .k5-av{position:absolute;border-radius:50%;background:#3F64A0;color:#fff;font-weight:900;display:flex;align-items:center;justify-content:center}
  .k5-barra{position:absolute;height:8px;border-radius:4px;background:#E6DFD1;overflow:hidden}
  .k5-barra i{position:absolute;left:0;top:0;bottom:0;border-radius:4px;background:#3F64A0}
  .k5-sel{position:absolute;left:-8px;right:-8px;top:-4px;bottom:-4px;border:3px solid #3F64A0;pointer-events:none}
  .k5-sel b{position:absolute;width:13px;height:13px;background:#fff;border:3px solid #3F64A0;box-sizing:border-box}
  .k5-pil{position:absolute;white-space:nowrap;border-radius:24px;font-family:Montserrat,sans-serif;font-weight:900}
  /* Escena clara (KIT.claro): los componentes oscuros del KIT pasan a tarjeta blanca con texto marino, para que nada quede blanco sobre crema. */
  .k-claro .k-t,.k-claro .k-vidrio,.k-claro .k2-solido{color:#0A0E27!important}
  .k-claro .k-vidrio,.k-claro .k2-solido{background:#FFFFFF!important;border-color:#D9D2C4!important;box-shadow:0 24px 60px rgba(10,14,39,.14)!important;backdrop-filter:none!important}
  .k-claro .k-oro{background:#FACC15!important;border-color:#EAB308!important}
  .k-claro .k-oro [style*="FACC15"],.k-claro .k-oro[style*="FACC15"]{color:#0A0E27!important}
  .k-claro .k-t [style*="FACC15"],.k-claro .k-vidrio [style*="FACC15"],.k-claro .k2-solido [style*="FACC15"]{color:#0A0E27!important;background:#FACC15;border-radius:10px;padding:0 .15em}
  .k-claro .k-vidrio [style*="94A3B8"],.k-claro .k2-solido [style*="94A3B8"]{color:#2A3460!important}`;
  document.head.appendChild(css);

  /* ---------- Fondo y textos ---------- */

  /* Escena clara: piso crema con baldosas isométricas que se desliza despacio, cubitos flotando y la marca en azul. */
  function claro(tl, donde, t, { cubitos = 8, baldosas = true, dur } = {}) {
    const caja = escena(donde), d = dur || resto(donde, t, 4), ini = iniEsc(donde, t);
    caja.classList.add("k-claro");
    const capa = nuevo(caja, `<div data-layout-ignore data-layout-allow-occlusion style="position:absolute;inset:0;overflow:hidden;z-index:0;background:radial-gradient(circle at 50% 45%,#FBF8F2,${P.crema} 60%,#E9E2D4)"></div>`);
    if (baldosas) {
      const piso = plano(capa, 540, -700, { w: 2200, h: 2200, zi: 0 });
      piso.pl.style.background = `repeating-conic-gradient(${P.baldosa} 0 25%, rgba(0,0,0,0) 0 50%) 0 0/260px 260px`;
      piso.pl.style.opacity = ".75";
      tl.fromTo(piso.caja, { x: 0, y: 0 }, { x: -110, y: -64, duration: d, ease: "none" }, t);
    }
    const peq = Array.from({ length: cubitos }, (_, i) => {
      const s = 16 + rnd(i + 41) * 22, x = 60 + rnd(i + 3) * 960, y = 160 + rnd(i + 17) * 1600;
      const c = ponerCubo(capa, x, y, s, i % 3 === 0 ? "oro" : "azul", "", 3);
      c.sombra.remove(); c.el.style.opacity = (.35 + rnd(i + 9) * .4).toFixed(2);
      tl.to(c.el, { y: -30 - rnd(i) * 40, rotation: (rnd(i + 2) - .5) * 20, duration: d, ease: "sine.inOut" }, t);
      return c.el;
    });
    tl.fromTo(capa, { autoAlpha: 0 }, { autoAlpha: 1, duration: .25, ease: "power1.out" }, t);
    tl.fromTo(peq, { scale: 0 }, { scale: 1, duration: .5, stagger: .04, ease: "back.out(2)", immediateRender: false }, t + .1);
    const marca = document.getElementById("jdt-marca");
    if (marca) { tl.set(marca, { color: P.tinta }, Math.max(0, t)); tl.set(marca, { color: "#FFFFFF" }, ini + durEsc(donde, d + t - ini)); }
    return { el: capa };
  }

  /* Subtítulo en píldora blanca: las palabras se encienden una a una y la *clave* queda dentro de una caja de selección. */
  function subtitulo(tl, donde, t, texto, { top = 250, tam = 62, resalte = "seleccion", dur } = {}) {
    const caja = escena(donde), d = dur || Math.min(1.8, resto(donde, t) * .55);
    const partes = String(texto).split(/(\*[^*]+\*)/).filter(Boolean);
    let html = "", clave = false;
    partes.forEach(p => {
      if (/^\*.*\*$/.test(p)) {
        clave = true;
        const estiloOro = resalte === "oro" ? `background:${TONOS.oro.izq};color:#fff;border-radius:12px;padding:0 14px;` : "";
        html += `<span class="k5-w k5-clave" style="position:relative;display:inline-block;margin:0 8px;${estiloOro}">${esc(p.slice(1, -1))}${resalte === "oro" ? "" : '<span class="k5-sel"><b style="left:-8px;top:-8px"></b><b style="right:-8px;top:-8px"></b><b style="left:-8px;bottom:-8px"></b><b style="right:-8px;bottom:-8px"></b></span>'}</span> `;
      } else p.split(/\s+/).filter(Boolean).forEach(w => { html += `<span class="k5-w" style="display:inline-block">${esc(w)}</span> `; });
    });
    const pil = nuevo(caja, `<div style="position:absolute;left:540px;top:${top}px;transform:translateX(-50%);max-width:960px;padding:18px 36px;border-radius:30px;background:rgba(255,255,255,.94);box-shadow:0 18px 40px rgba(10,14,39,.12);font:900 ${tam}px Montserrat,sans-serif;letter-spacing:-.02em;color:${P.gris};text-align:center;white-space:nowrap;z-index:30">${html.trim()}</div>`);
    K.ajustar(pil, 940);
    const palabras = [...pil.querySelectorAll(".k5-w")], paso = d / Math.max(1, palabras.length);
    tl.fromTo(pil, { autoAlpha: 0, y: 30, scale: .9 }, { autoAlpha: 1, y: 0, scale: 1, duration: .35, ease: "back.out(2)" }, t);
    palabras.forEach((w, i) => tl.to(w, { color: P.tinta, duration: .12 }, t + .15 + i * paso));
    if (clave) {
      const k = pil.querySelector(".k5-clave"), i = palabras.indexOf(k);
      const sel = k.querySelector(".k5-sel");
      if (sel) tl.fromTo(sel, { autoAlpha: 0, scale: 1.4 }, { autoAlpha: 1, scale: 1, duration: .3, ease: "back.out(2.5)" }, t + .15 + i * paso);
      else tl.fromTo(k, { scale: .6 }, { scale: 1, duration: .35, ease: "back.out(3)" }, t + .15 + i * paso);
    }
    return { el: pil, fin: t + .3 + d };
  }

  /* Etiqueta pequeña arriba a la izquierda (■ CRM), como la sección del video. */
  function etiqueta(tl, donde, t, texto = "CRM", { tono: tn = "azul", top = 196, left = 80 } = {}) {
    const c = tono(tn);
    const el = nuevo(escena(donde), `<div class="k5-pil" style="left:${left}px;top:${top}px;padding:10px 22px;background:${c.izq};color:${c.texto};font-size:30px;display:flex;align-items:center;gap:12px;z-index:30;border-radius:14px"><i style="width:14px;height:14px;background:${c.texto};border-radius:3px"></i>${esc(texto)}</div>`);
    tl.fromTo(el, { autoAlpha: 0, x: -40 }, { autoAlpha: 1, x: 0, duration: .35, ease: "back.out(2)" }, t);
    return { el };
  }

  /* ---------- Cubos ---------- */

  /* Cubo 3D con rótulo. entrada: "cuelga" (baja colgado de hilos y se mece), "cae" (cae y rebota), "sube" (crece desde el piso), "gira". */
  function cubo(tl, donde, t, texto = "CRM", { x = 540, y = 1150, tam = 190, tono: tn = "azul", entrada = "cae", zi = 8 } = {}) {
    const caja = escena(donde), c = ponerCubo(caja, x, y, tam, tn, texto, zi);
    let hilos = [];
    if (entrada === "cuelga") {
      hilos = [-.55, .55, 0].map((k, i) => nuevo(caja, `<div style="position:absolute;left:${x + k * c.w * .5}px;top:-20px;width:4px;height:${y - 2 * tam + tam * SN * (i === 2 ? 0 : 1) + 20}px;background:linear-gradient(${TONOS.oro.arriba},${TONOS.oro.izq});border-radius:2px;transform-origin:50% 0;z-index:${zi - 2}"></div>`));
      tl.fromTo([c.el, ...hilos], { y: -(y + 200) }, { y: 0, duration: 1, ease: "power3.out" }, t);
      tl.fromTo(c.el, { rotation: -5 }, { rotation: 0, duration: 1.6, ease: "elastic.out(1,.35)", immediateRender: false }, t + .7);
      tl.fromTo(c.sombra, { scale: .2, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .9, ease: "power2.out" }, t + .2);
    } else if (entrada === "sube") {
      tl.fromTo(c.el, { scaleY: 0, autoAlpha: 0 }, { scaleY: 1, autoAlpha: 1, duration: .6, ease: "back.out(1.8)" }, t);
      tl.fromTo(c.sombra, { scale: 0 }, { scale: 1, duration: .5 }, t);
    } else if (entrada === "gira") {
      tl.fromTo(c.el, { scale: 0, rotation: -120 }, { scale: 1, rotation: 0, duration: .8, ease: "back.out(1.6)" }, t);
      tl.fromTo(c.sombra, { scale: 0 }, { scale: 1, duration: .6 }, t + .2);
    } else {
      tl.fromTo(c.el, { y: -900 }, { y: 0, duration: .8, ease: "bounce.out" }, t);
      tl.fromTo(c.sombra, { scale: .1, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .8, ease: "power2.in" }, t);
    }
    return { el: c.el, sombra: c.sombra, hilos, arriba: c.arriba, abajo: c.abajo, fin: t + 1 };
  }

  /* Líneas curvas (SVG en pantalla) que se dibujan desde un punto a varios; un punto viaja por cada una. */
  function lineas(tl, caja, desde, hasta, t, { color = P.linea, zi = 7, punto = true } = {}) {
    const ids = hasta.map(() => uid("ln"));
    const paths = hasta.map(([x, y], i) => {
      const [x0, y0] = desde, my = Math.min(y0, y) - 120 - i * 30;
      return `<path id="${ids[i]}" d="M${x0} ${y0} C ${x0} ${my}, ${x} ${my}, ${x} ${y}" fill="none" stroke="${color}" stroke-width="5" stroke-linecap="round"/>
        <circle cx="${x}" cy="${y}" r="9" fill="#fff" stroke="${color}" stroke-width="4"/>`;
    }).join("");
    const svg = nuevo(caja, `<svg width="1080" height="1920" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;z-index:${zi};overflow:visible">${paths}<circle cx="${desde[0]}" cy="${desde[1]}" r="11" fill="#fff" stroke="${color}" stroke-width="5"/></svg>`);
    ids.forEach((id, i) => tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: .7, ease: "power2.inOut" }, t + i * .15));
    tl.fromTo(svg.querySelectorAll("circle"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: .3, stagger: .08, ease: "back.out(3)" }, t + .3);
    if (punto) ids.forEach((id, i) => {
      const p = nuevo(caja, `<div style="position:absolute;left:-12px;top:-12px;width:24px;height:24px;border-radius:50%;background:${TONOS.oro.izq};box-shadow:0 0 18px ${TONOS.oro.izq};z-index:${zi + 1}"></div>`);
      tl.fromTo(p, { autoAlpha: 0 }, { autoAlpha: 1, duration: .1 }, t + .8 + i * .2);
      tl.to(p, { motionPath: { path: "#" + id, align: "#" + id, alignOrigin: [.5, .5] }, duration: .9, ease: "power1.inOut" }, t + .8 + i * .2);
      tl.to(p, { autoAlpha: 0, duration: .15 }, t + 1.7 + i * .2);
    });
    return svg;
  }

  /* ---------- Componentes grandes ---------- */

  const iniciales = s => String(s).split(/\s+/).map(w => w[0] || "").join("").slice(0, 2).toUpperCase();
  function tarjetaHTML(nom, monto, w, h, avance) {
    return `<div class="k5-av" style="left:14px;top:14px;width:46px;height:46px;font-size:18px">${esc(iniciales(nom))}</div>
      <div style="position:absolute;left:70px;right:10px;top:14px;font-weight:900;font-size:22px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(nom)}</div>
      <div style="position:absolute;left:70px;top:42px;font-weight:700;font-size:18px;color:#64748B">${esc(monto)}</div>
      <div class="k5-barra" style="left:14px;right:14px;bottom:16px"><i style="width:${Math.round(avance * 100)}%"></i></div>`;
  }

  /* Tablero kanban isométrico (CRM): columnas que suben, tarjetas que caen, un cubo que las conecta y una tarjeta que avanza de columna. */
  function kanban(tl, donde, t, { columnas, cubo: rot = "CRM", tono: tn = "azul", mover = true, ox = null, oy = 900 } = {}) {
    columnas = columnas || [["Prospectos", [["Lucía Méndez", "$4.200"], ["Diego Ríos", "$1.700"]]], ["Contactados", [["Café Norte", "$8.100"], ["Ana Paredes", "$3.400"]]], ["Propuesta", [["Grupo Andes", "$16.500"], ["Logística Sur", "$12.800"]]]];
    const caja = escena(donde), col = columnas.slice(0, 3), CW = 240, GAP = 26, TW = 212, TH = 100;
    // El tablero entero (en diagonal mide ancho + alto) cabe en 1000 px: con las medidas fijas se salía por los dos lados.
    const filas = Math.max(...col.map(([, tarj]) => Math.min(3, tarj.length))) + (mover && col.length > 1 ? 1 : 0);
    const L = Math.max(420, 60 + filas * (TH + 22) + 6), AN = col.length * (CW + GAP) - GAP;
    const e = Math.min(1, 1000 / ((AN + L) * CS)), izq = 40 + L * e * CS, der = 1040 - AN * e * CS;
    ox = ox == null ? (izq + der) / 2 : Math.max(izq, Math.min(der, ox));
    const tab = plano(caja, ox, oy, { w: col.length * (CW + GAP), h: L, zi: 4 });
    tab.pl.style.transform += ` scale(${e.toFixed(4)})`;
    const paneles = col.map(([titulo, tarj], i) => {
      const p = nuevo(tab.pl, `<div style="position:absolute;left:${i * (CW + GAP)}px;top:0;width:${CW}px;height:${L}px;border-radius:18px;background:rgba(255,255,255,.72);border:2px solid #D9D2C4;box-shadow:14px 14px 0 rgba(10,14,39,.08)">
        <div style="position:absolute;left:14px;top:12px;font:900 24px Montserrat,sans-serif;color:#0A0E27">${esc(titulo)}</div>
        <div style="position:absolute;right:12px;top:12px;width:30px;height:30px;border-radius:50%;background:${P.linea};color:#fff;font:900 17px Montserrat,sans-serif;display:flex;align-items:center;justify-content:center">${tarj.length}</div></div>`);
      return p;
    });
    const tarjetas = [], centros = [];
    col.forEach(([, tarj], i) => tarj.slice(0, 3).forEach(([nom, monto], j) => {
      const u = i * (CW + GAP) + 15, v = 60 + j * (TH + 22);
      const el = nuevo(tab.pl, `<div class="k5-tarj" style="left:${u}px;top:${v}px;width:${TW}px;height:${TH}px">${tarjetaHTML(nom, monto, TW, TH, .25 + rnd(i * 5 + j) * .7)}</div>`);
      tarjetas.push({ el, i, j, u, v }); centros.push(iso(ox, oy, (u + TW / 2) * e, (v + TH / 2) * e));
    }));
    const cb = ponerCubo(caja, 840, 700, 115, tn, rot, 9);
    tl.fromTo(tab.caja, { autoAlpha: 0, y: 120 }, { autoAlpha: 1, y: 0, duration: .6, ease: "power3.out" }, t);
    tl.fromTo(paneles, { autoAlpha: 0, x: -60, y: -60 }, { autoAlpha: 1, x: 0, y: 0, duration: .45, stagger: .1, ease: "back.out(1.6)" }, t + .1);
    tl.fromTo(tarjetas.map(c => c.el), { autoAlpha: 0, x: -140, y: -140 }, { autoAlpha: 1, x: 0, y: 0, duration: .45, stagger: .06, ease: "back.out(1.8)" }, t + .45);
    tl.fromTo(cb.el, { y: -700 }, { y: 0, duration: .7, ease: "bounce.out" }, t + .3);
    tl.fromTo(cb.sombra, { autoAlpha: 0, scale: .2 }, { autoAlpha: 1, scale: 1, duration: .7 }, t + .3);
    const destinos = [0, Math.min(2, tarjetas.length - 1), tarjetas.length - 2].filter((x, i, a) => x >= 0 && a.indexOf(x) === i).map(k => centros[k]);
    lineas(tl, caja, cb.abajo, destinos, t + 1);
    let fin = t + 2.2;
    if (mover && col.length > 1) {
      const m = tarjetas.find(c => c.i === col.length - 2 && c.j === 1) || tarjetas[0];
      const du = (col.length - 1 - m.i) * (CW + GAP), dv = (col[col.length - 1][1].length) * (TH + 22) + 60 - m.v;
      const t2 = t + 2.1;
      tl.to(m.el, { x: -50, y: -50, duration: .3, ease: "power2.out" }, t2);
      tl.to(m.el, { x: du - 50, y: dv - 50, duration: .6, ease: "power2.inOut" }, t2 + .3);
      tl.to(m.el, { x: du, y: dv, duration: .3, ease: "bounce.out" }, t2 + .9);
      tl.to(m.el, { borderColor: P.linea, duration: .2 }, t2 + 1.1);
      const [cx, cy] = iso(ox, oy, (m.u + du + TW + 40) * e, (m.v + dv + TH) * e);
      const ok = nuevo(caja, `<div style="position:absolute;left:${cx - 30}px;top:${cy - 120}px;width:60px;height:60px;border-radius:50%;background:${P.linea};display:flex;align-items:center;justify-content:center;box-shadow:0 10px 24px rgba(10,14,39,.25);z-index:12">${icono("check", 38, "#FFFFFF", 3.2)}</div>`);
      tl.fromTo(ok, { scale: 0, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .4, ease: "back.out(3)" }, t2 + 1.15);
      fin = t2 + 1.6;
    }
    return { el: tab.caja, cubo: cb.el, tarjetas: tarjetas.map(c => c.el), fin };
  }

  /* Acercamiento a una tarjeta: se selecciona, aparece el check y la etiqueta de venta confirmada. */
  function confirmado(tl, donde, t, { nombre = "Ana Paredes", texto = "Venta confirmada", monto = "$3.400", ox = 330, oy = 900 } = {}) {
    const caja = escena(donde);
    const pl = plano(caja, ox, oy, { w: 900, h: 900, zi: 6 });
    const vecinos = [[-330, 40, "Café Norte"], [40, 360, "Diego Ríos"], [380, -260, "Grupo Andes"]].map(([u, v, nom], i) =>
      nuevo(pl.pl, `<div class="k5-tarj" style="left:${u}px;top:${v}px;width:300px;height:140px;opacity:.6">${tarjetaHTML(nom, monto ? "$" + (2 + i * 3) + ".100" : "", 300, 140, .4 + i * .2)}</div>`));
    const t1 = nuevo(pl.pl, `<div class="k5-tarj" style="left:40px;top:40px;width:420px;height:180px;border:4px solid ${P.linea}">
      <div class="k5-av" style="left:18px;top:20px;width:60px;height:60px;font-size:24px">${esc(iniciales(nombre))}</div>
      <div style="position:absolute;left:92px;top:20px;font-weight:900;font-size:30px;white-space:nowrap">${esc(nombre)}</div>
      <div class="k5-ok" style="position:absolute;left:92px;top:62px;display:flex;align-items:center;gap:8px;font-weight:800;font-size:22px;color:${P.linea}">${icono("check", 26, P.linea, 3.2)}${esc(texto)}</div>
      <div style="position:absolute;left:18px;bottom:18px;font-weight:900;font-size:24px;color:#64748B">${esc(monto)}</div></div>`);
    const [bx, by] = iso(ox, oy, 460, 40);
    const ok = nuevo(caja, `<div style="position:absolute;left:${bx - 20}px;top:${by - 150}px;width:84px;height:84px;border-radius:50%;background:${P.linea};display:flex;align-items:center;justify-content:center;box-shadow:0 14px 30px rgba(10,14,39,.25);z-index:12">${icono("check", 52, "#FFFFFF", 3.2)}</div>`);
    tl.fromTo(pl.caja, { scale: .55, autoAlpha: 0, transformOrigin: "50% 50%" }, { scale: 1, autoAlpha: 1, duration: .8, ease: "power3.out" }, t);
    tl.fromTo(vecinos, { autoAlpha: 0 }, { autoAlpha: .6, duration: .4, stagger: .08 }, t + .1);
    tl.fromTo(t1, { x: -60, y: -60, autoAlpha: 0 }, { x: 0, y: 0, autoAlpha: 1, duration: .5, ease: "back.out(2)" }, t + .3);
    tl.fromTo(t1.querySelector(".k5-ok"), { autoAlpha: 0, x: -20 }, { autoAlpha: 1, x: 0, duration: .35 }, t + 1);
    tl.fromTo(ok, { scale: 0, rotation: -40 }, { scale: 1, rotation: 0, duration: .5, ease: "back.out(3)" }, t + .9);
    tl.to(pl.caja, { scale: 1.08, duration: resto(donde, t) - .4, ease: "none" }, t + .8);
    return { el: t1, fin: t + 1.4 };
  }

  /* Flujo de automatización tipo n8n: nodos en el piso unidos por un camino que se dibuja; un paquete dorado
     recorre el flujo y cada nodo se levanta y marca check. nodos: [["Formulario","documento"], ["IA","engranaje"], ...] */
  function flujo(tl, donde, t, nodos, { ox = 210, oy = 820, titulo = "", cubo: rot = "" } = {}) {
    nodos = (nodos || [["Formulario", "documento"], ["IA", "engranaje"], ["WhatsApp", "chat"], ["Base de datos", "datos"]]).slice(0, 5);
    const caja = escena(donde), id = uid("fl"), S = 170, k = nodos.length;
    const pos = nodos.map((_, i) => [i * 250 + 40, (i % 2) * 190 + 40]);
    const pl = plano(caja, ox, oy, { w: 1300, h: 1300, zi: 5 });
    const ruta = pos.map(([u, v], i) => (i ? "L" : "M") + (u + S / 2) + " " + (v + S / 2)).join(" ");
    nuevo(pl.pl, `<svg width="1300" height="1300" style="position:absolute;left:0;top:0;overflow:visible"><path d="${ruta}" fill="none" stroke="#D9D2C4" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/><path id="${id}" d="${ruta}" fill="none" stroke="${P.linea}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1 0"/></svg>`);
    const tiles = nodos.map(([nom, ic], i) => {
      const [u, v] = pos[i], dorado = i === 0;
      nuevo(pl.pl, `<div style="position:absolute;left:${u + 10}px;top:${v + 10}px;width:${S}px;height:${S}px;border-radius:28px;background:${dorado ? TONOS.oro.der : "#C9C1B0"}"></div>`);
      const el = nuevo(pl.pl, `<div style="position:absolute;left:${u}px;top:${v}px;width:${S}px;height:${S}px;border-radius:28px;background:${dorado ? TONOS.oro.arriba : "#FFFFFF"};border:3px solid ${dorado ? TONOS.oro.der : "#D9D2C4"};display:flex;align-items:center;justify-content:center">${icono(ic || "rayo", 74, dorado ? P.tinta : P.linea, 2.4)}</div>`);
      const [sx, sy] = iso(ox, oy, u + S / 2, v + S / 2);
      const lab = nuevo(caja, `<div class="k5-pil" style="left:${sx}px;top:${i % 2 ? sy + 95 : sy - 175}px;transform:translateX(-50%);padding:10px 20px;font-size:30px;background:#FFFFFF;color:${P.tinta};box-shadow:0 10px 24px rgba(10,14,39,.14);z-index:14;display:flex;align-items:center;gap:10px">${esc(nom)}<span class="k5-chk" style="width:34px;height:34px;border-radius:50%;background:${P.linea};display:inline-flex;align-items:center;justify-content:center">${icono("check", 22, "#FFFFFF", 3.4)}</span></div>`);
      return { el, lab, chk: lab.querySelector(".k5-chk") };
    });
    const paq = nuevo(pl.pl, `<div style="position:absolute;left:-22px;top:-22px;width:44px;height:44px;border-radius:50%;background:${TONOS.oro.izq};box-shadow:0 0 0 8px rgba(234,179,8,.3)"></div>`);
    const d = Math.min(3, Math.max(1.6, resto(donde, t) - 1.4));
    tl.fromTo(pl.caja, { autoAlpha: 0, y: 80 }, { autoAlpha: 1, y: 0, duration: .5, ease: "power3.out" }, t);
    tl.fromTo(tiles.map(x => x.el), { x: -90, y: -90, autoAlpha: 0 }, { x: 0, y: 0, autoAlpha: 1, duration: .45, stagger: .1, ease: "back.out(2)" }, t + .1);
    tl.fromTo("#" + id, { drawSVG: "0%" }, { drawSVG: "100%", duration: d, ease: "none" }, t + .7);
    tl.fromTo(paq, { autoAlpha: 0 }, { autoAlpha: 1, duration: .1 }, t + .7);
    tl.to(paq, { motionPath: { path: "#" + id, align: "#" + id, alignOrigin: [.5, .5] }, duration: d, ease: "none" }, t + .7);
    tiles.forEach((x, i) => {
      const ti = t + .7 + d * (i / Math.max(1, k - 1));
      tl.fromTo(x.lab, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: .3, ease: "back.out(2)" }, Math.max(t + .3, ti - .35));
      tl.to(x.el, { x: -24, y: -24, duration: .18, yoyo: true, repeat: 1, ease: "power2.out" }, ti);
      tl.fromTo(x.chk, { scale: 0 }, { scale: 1, duration: .3, ease: "back.out(3)" }, ti + .1);
    });
    if (rot) {
      const [ux, uy] = pos[k - 1]; const [sx, sy] = iso(ox, oy, ux + S / 2, uy + S / 2);      // debajo del último nodo, sin tapar las etiquetas de los demás
      const cb = ponerCubo(caja, Math.max(130, Math.min(950, sx)), sy + (k % 2 ? 250 : 330), 100, "oro", rot, 9);
      tl.fromTo(cb.sombra, { autoAlpha: 0 }, { autoAlpha: 1, duration: .4 }, t + .7 + d);
      tl.fromTo(cb.el, { scaleY: 0, autoAlpha: 0 }, { scaleY: 1, autoAlpha: 1, duration: .5, ease: "back.out(2)" }, t + .7 + d);
    }
    if (titulo) K.titular(tl, donde, titulo, t + .2, { top: 1480, tam: 84 });
    return { el: pl.caja, nodos: tiles.map(x => x.el), fin: t + .9 + d };
  }

  /* Centro ERP: cubo dorado en su plataforma, líneas que se dibujan hacia la factura, el inventario apilado,
     la tabla de registros y un sello aprobado, cada uno sobre su círculo punteado. */
  function documentos(tl, donde, t, { cubo: rot = "ERP", factura = ["F-2087", "$18.500"], registros = ["REG-1076", "REG-1040", "REG-1042 · Grupo Andes"], tono: tn = "oro" } = {}) {
    const caja = escena(donde), c = tono(tn);
    const circulo = (x, y, r) => nuevo(caja, `<div style="position:absolute;left:${x - r}px;top:${y - r * .58}px;width:${2 * r}px;height:${r * 1.16}px;border-radius:50%;border:4px dashed ${c.borde};background:rgba(251,215,89,.12);z-index:3"></div>`);
    const plat = nuevo(caja, `<div style="position:absolute;left:${780 - 170}px;top:${720 - 80}px;width:340px;height:160px;z-index:4">${`<svg width="340" height="170" viewBox="0 0 340 170"><polygon points="170,0 340,85 170,170 0,85" fill="#FFFFFF" stroke="${c.borde}" stroke-width="4"/><polygon points="0,85 170,170 170,180 0,95" fill="${c.izq}"/></svg>`}</div>`);
    const cb = ponerCubo(caja, 780, 780, 130, tn, rot, 8);
    const zonas = [[230, 1160, 120], [470, 1460, 130], [930, 1300, 110]];
    const circ = zonas.map(([x, y, r]) => circulo(x, y, r));
    const fac = nuevo(caja, `<div class="k5-tarj" style="left:130px;top:${1160 - 150}px;width:220px;height:200px;transform:rotate(-6deg) skewX(-6deg);z-index:9">
      <div style="height:44px;background:${c.izq};color:${c.texto};font-weight:900;font-size:24px;padding:8px 16px">Factura</div>
      <div style="padding:10px 16px;font-size:18px;font-weight:700;color:#64748B">${esc(factura[0])}</div>
      ${[0, 1, 2].map(i => `<div style="margin:8px 16px;height:8px;border-radius:4px;background:#E6DFD1;width:${80 - i * 18}%"></div>`).join("")}
      <div style="position:absolute;right:16px;bottom:12px;font-weight:900;font-size:28px">${esc(factura[1])}</div></div>`);
    const pila = [[0, 0], [1, 0], [0, 1], [.5, .5]].map(([a, b], i) => ponerCubo(caja, 470 + (a - b) * 62, 1460 + (a + b) * 36 - (i === 3 ? 92 : 0), 62, "oro", "", 9 + i));
    pila.forEach(p => { p.sombra.style.opacity = ".5"; p.el.querySelectorAll("polygon")[0].setAttribute("fill", "#E9C46A"); });
    const tab = nuevo(caja, `<div class="k5-tarj" style="left:240px;top:470px;width:340px;height:${80 + registros.length * 46}px;transform:rotate(-4deg);z-index:9;padding:16px">
      <div style="font-weight:900;font-size:26px;margin-bottom:8px">Registros</div>
      ${registros.slice(0, 4).map((r, i) => `<div class="k5-reg" style="height:38px;margin-top:8px;border-radius:10px;display:flex;align-items:center;gap:10px;padding:0 12px;font-size:19px;font-weight:800;background:${i === registros.length - 1 ? c.izq : "#F2EDE3"};color:${i === registros.length - 1 ? c.texto : "#64748B"}">${i === registros.length - 1 ? icono("check", 22, c.texto, 3) : ""}${esc(r)}</div>`).join("")}</div>`);
    const sello = nuevo(caja, `<div style="position:absolute;left:880px;top:1235px;width:100px;height:100px;border-radius:22px;background:${c.izq};display:flex;align-items:center;justify-content:center;transform:rotate(12deg);box-shadow:8px 8px 0 ${c.der};z-index:9">${icono("check", 60, c.texto, 3.2)}</div>`);
    tl.fromTo(plat, { autoAlpha: 0, scale: .4 }, { autoAlpha: 1, scale: 1, duration: .5, ease: "back.out(2)" }, t);
    tl.fromTo(cb.el, { y: -800 }, { y: 0, duration: .75, ease: "bounce.out" }, t + .15);
    tl.fromTo(cb.sombra, { autoAlpha: 0 }, { autoAlpha: 1, duration: .6 }, t + .2);
    lineas(tl, caja, cb.abajo, [[230, 1160], [470, 1430], [930, 1300], [420, 600]], t + .8, { color: c.borde });
    tl.fromTo(circ, { scale: 0, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .45, stagger: .12, ease: "back.out(2)" }, t + 1.2);
    tl.fromTo(fac, { y: 80, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .5, ease: "back.out(2)" }, t + 1.4);
    tl.fromTo(pila.map(p => p.el), { y: -300, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .5, stagger: .1, ease: "bounce.out" }, t + 1.5);
    tl.fromTo(tab, { scale: .5, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .5, ease: "back.out(2)" }, t + 1.1);
    tl.fromTo(tab.querySelectorAll(".k5-reg"), { x: -40, autoAlpha: 0 }, { x: 0, autoAlpha: 1, duration: .3, stagger: .12 }, t + 1.4);
    tl.fromTo(sello, { scale: 0, rotation: -60 }, { scale: 1, rotation: 12, duration: .5, ease: "back.out(3)" }, t + 1.9);
    return { cubo: cb.el, fin: t + 2.4 };
  }

  /* Celular y ventana web parados en las caras isométricas: el celular muestra pedidos que llegan, la web barras que crecen;
     un cubo al centro los conecta. */
  function pantallas(tl, donde, t, { app = "Tu app", web = "tuempresa.com", cubo: rot = "JDT", filas = ["Pedido #128", "Pedido #129", "Pedido #130"] } = {}) {
    const caja = escena(donde);
    const tel = plano(caja, 150, 760, { w: 300, h: 600, cara: "izq", zi: 6 });
    nuevo(tel.pl, `<div style="position:absolute;inset:0;border-radius:44px;background:#0A0E27;box-shadow:-14px 10px 0 #2A3460"></div>`);
    const pant = nuevo(tel.pl, `<div style="position:absolute;left:14px;top:14px;right:14px;bottom:14px;border-radius:32px;background:#F2EDE3;overflow:hidden">
      <div style="margin:44px 22px 14px;height:44px;font:900 ${Math.min(34, Math.floor(236 / Math.max(1, String(app).length * .66)))}px/44px Montserrat,sans-serif;color:#0A0E27;white-space:nowrap;overflow:hidden">${esc(app)}</div></div>`);
    const fs = filas.slice(0, 4).map((f, i) => nuevo(pant, `<div class="k5-tarj" style="left:18px;right:18px;top:${110 + i * 92}px;height:76px;box-shadow:6px 6px 0 rgba(10,14,39,.08)">
      <div class="k5-av" style="left:12px;top:14px;width:46px;height:46px;font-size:16px">${icono("carrito", 26, "#FFFFFF", 2.6)}</div>
      <div style="position:absolute;left:70px;top:24px;font-weight:900;font-size:22px">${esc(f)}</div></div>`));
    const btn = nuevo(pant, `<div style="position:absolute;left:18px;right:18px;bottom:22px;height:70px;border-radius:20px;background:${TONOS.oro.izq};font:900 26px Montserrat,sans-serif;color:#0A0E27;display:flex;align-items:center;justify-content:center">Confirmar</div>`);
    const nav = plano(caja, 560, 1030, { w: 470, h: 360, cara: "der", zi: 6 });
    nuevo(nav.pl, `<div style="position:absolute;inset:0;border-radius:24px;background:#FFFFFF;border:3px solid #D9D2C4;box-shadow:14px 10px 0 rgba(10,14,39,.12);overflow:hidden">
      <div style="height:50px;background:#E6DFD1;display:flex;align-items:center;gap:10px;padding:0 18px">${[0, 1, 2].map(() => '<i style="width:14px;height:14px;border-radius:50%;background:#94A3B8"></i>').join("")}
      <span style="margin-left:12px;flex:1;height:28px;border-radius:14px;background:#fff;font:700 16px Montserrat,sans-serif;color:#64748B;display:flex;align-items:center;padding:0 14px">${esc(web)}</span></div>
      <div style="position:absolute;right:28px;top:72px;font:900 26px Montserrat,sans-serif;color:#0A0E27">Ventas</div></div>`);
    const barras = [.35, .55, .5, .8, 1].map((v, i) => nuevo(nav.pl, `<div style="position:absolute;left:${40 + i * 80}px;bottom:30px;width:52px;height:${v * 200}px;border-radius:10px;background:${i === 4 ? TONOS.oro.izq : P.linea};transform-origin:50% 100%"></div>`));
    const cb = ponerCubo(caja, 600, 900, 95, "azul", rot, 7);
    tl.fromTo(tel.caja, { autoAlpha: 0, y: 200 }, { autoAlpha: 1, y: 0, duration: .6, ease: "back.out(1.6)" }, t);
    tl.fromTo(nav.caja, { autoAlpha: 0, y: 200 }, { autoAlpha: 1, y: 0, duration: .6, ease: "back.out(1.6)" }, t + .15);
    tl.fromTo(cb.el, { scale: 0 }, { scale: 1, duration: .5, ease: "back.out(2.4)" }, t + .3);
    tl.fromTo(cb.sombra, { autoAlpha: 0 }, { autoAlpha: 1, duration: .4 }, t + .3);
    tl.fromTo(fs, { x: 120, autoAlpha: 0 }, { x: 0, autoAlpha: 1, duration: .35, stagger: .15, ease: "back.out(2)" }, t + .6);
    tl.fromTo(barras, { scaleY: 0 }, { scaleY: 1, duration: .55, stagger: .08, ease: "back.out(1.8)" }, t + .7);
    tl.fromTo(btn, { scale: 1 }, { scale: .9, duration: .12, yoyo: true, repeat: 1 }, t + 1.5);
    lineas(tl, caja, cb.abajo, [[410, 1060], [600, 1080]], t + .9);
    return { telefono: tel.caja, web: nav.caja, fin: t + 2 };
  }

  Object.assign(K, { claro, subtitulo, etiqueta, cubo, kanban, confirmado, flujo, documentos, pantallas });
})();
