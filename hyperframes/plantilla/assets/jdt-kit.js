/* KIT de JDT para Lía (motor 3: HyperFrames + GSAP). Componentes premium listos: cada función arma el DOM y
   agrega sus animaciones a la línea de tiempo `tl` en el segundo `t` que le digas. Todo determinista.
   Colores solo de la marca. Ver hyperframes/LIA.md. */
(() => {
  const W = 1080, H = 1920;
  const C = { fondo: "#0A0E27", fondo2: "#0D1230", sup: "#131A3A", borde: "#2A3460", amarillo: "#FACC15", dorado: "#EAB308", blanco: "#FFFFFF", gris: "#94A3B8" };
  const rnd = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const raiz = () => document.querySelector('[data-composition-id="main"]');
  // Un string que es HTML (p. ej. lo que devuelve KIT.icono) no es un selector: querySelector lanzaba SyntaxError y tumbaba
  // la composición entera. Se convierte en elemento y se pone en la raíz para que el Reel siga renderizando.
  const elDe = x => {
    if (typeof x !== "string") return x;
    if (/^\s*</.test(x)) { const d = document.createElement("div"); d.innerHTML = x.trim(); const e = d.firstElementChild; if (e) (raiz() || document.body).appendChild(e); return e; }
    try { return document.querySelector(x); } catch (err) { return null; }
  };
  const escena = n => (typeof n === "number" ? document.querySelector("[data-escena=\"" + n + "\"]") : elDe(n));
  const nuevo = (padre, html, css = "") => { const d = document.createElement("div"); d.innerHTML = html.trim(); const e = d.firstElementChild; if (css) e.style.cssText += ";" + css; elDe(padre).appendChild(e); return e; };
  const aTexto = s => s == null ? "" : typeof s === "object" ? String(s.texto ?? s.text ?? s.titulo ?? s.label ?? s.nombre ?? Object.values(s).find(v => typeof v === "string") ?? "") : String(s);   // un objeto ya no sale como «[object Object]»
  const claves = s => aTexto(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])).replace(/\*([^*]+)\*/g, `<span style="color:${C.amarillo}">$1</span>`);
  let n = 0; const uid = p => `${p}-${++n}`;
  if (window.CustomWiggle) CustomWiggle.create("jdtSacude", { wiggles: 9, type: "easeOut" });
  /* Posición de un elemento en el lienzo SIN transformaciones (las animaciones aún no corren al armar). */
  /* Igual que posicion, pero en el cuadro completo: cuenta si la escena va encogida (data-marco="x,y,escala" de JDT Estudio). Para cursores y chispas. */
  const enCuadro = el => { const r = posicion(el), m = el.closest && el.closest("[data-marco]"); if (!m) return r; const [x, y, k] = m.getAttribute("data-marco").split(",").map(Number); return { x: r.x * k + x, y: r.y * k + y, w: r.w * k, h: r.h * k }; };
  const posicion = el => { let x = 0, y = 0, e = el; const r = raiz(); while (e && e !== r && e !== document.body) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; } return { x, y, w: el.offsetWidth, h: el.offsetHeight }; };

  const css = document.createElement("style");
  css.textContent = `
  .k-vidrio{background:linear-gradient(145deg,rgba(255,255,255,.16),rgba(255,255,255,.04));border:2px solid rgba(255,255,255,.22);box-shadow:0 40px 120px rgba(0,0,0,.55),inset 0 2px 0 rgba(255,255,255,.25);backdrop-filter:blur(22px)}
  .k-oro{background:linear-gradient(145deg,rgba(250,204,21,.22),rgba(250,204,21,.05));border-color:rgba(250,204,21,.5)}
  .k-t{position:absolute;left:80px;right:80px;text-align:center;font-weight:900;letter-spacing:-.035em;line-height:1.12;color:#fff;z-index:40}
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

  /* Cursores de JDT (de pointer.cur y link.cur): flecha y mano. CURSOR.flecha(px) / CURSOR.mano(px) -> <svg>. */
  const CURSOR = {
    flecha: w => `<svg width="${w}" height="${w}" viewBox="0 0 96 96" style="position:absolute;left:0;top:0;z-index:40;filter:drop-shadow(0 10px 16px rgba(0,0,0,.5))"><path d="M12.1 24.0C11.7 24.0 11.3 24.2 11.0 24.3C10.6 24.4 10.2 24.5 9.9 24.7C9.5 24.9 9.2 25.1 8.9 25.3C8.5 25.5 8.2 25.8 7.9 26.1C7.7 26.4 7.4 26.7 7.2 27.0C7.0 27.4 6.8 27.7 6.7 28.1C6.6 28.4 6.4 28.8 6.3 29.2C6.2 29.6 6.1 29.9 6.1 30.3C6.0 30.7 6.1 31.2 6.1 31.6C6.1 32.0 6.1 32.4 6.1 32.8C6.0 33.3 6.0 33.6 6.0 34.0C5.9 34.5 6.0 34.9 6.0 35.3C6.0 35.7 6.0 36.1 6.0 36.6C6.0 37.0 6.0 37.4 6.0 37.8C6.0 38.2 6.0 38.6 6.0 39.1C6.0 39.5 6.0 39.9 6.0 40.3C6.0 40.7 6.0 41.2 6.0 41.6C6.0 42.0 6.0 42.4 6.0 42.8C6.0 43.3 6.0 43.7 6.0 44.1C6.0 44.5 6.0 44.9 6.0 45.3C6.0 45.8 6.0 46.2 6.0 46.6C6.0 47.0 6.0 47.4 6.0 47.9C6.0 48.3 6.0 48.7 6.0 49.1C6.0 49.5 6.0 49.9 6.0 50.4C6.0 50.8 6.0 51.2 6.0 51.6C6.0 52.0 6.0 52.5 6.0 52.9C6.0 53.3 6.0 53.7 6.0 54.1C6.0 54.5 6.0 55.0 6.0 55.4C6.0 55.8 6.0 56.2 6.0 56.6C6.0 57.1 6.0 57.5 6.0 57.9C6.0 58.3 6.0 58.7 6.0 59.1C6.0 59.6 6.0 60.0 6.0 60.4C6.0 60.8 6.0 61.2 6.0 61.7C6.0 62.1 6.0 62.5 6.0 62.9C6.0 63.3 5.9 63.8 6.0 64.2C6.0 64.6 6.0 65.0 6.1 65.4C6.1 65.8 6.1 66.2 6.2 66.6C6.3 67.0 6.4 67.3 6.6 67.7C6.7 68.0 6.9 68.4 7.1 68.7C7.3 69.0 7.5 69.4 7.8 69.7C8.1 70.0 8.3 70.3 8.6 70.5C8.9 70.8 9.3 71.0 9.6 71.1C10.0 71.3 10.4 71.4 10.7 71.5C11.1 71.6 11.5 71.6 11.9 71.7C12.3 71.8 12.7 71.8 13.1 71.8C13.5 71.8 13.9 71.7 14.3 71.6C14.7 71.5 15.0 71.5 15.4 71.3C15.8 71.2 16.1 71.0 16.5 70.8C16.8 70.6 17.1 70.3 17.4 70.0C17.7 69.7 18.0 69.4 18.3 69.1C18.6 68.9 18.9 68.6 19.2 68.3C19.5 68.1 19.8 67.7 20.1 67.5C20.4 67.2 20.7 66.9 21.0 66.7C21.3 66.4 21.6 66.2 22.0 65.9C22.3 65.7 22.6 65.5 22.9 65.2C23.2 65.0 23.6 64.8 23.9 64.6C24.3 64.4 24.6 64.2 24.9 64.0C25.3 63.8 25.6 63.6 26.0 63.5C26.3 63.3 26.6 63.1 27.0 63.0C27.3 62.8 27.7 62.6 28.1 62.5C28.4 62.3 28.8 62.2 29.1 62.1C29.5 62.0 29.9 61.8 30.2 61.7C30.6 61.6 31.0 61.4 31.3 61.3C31.7 61.2 32.1 61.2 32.5 61.1C32.9 61.0 33.2 60.9 33.6 60.8C34.0 60.7 34.4 60.6 34.8 60.6C35.2 60.5 35.6 60.5 36.0 60.4C36.4 60.4 36.8 60.3 37.2 60.2C37.5 60.1 37.9 60.1 38.3 60.0C38.7 59.8 39.0 59.6 39.3 59.5C39.7 59.3 40.0 59.1 40.3 58.8C40.6 58.6 40.9 58.3 41.2 58.0C41.4 57.7 41.7 57.4 41.9 57.0C42.1 56.7 42.3 56.4 42.4 56.0C42.6 55.6 42.6 55.2 42.7 54.9C42.8 54.5 42.9 54.1 43.0 53.7C43.0 53.3 42.9 52.9 42.9 52.5C42.8 52.1 42.8 51.7 42.7 51.3C42.6 50.9 42.4 50.6 42.2 50.2C42.1 49.9 41.9 49.5 41.7 49.2C41.5 48.9 41.2 48.6 40.9 48.3C40.6 48.0 40.3 47.7 40.0 47.4C39.7 47.1 39.4 46.8 39.1 46.5C38.8 46.2 38.5 45.9 38.2 45.6C37.9 45.3 37.6 45.0 37.4 44.7C37.1 44.4 36.8 44.1 36.5 43.8C36.2 43.5 35.9 43.3 35.6 43.0C35.3 42.7 35.0 42.4 34.7 42.1C34.4 41.8 34.1 41.5 33.8 41.2C33.5 40.9 33.2 40.6 32.9 40.3C32.6 40.0 32.3 39.7 32.0 39.4C31.7 39.1 31.4 38.8 31.1 38.5C30.8 38.2 30.6 37.9 30.3 37.6C30.0 37.3 29.7 37.0 29.4 36.7C29.1 36.5 28.7 36.2 28.4 35.9C28.1 35.7 27.9 35.4 27.6 35.1C27.3 34.8 27.0 34.5 26.7 34.2C26.4 33.9 26.1 33.6 25.8 33.3C25.5 33.0 25.2 32.7 24.9 32.4C24.6 32.1 24.3 31.8 24.0 31.5C23.7 31.2 23.4 30.9 23.1 30.6C22.8 30.3 22.5 30.0 22.2 29.7C21.9 29.5 21.6 29.2 21.3 28.9C21.0 28.7 20.7 28.4 20.4 28.1C20.1 27.9 19.8 27.5 19.5 27.2C19.2 27.0 18.9 26.7 18.6 26.5C18.3 26.2 18.0 25.8 17.7 25.6C17.4 25.3 17.1 25.1 16.7 24.9C16.4 24.6 16.1 24.5 15.7 24.3C15.3 24.2 14.9 24.1 14.5 24.1C14.1 24.0 13.7 24.0 13.3 24.0C12.9 23.9 12.5 23.9 12.1 24.0Z" fill="#0A0E27"/><path d="M12.1 27.0C11.7 27.0 11.4 27.2 11.0 27.5C10.7 27.7 10.4 27.9 10.1 28.2C9.8 28.5 9.6 28.8 9.4 29.2C9.2 29.5 9.0 29.8 9.0 30.2C8.9 30.6 9.0 31.1 9.0 31.5C9.0 31.9 9.0 32.3 9.0 32.7C9.0 33.2 9.0 33.6 9.0 34.0C9.0 34.4 9.0 34.8 9.0 35.2C9.0 35.7 9.0 36.1 9.0 36.5C9.0 36.9 9.0 37.3 9.0 37.8C9.0 38.2 9.0 38.6 9.0 39.0C9.0 39.4 9.0 39.8 9.0 40.3C9.0 40.7 9.0 41.1 9.0 41.5C9.0 41.9 9.0 42.3 9.0 42.8C9.0 43.2 9.0 43.6 9.0 44.0C9.0 44.4 9.0 44.9 9.0 45.3C9.0 45.7 9.0 46.1 9.0 46.5C9.0 46.9 9.0 47.4 9.0 47.8C9.0 48.2 9.0 48.6 9.0 49.0C9.0 49.5 9.0 49.9 9.0 50.3C9.0 50.7 9.0 51.1 9.0 51.5C9.0 52.0 9.0 52.4 9.0 52.8C9.0 53.2 9.0 53.6 9.0 54.0C9.0 54.5 9.0 54.9 9.0 55.3C9.0 55.7 9.0 56.1 9.0 56.6C9.0 57.0 9.0 57.4 9.0 57.8C9.0 58.2 9.0 58.6 9.0 59.1C9.0 59.5 9.0 59.9 9.0 60.3C9.0 60.7 9.0 61.1 9.0 61.6C9.0 62.0 9.0 62.4 9.0 62.8C9.0 63.2 9.0 63.7 9.0 64.1C9.0 64.5 8.9 64.9 9.0 65.3C9.0 65.7 9.0 66.1 9.2 66.5C9.4 66.8 9.7 67.1 10.0 67.4C10.3 67.7 10.5 68.0 10.9 68.2C11.2 68.4 11.5 68.6 11.9 68.7C12.3 68.8 12.7 68.8 13.1 68.8C13.5 68.8 13.9 68.8 14.3 68.6C14.6 68.5 14.9 68.2 15.2 67.9C15.6 67.7 15.9 67.4 16.2 67.1C16.5 66.8 16.8 66.5 17.0 66.2C17.3 65.9 17.6 65.6 17.9 65.4C18.2 65.1 18.5 64.8 18.8 64.5C19.1 64.2 19.4 63.8 19.7 63.6C20.0 63.3 20.4 63.1 20.7 63.0C21.0 62.8 21.4 62.6 21.7 62.4C22.1 62.2 22.3 61.9 22.7 61.6C23.0 61.4 23.3 61.2 23.6 61.0C24.0 60.8 24.3 60.6 24.7 60.5C25.0 60.3 25.4 60.1 25.7 59.9C26.1 59.8 26.4 59.6 26.8 59.4C27.1 59.2 27.4 59.1 27.8 59.0C28.2 58.8 28.6 58.8 29.0 58.7C29.3 58.6 29.7 58.4 30.0 58.3C30.4 58.1 30.7 58.0 31.1 57.9C31.5 57.8 31.9 57.8 32.4 57.8C32.8 57.8 33.2 57.9 33.6 57.8C34.0 57.8 34.4 57.6 34.7 57.4C35.1 57.3 35.4 57.1 35.8 57.0C36.1 56.9 36.6 56.9 37.0 56.8C37.4 56.8 37.8 56.8 38.1 56.6C38.4 56.4 38.7 56.0 38.9 55.7C39.2 55.4 39.3 55.0 39.5 54.7C39.6 54.3 39.8 54.0 39.8 53.6C39.9 53.2 39.9 52.7 39.8 52.3C39.8 51.9 39.7 51.6 39.5 51.2C39.3 50.9 39.0 50.6 38.7 50.3C38.4 50.0 38.2 49.7 37.9 49.4C37.6 49.1 37.3 48.8 37.0 48.5C36.7 48.2 36.4 47.9 36.1 47.6C35.8 47.3 35.5 47.0 35.2 46.7C34.9 46.4 34.6 46.1 34.3 45.8C34.0 45.5 33.7 45.2 33.5 45.0C33.2 44.7 32.9 44.4 32.6 44.1C32.3 43.8 32.0 43.5 31.7 43.2C31.4 42.9 31.1 42.6 30.8 42.3C30.5 42.0 30.2 41.7 29.9 41.4C29.6 41.1 29.3 40.8 29.0 40.5C28.7 40.2 28.4 39.9 28.1 39.6C27.8 39.3 27.5 39.0 27.2 38.7C27.0 38.5 26.7 38.2 26.4 37.9C26.1 37.6 25.8 37.3 25.5 37.0C25.2 36.7 24.9 36.4 24.6 36.1C24.3 35.8 24.0 35.5 23.7 35.2C23.4 34.9 23.1 34.6 22.8 34.3C22.5 34.0 22.2 33.7 21.9 33.4C21.6 33.1 21.3 32.8 21.0 32.5C20.7 32.2 20.5 32.0 20.2 31.7C19.9 31.4 19.6 31.1 19.3 30.8C19.0 30.5 18.7 30.2 18.3 30.0C18.0 29.7 17.7 29.4 17.4 29.2C17.1 29.0 16.7 28.9 16.4 28.7C16.0 28.5 15.7 28.2 15.4 28.0C15.1 27.7 14.8 27.4 14.5 27.2C14.1 27.1 13.7 27.0 13.3 27.0C12.9 26.9 12.5 26.9 12.1 27.0Z" fill="#FFFFFF"/></svg>`,
    mano: w => `<svg width="${w}" height="${w}" viewBox="0 0 96 96" style="position:absolute;left:0;top:0;z-index:40;filter:drop-shadow(0 12px 18px rgba(0,0,0,.5))"><path d="M35.2 19.0C34.8 19.0 34.4 19.1 34.1 19.2C33.7 19.3 33.4 19.5 33.0 19.7C32.7 19.9 32.3 20.1 32.0 20.4C31.7 20.6 31.5 20.9 31.2 21.2C30.9 21.5 30.7 21.8 30.5 22.2C30.3 22.5 30.2 22.9 30.1 23.2C29.9 23.6 29.8 24.0 29.7 24.3C29.6 24.7 29.6 25.1 29.6 25.5C29.6 25.9 29.6 26.4 29.6 26.8C29.6 27.2 29.6 27.6 29.6 28.0C29.6 28.5 29.6 28.9 29.6 29.3C29.6 29.7 29.6 30.1 29.6 30.5C29.6 31.0 29.6 31.4 29.6 31.8C29.6 32.2 29.6 32.6 29.6 33.0C29.6 33.5 29.6 33.9 29.6 34.3C29.6 34.7 29.6 35.1 29.6 35.5C29.6 36.0 29.6 36.4 29.6 36.8C29.6 37.2 29.6 37.6 29.6 38.0C29.6 38.5 29.6 38.9 29.6 39.3C29.6 39.7 29.6 40.1 29.6 40.5C29.6 41.0 29.6 41.4 29.6 41.8C29.6 42.2 29.6 42.6 29.6 43.0C29.6 43.5 29.5 43.8 29.5 44.2C29.4 44.7 29.5 45.1 29.5 45.5C29.4 45.9 29.2 46.3 29.0 46.6C28.7 46.8 28.3 46.9 27.9 47.0C27.5 47.0 27.2 46.7 26.8 46.7C26.4 46.6 26.0 46.4 25.6 46.4C25.2 46.3 24.8 46.3 24.4 46.3C24.0 46.3 23.6 46.4 23.2 46.5C22.8 46.5 22.4 46.6 22.1 46.7C21.7 46.9 21.4 47.0 21.0 47.2C20.7 47.5 20.4 47.7 20.1 48.0C19.8 48.2 19.5 48.6 19.3 48.9C19.1 49.2 18.9 49.5 18.7 49.9C18.5 50.2 18.4 50.6 18.3 51.0C18.2 51.4 18.1 51.7 18.1 52.1C18.1 52.5 18.2 52.9 18.2 53.3C18.3 53.7 18.3 54.1 18.4 54.5C18.5 54.9 18.7 55.2 18.8 55.6C19.0 55.9 19.1 56.3 19.4 56.6C19.6 56.9 19.9 57.2 20.2 57.5C20.4 57.8 20.7 58.1 20.9 58.4C21.2 58.7 21.5 59.0 21.8 59.3C22.1 59.6 22.4 59.9 22.7 60.2C23.0 60.5 23.3 60.8 23.6 61.1C23.9 61.4 24.2 61.7 24.5 62.0C24.8 62.3 25.1 62.6 25.4 62.9C25.7 63.2 26.0 63.5 26.3 63.8C26.6 64.1 26.8 64.3 27.1 64.6C27.4 64.9 27.7 65.2 28.0 65.5C28.3 65.8 28.6 66.1 28.9 66.4C29.2 66.7 29.5 67.0 29.8 67.3C30.1 67.6 30.4 67.9 30.7 68.2C31.0 68.5 31.3 68.8 31.6 69.1C31.9 69.4 32.2 69.7 32.4 69.9C32.7 70.2 33.0 70.6 33.3 70.8C33.6 71.1 33.9 71.4 34.3 71.6C34.6 71.9 34.9 72.1 35.2 72.3C35.5 72.6 35.9 72.8 36.2 73.0C36.5 73.1 36.9 73.3 37.3 73.4C37.6 73.5 38.0 73.6 38.4 73.8C38.7 73.9 39.1 74.0 39.5 74.1C39.9 74.2 40.2 74.3 40.6 74.3C41.0 74.4 41.4 74.4 41.8 74.5C42.2 74.5 42.7 74.5 43.1 74.5C43.5 74.5 43.9 74.5 44.3 74.5C44.8 74.5 45.2 74.5 45.6 74.5C46.0 74.4 46.4 74.4 46.8 74.3C47.2 74.3 47.6 74.3 48.0 74.2C48.4 74.2 48.8 74.1 49.2 74.0C49.5 73.9 49.9 73.8 50.3 73.7C50.7 73.6 51.0 73.5 51.4 73.4C51.8 73.3 52.1 73.1 52.5 72.9C52.8 72.8 53.2 72.6 53.5 72.4C53.8 72.2 54.2 72.0 54.5 71.8C54.8 71.6 55.1 71.3 55.4 71.1C55.8 70.8 56.0 70.5 56.3 70.2C56.6 69.9 56.9 69.6 57.2 69.3C57.5 69.0 57.8 68.7 58.1 68.4C58.4 68.1 58.7 67.8 58.9 67.5C59.1 67.2 59.4 66.9 59.6 66.5C59.8 66.2 60.0 65.9 60.2 65.5C60.4 65.2 60.6 64.9 60.8 64.5C60.9 64.2 61.1 63.8 61.2 63.5C61.4 63.1 61.5 62.8 61.6 62.4C61.8 62.0 61.9 61.7 62.0 61.3C62.1 60.9 62.2 60.6 62.3 60.2C62.4 59.8 62.5 59.4 62.6 59.0C62.6 58.6 62.7 58.2 62.7 57.8C62.7 57.4 62.8 57.0 62.8 56.6C62.9 56.2 62.8 55.8 62.8 55.4C62.8 55.0 62.8 54.5 62.8 54.1C62.8 53.7 62.8 53.3 62.8 52.9C62.8 52.5 62.8 52.0 62.8 51.6C62.8 51.2 62.8 50.8 62.8 50.4C62.8 50.0 62.8 49.5 62.8 49.1C62.8 48.7 62.8 48.3 62.8 47.9C62.8 47.5 62.8 47.0 62.8 46.6C62.8 46.2 62.8 45.8 62.8 45.4C62.8 45.0 62.8 44.5 62.8 44.1C62.7 43.7 62.7 43.4 62.6 43.0C62.5 42.6 62.5 42.2 62.3 41.8C62.2 41.5 62.0 41.1 61.8 40.8C61.7 40.4 61.5 40.1 61.3 39.8C61.1 39.4 60.9 39.1 60.6 38.8C60.4 38.5 60.1 38.1 59.9 37.9C59.6 37.6 59.2 37.3 58.9 37.1C58.6 36.8 58.3 36.6 58.0 36.3C57.6 36.1 57.3 36.0 56.9 35.8C56.6 35.6 56.2 35.5 55.9 35.3C55.5 35.2 55.2 35.1 54.8 35.0C54.4 34.8 54.0 34.7 53.7 34.7C53.3 34.6 52.9 34.5 52.5 34.5C52.1 34.4 51.7 34.4 51.3 34.3C50.9 34.2 50.5 34.1 50.2 34.0C49.8 33.9 49.4 33.8 49.1 33.7C48.7 33.6 48.3 33.5 47.9 33.5C47.5 33.4 47.1 33.4 46.7 33.3C46.3 33.3 45.9 33.2 45.6 33.1C45.2 33.0 44.8 32.9 44.5 32.7C44.1 32.6 43.7 32.4 43.4 32.2C43.2 31.9 43.0 31.5 42.8 31.2C42.7 30.8 42.6 30.4 42.6 30.0C42.5 29.6 42.6 29.2 42.6 28.8C42.6 28.4 42.6 28.0 42.6 27.5C42.6 27.1 42.6 26.7 42.6 26.3C42.6 25.9 42.6 25.4 42.6 25.0C42.5 24.6 42.4 24.3 42.3 23.9C42.2 23.5 42.2 23.1 42.0 22.8C41.9 22.4 41.7 22.1 41.5 21.7C41.3 21.4 41.0 21.1 40.7 20.8C40.4 20.5 40.1 20.2 39.8 20.0C39.4 19.8 39.1 19.6 38.7 19.5C38.4 19.3 38.0 19.2 37.7 19.1C37.3 19.0 36.9 19.0 36.5 19.0C36.0 18.9 35.6 18.9 35.2 19.0Z" fill="#0A0E27"/><path d="M35.1 22.0C34.7 22.0 34.3 22.2 34.0 22.5C33.7 22.7 33.4 23.0 33.2 23.3C33.0 23.7 33.0 24.1 33.0 24.5C32.9 24.9 33.0 25.3 33.0 25.7C33.0 26.2 33.0 26.6 33.0 27.0C33.0 27.4 33.0 27.8 33.0 28.3C33.0 28.7 33.0 29.1 33.0 29.5C33.0 29.9 33.0 30.3 33.0 30.8C33.0 31.2 33.0 31.6 33.0 32.0C33.0 32.4 33.0 32.9 33.0 33.3C33.0 33.7 33.0 34.1 33.0 34.5C33.0 35.0 33.0 35.4 33.0 35.8C33.0 36.2 33.0 36.6 33.0 37.1C33.0 37.5 33.0 37.9 33.0 38.3C33.0 38.7 33.0 39.2 33.0 39.6C33.0 40.0 33.0 40.4 33.0 40.8C33.0 41.2 33.0 41.7 33.0 42.1C33.0 42.5 33.0 42.9 33.0 43.3C33.0 43.8 33.0 44.2 33.0 44.6C33.0 45.0 33.0 45.4 33.0 45.9C33.0 46.3 33.0 46.7 33.0 47.1C33.0 47.5 33.0 48.0 33.0 48.4C33.0 48.8 33.0 49.2 33.0 49.6C33.0 50.0 33.0 50.5 33.0 50.9C33.0 51.3 33.0 51.7 33.0 52.1C33.0 52.6 33.0 53.0 33.0 53.4C32.9 53.8 32.7 54.3 32.5 54.5C32.2 54.7 31.7 54.7 31.3 54.6C31.0 54.5 30.7 54.2 30.4 53.9C30.1 53.6 29.8 53.3 29.5 53.0C29.2 52.7 28.9 52.4 28.6 52.1C28.3 51.8 28.0 51.5 27.7 51.2C27.4 50.9 27.1 50.6 26.8 50.3C26.5 50.0 26.2 49.7 25.9 49.5C25.6 49.3 25.2 49.2 24.8 49.1C24.5 49.0 24.0 49.0 23.7 49.1C23.3 49.2 23.0 49.5 22.7 49.7C22.4 50.0 22.1 50.3 21.8 50.6C21.6 50.9 21.3 51.2 21.1 51.5C21.0 51.9 21.0 52.3 21.0 52.7C21.1 53.0 21.3 53.4 21.4 53.8C21.6 54.1 21.8 54.5 21.9 54.8C22.1 55.2 22.3 55.5 22.5 55.8C22.7 56.2 23.0 56.5 23.3 56.8C23.6 57.1 23.9 57.4 24.2 57.7C24.5 58.0 24.8 58.3 25.1 58.6C25.3 58.8 25.6 59.1 25.9 59.4C26.2 59.7 26.5 60.0 26.8 60.3C27.1 60.6 27.4 60.9 27.7 61.2C28.0 61.5 28.3 61.8 28.6 62.1C28.9 62.4 29.2 62.7 29.5 63.0C29.8 63.3 30.1 63.6 30.4 63.9C30.7 64.2 31.0 64.5 31.3 64.8C31.6 65.1 31.9 65.4 32.2 65.7C32.5 66.0 32.8 66.3 33.1 66.6C33.4 66.9 33.6 67.1 33.9 67.4C34.2 67.7 34.5 68.1 34.8 68.3C35.1 68.6 35.4 68.9 35.8 69.1C36.1 69.4 36.4 69.6 36.8 69.8C37.1 70.0 37.4 70.1 37.8 70.3C38.1 70.5 38.5 70.6 38.9 70.7C39.3 70.8 39.7 70.8 40.1 70.8C40.5 70.9 40.9 71.0 41.2 71.1C41.6 71.2 41.9 71.4 42.3 71.6C42.7 71.7 43.0 71.8 43.4 71.8C43.8 71.9 44.3 71.9 44.7 71.8C45.1 71.8 45.4 71.5 45.8 71.4C46.1 71.2 46.5 71.0 46.9 71.0C47.2 70.9 47.7 70.9 48.1 70.8C48.5 70.8 48.9 70.9 49.3 70.8C49.7 70.8 50.1 70.7 50.5 70.6C50.8 70.4 51.2 70.2 51.5 70.0C51.8 69.9 52.2 69.7 52.5 69.5C52.9 69.3 53.2 69.0 53.5 68.7C53.8 68.4 54.1 68.2 54.4 67.9C54.7 67.6 55.0 67.3 55.3 67.0C55.6 66.7 55.8 66.4 56.1 66.1C56.3 65.8 56.5 65.4 56.7 65.1C56.9 64.7 57.1 64.4 57.3 64.1C57.6 63.8 57.8 63.4 58.0 63.1C58.3 62.8 58.6 62.5 58.7 62.1C58.8 61.8 58.8 61.3 58.8 60.9C58.9 60.5 58.9 60.1 59.0 59.7C59.1 59.3 59.3 59.0 59.5 58.7C59.6 58.3 59.8 58.0 59.8 57.6C59.9 57.2 59.8 56.7 59.8 56.3C59.8 55.9 59.8 55.5 59.8 55.1C59.8 54.6 59.8 54.2 59.8 53.8C59.8 53.4 59.8 53.0 59.8 52.5C59.8 52.1 59.8 51.7 59.8 51.3C59.8 50.9 59.8 50.4 59.8 50.0C59.8 49.6 59.8 49.2 59.8 48.8C59.8 48.4 59.8 47.9 59.8 47.5C59.8 47.1 59.8 46.7 59.8 46.3C59.8 45.8 59.9 45.4 59.8 45.0C59.8 44.6 59.8 44.2 59.7 43.8C59.6 43.4 59.4 43.1 59.2 42.7C59.1 42.4 58.9 42.0 58.7 41.7C58.5 41.4 58.3 41.0 58.1 40.7C57.8 40.4 57.6 40.1 57.3 39.8C57.0 39.5 56.7 39.2 56.3 39.0C56.0 38.7 55.8 38.4 55.4 38.2C55.1 38.0 54.6 38.0 54.3 38.0C53.9 37.9 53.4 37.9 53.0 37.8C52.7 37.7 52.3 37.6 51.9 37.5C51.6 37.3 51.2 37.2 50.8 37.1C50.5 37.0 50.0 37.0 49.6 37.0C49.2 36.9 48.8 37.0 48.4 37.0C48.0 36.9 47.6 36.8 47.3 36.6C46.9 36.5 46.6 36.2 46.2 36.1C45.8 36.0 45.4 36.0 45.0 36.0C44.6 35.9 44.2 36.0 43.8 36.0C43.4 35.9 43.0 35.8 42.6 35.7C42.2 35.6 41.9 35.5 41.5 35.3C41.2 35.1 40.8 34.9 40.5 34.7C40.3 34.4 40.1 34.0 40.0 33.6C39.8 33.3 39.9 32.8 39.8 32.4C39.8 32.0 39.8 31.6 39.8 31.2C39.8 30.8 39.8 30.3 39.8 29.9C39.8 29.5 39.8 29.1 39.8 28.7C39.8 28.2 39.8 27.8 39.8 27.4C39.8 27.0 39.9 26.6 39.8 26.1C39.8 25.7 39.8 25.3 39.7 24.9C39.6 24.6 39.5 24.2 39.2 23.9C39.0 23.6 38.7 23.3 38.4 23.0C38.1 22.8 37.8 22.4 37.5 22.2C37.1 22.1 36.7 22.0 36.3 22.0C35.9 21.9 35.5 21.9 35.1 22.0Z" fill="#FFFFFF"/></svg>`,
  };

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
      <div style="position:absolute;left:44px;right:140px;top:110px;height:80px;line-height:80px;font-size:${Math.min(54, Math.floor(460 / Math.max(1, String(app).replace(/\*/g, "").length * .62)))}px;font-weight:900;color:#fff;white-space:nowrap;overflow:hidden">${claves(app)}</div>
      <img src="assets/logo.jpeg" style="position:absolute;right:40px;top:100px;width:80px;height:80px;border-radius:22px"></div></div>`);
    const pant = tel.firstElementChild;
    const els = filas.slice(0, 6).map(([nom, est], i) => {
      const ok = String(est || "").startsWith("ok:"), txt = String(est || "").replace(/^ok:/, "");
      return nuevo(pant, `<div class="k-fila" style="top:${220 + i * 136}px"><div class="k-av" ${ok ? 'style="background:#FACC15"' : ""}></div><div class="k-nom" style="font-size:${Math.max(24, Math.min(36, Math.floor((440 - (txt ? txt.length * 17 + 66 : 0)) / Math.max(1, String(nom).replace(/\*/g, "").length * .58))))}px">${claves(nom)}</div>${txt ? `<div class="k-est ${ok ? "ok" : ""}">${claves(txt)}</div>` : ""}</div>`);
    });
    tl.fromTo(tel, { y: 1300, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: .8, ease: "back.out(1.3)" }, t);
    if (girar) tl.fromTo(tel, { rotationY: -30, rotationX: 14, transformPerspective: 1800 }, { rotationY: -8, rotationX: 4, duration: 3, ease: "sine.inOut" }, t);
    if (els.length) tl.fromTo(els, { x: 140, autoAlpha: 0 }, { x: 0, autoAlpha: 1, duration: .45, stagger: .06, ease: "expo.out" }, t + .35);
    return { el: tel, pantalla: pant, filas: els };
  }

  /* Cursor que llega en curva a `objetivo`, presiona (se hunde y rebota), deja una onda y se va. Devuelve el segundo del toque. */
  function toca(tl, objetivo, t, { llegada = .8, desde = [1150, 1900] } = {}) {
    objetivo = elDe(objetivo);
    const r = enCuadro(objetivo), cx0 = /translateX\(-50%\)/.test(objetivo.getAttribute("style") || "") ? r.w / 2 : 0, x = r.x - cx0 + r.w * .72, y = r.y + r.h * .5;
    const cur = nuevo(raiz(), CURSOR.flecha(160));
    const onda = nuevo(raiz(), `<div style="position:absolute;left:${x - 20}px;top:${y - 20}px;width:40px;height:40px;border-radius:50%;border:8px solid #FACC15;z-index:39"></div>`);
    gsap.set(cur, { x: desde[0], y: desde[1], autoAlpha: 0 }); gsap.set(onda, { autoAlpha: 0 });
    const toque = t + llegada;
    tl.set(cur, { autoAlpha: 1 }, t);
    tl.to(cur, { motionPath: { path: [{ x: desde[0], y: desde[1] }, { x: (desde[0] + x) / 2 + 120, y: (desde[1] + y) / 2 }, { x: x - 15, y: y - 45 }], curviness: 1.4 }, duration: llegada, ease: "power3.inOut" }, t);
    tl.to(cur, { scale: .85, duration: .1, yoyo: true, repeat: 1, transformOrigin: "15px 45px" }, toque - .05);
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
    const el = nuevo(caja, `<div data-layout-allow-occlusion style="position:absolute;left:30px;right:30px;bottom:40px;height:120px;border-radius:36px;background:#FACC15;color:#0A0E27;font-size:40px;font-weight:900;display:flex;align-items:center;gap:24px;padding:0 34px;z-index:5">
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
    const barra = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:90px;top:${top}px;box-sizing:border-box;width:900px;height:140px;border-radius:70px;padding:0 50px;display:flex;align-items:center;gap:30px;font-size:${Math.max(30, Math.min(48, Math.round(1300 / Math.max(1, consulta.length))))}px;font-weight:700;color:#fff;z-index:20;white-space:nowrap;overflow:hidden">${icono("lupa", 62, C.amarillo, 2.6)}<span></span></div>`);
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
    if (!Array.isArray(palabras) && Array.isArray(t)) [palabras, t] = [t, palabras];   // Lia a veces las pone como el resto del KIT: (tl, n, t, lista)
    if (!Array.isArray(palabras)) throw new Error("KIT.notas(tl, n, palabras, t, dur): «palabras» debe ser una lista, por ejemplo [\"Debe\",\"¿Pagó?\"]");
    const caja = escena(donde);
    const capa = nuevo(caja, `<div data-layout-allow-overflow style="position:absolute;inset:0;perspective:1200px;z-index:2"></div>`);
    return palabras.map((p, i) => {
      const nota = nuevo(capa, `<div class="k-nota" data-layout-allow-overflow style="background:${["#fff", C.amarillo, C.dorado][i % 3]}">${claves(p)}</div>`);
      const x = (rnd(i + 21) - .5) * 1400, y = (rnd(i + 41) - .5) * 1500 + 120, r = (rnd(i + 61) - .5) * 70, z0 = -1900 + rnd(i + 11) * 1300;
      const ti = t + rnd(i + 8) * .25;
      tl.fromTo(nota, { x, y, z: z0, rotation: r }, { z: z0 + 1900 + rnd(i + 3) * 1400, rotation: r + (rnd(i) - .5) * 160, duration: dur, ease: "power1.in" }, ti);
      tl.fromTo(nota, { filter: "blur(10px)", autoAlpha: 0 }, { filter: "blur(0px)", autoAlpha: 1, duration: Math.min(.5, dur * .3), ease: "power2.out" }, ti);   // se leen desde el principio, no solo al final
      tl.to(nota, { autoAlpha: 0, duration: dur * .14, ease: "none" }, ti + dur * .8);                    // y se van antes de tapar el título
      return nota;
    });
  }

  /* Panel de vidrio con anillo que se llena, barras que crecen y al final núcleo + check + estallido de chispas. */
  function anillo(tl, donde, t, { lleno = 1.9, etiqueta = "En vivo", top = 520 } = {}) {
    const caja = escena(donde), id = uid("arco"), idn = uid("nuc"), idc = uid("chk");
    const panel = nuevo(caja, `<div class="k-vidrio" style="position:absolute;left:90px;top:${top}px;box-sizing:border-box;width:900px;height:980px;border-radius:60px;padding:60px">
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
    const r = enCuadro(panel);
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
    if (!Array.isArray(items) && Array.isArray(t)) [items, t] = [t, items];            // Lia a veces las pone como el resto del KIT: (tl, n, t, lista)
    if (!Array.isArray(items)) throw new Error("KIT.carrusel(tl, n, items, t, opciones): «items» debe ser una lista, por ejemplo [[\"Pagos\",\"moneda\"]]");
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

  window.KIT = { C, CURSOR, rnd, icono, ajustar, ajustarTodo, posicion, enCuadro, fondo, titular, telefono, toca, estado, exito, notificacion, buscador, notas, anillo, chispas, carrusel, sacudir, destello, profundidad, contador, escena, nuevo };
})();
