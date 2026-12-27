"""Motor 3 de JDT: Reels que Lia escribe en HTML + GSAP y se renderizan con HyperFrames (pedido del dueño, 2026-12-16).

Lia manda en el guion de la propuesta un documento HTML ("hyperframes": "<!doctype html>...") con:
  - un elemento raíz  data-composition-id="main"  (el lienzo de 1080x1920);
  - una escena por cada escena del guion MENOS el cierre, marcada con  data-escena="1", "2", ...;
  - una línea de tiempo GSAP en pausa registrada en  window.__timelines["main"].
Ella NO escribe tiempos fijos, audio, marca ni cierre: este script los pone.
  - Tiempos: cuando ya existe la voz, cada escena dura lo que dura su frase. Se escriben data-start / data-duration
    en cada data-escena y se publica  window.JDT = {escenas: [{inicio, duracion}, ...], duracion}  antes de su código,
    para que posicione los tweens con  JDT.escenas[i].inicio + x.
  - Cierre: se monta siempre compositions/cierre.html (el mismo para todos los Reels) con el texto del guion.
  - Audio: la mezcla de voz + música (oficina_render.poner_musica) o, si no hay, la voz sola.
  - GSAP y sus plugins vienen del repo (hyperframes/plantilla/assets): la página no descarga nada de internet.

Revisión antes de renderizar (sus errores vuelven a Lia, como los de la caja de Python):
  - nada de red (http/https, fetch, XMLHttpRequest, WebSocket, iframes, <link>, scripts de fuera);
  - determinista (sin Date, Math.random, setTimeout, requestAnimationFrame);
  - colores de la marca (azul marino, amarillo/dorado, blancos y grises);
  - estructura (raíz, escenas, línea de tiempo registrada), y luego `hyperframes lint`;
  - que cada KIT.algo exista en el KIT (uno inventado rompe el script y se cae el video entero, cierre incluido).

Uso:
    python3 hyperframes_render.py guion.json [--salida video.mp4] [--sin-audio]   -> renderiza
    python3 hyperframes_render.py guion.json --revisar                           -> {"ok":..., "errores":[...]}
"""
from __future__ import annotations

import colorsys
import difflib
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))
import estudio  # noqa: E402
PLANTILLA = CARPETA / "hyperframes" / "plantilla"
VERSION = "0.10.46"
W, H, FPS = 1080, 1920, 30
MAX_HTML = 32_000          # el HTML viaja en el client_payload de GitHub (tope ~60 000 en total)
PLUGINS = ["SplitText", "DrawSVGPlugin", "MorphSVGPlugin", "MotionPathPlugin", "Physics2DPlugin", "TextPlugin",
           "ScrambleTextPlugin", "CustomEase", "CustomWiggle", "CustomBounce", "Flip"]

# (patrón, motivo) — lo que el HTML de Lia no puede traer
PROHIBIDO = [
    (r"https?://", "no uses direcciones de internet (http/https): todo lo que necesitas ya está en assets/"),
    (r"""(?:src|href)\s*=\s*["']\s*//""", "no uses direcciones de internet (//...)"),
    (r"url\(\s*['\"]?\s*//", "no uses direcciones de internet en url(...)"),
    (r"\bfetch\s*\(", "fetch() no está permitido (la página no puede usar la red)"),
    (r"XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts", "la página no puede usar la red"),
    (r"\bimport\s*\(|<script[^>]*type\s*=\s*[\"']module", "no se pueden importar módulos"),
    (r"<\s*(iframe|object|embed|frame|base|meta\s+http-equiv)\b", "no uses iframe/object/embed/base"),
    (r"<\s*link\b", "no uses <link>: las fuentes y estilos de la marca ya vienen cargados"),
    (r"<\s*(audio|video)\b", "no pongas audio ni video: la voz y la música las pone el sistema"),
    (r"\bsrcdoc\b|document\.cookie|localStorage|sessionStorage|indexedDB|navigator\.", "esa API del navegador no está permitida"),
    (r"\beval\s*\(|new\s+Function\s*\(|\bFunction\s*\(", "eval/Function no están permitidos"),
    (r"Date\.now|new\s+Date\b|performance\.now", "nada de relojes reales (Date, performance.now): usa la línea de tiempo"),
    (r"Math\.random", "nada de Math.random: usa una semilla fija (por ejemplo Math.sin(i * 12.9898) * 43758.5 % 1)"),
    (r"\bsetTimeout\b|\bsetInterval\b|requestAnimationFrame", "nada de temporizadores: todo se anima con la línea de tiempo GSAP"),
    (r"""\b(?:gsap|tl)\s*\.\s*(?:to|from|fromTo)\s*\([^;]*\brepeat\s*:\s*-1""", "repeat: -1 (infinito) no está permitido: usa un número de repeticiones"),
    (r"\bgsap\s*\.\s*(?:to|from|fromTo)\s*\(", "gsap.to/from/fromTo fuera de la línea de tiempo NO se mueve en el video: usa tl.to(...) / tl.from(...) con su segundo"),
    (r"data-layout-(?:allow|ignore|check)|layout(?:Allow|Ignore)", "no marques tus elementos con data-layout-*: si un texto queda tapado o encimado, muévelo a su propia zona"),
]


# ---------------------------------------------------------------- colores
def _color_ok(r: float, g: float, b: float) -> bool:
    """Misma regla que render_html.fuera_de_paleta: vale lo gris/blanco/negro, el azul marino y el amarillo/dorado."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if s <= 0.38 or v <= 0.30:
        return True
    grados = h * 360
    return 28 <= grados <= 62 or 200 <= grados <= 252


def colores_fuera(html: str) -> list[str]:
    malos = []
    # «#d2a» puede ser un id (selector o querySelector), no un color: esos no cuentan.
    ids = {x.lower() for x in re.findall(r"""(?:\bid\s*=\s*|\.id\s*=\s*)["'`]([\w-]+)""", html)}
    for m in re.finditer(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b", html):
        hx = m.group(1)
        antes, despues = html[max(0, m.start() - 30):m.start()], html[m.end():m.end() + 3]
        if (hx.lower() in ids or re.match(r"\s*\{", despues) or re.match(r"[-\w]", despues)
                or re.search(r"""(?:\$\$?|querySelector(?:All)?|getElementById|closest|matches|\.(?:to|from|fromTo|set|create|toArray))\(\s*\[?\s*["'`][^"'`]*$""", antes)):
            continue
        if len(hx) == 3:
            hx = "".join(c * 2 for c in hx)
        r, g, b = (int(hx[i:i + 2], 16) for i in (0, 2, 4))
        if not _color_ok(r, g, b):
            malos.append("#" + m.group(1))
    for m in re.finditer(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})", html):
        r, g, b = (int(x) for x in m.groups())
        if not _color_ok(r, g, b):
            malos.append(m.group(0) + ")")
    for m in re.finditer(r"hsla?\(\s*(-?\d+(?:\.\d+)?)", html):
        grados = float(m.group(1)) % 360
        if not (28 <= grados <= 62 or 200 <= grados <= 252):
            malos.append(m.group(0) + "…)")
    nombres = re.findall(r"(?<![\w-])(red|green|blue|purple|violet|orange|pink|cyan|magenta|lime|teal|indigo|crimson|tomato)(?![\w-])", html)
    malos += sorted(set(n for n in nombres if re.search(rf"[:,(]\s*{n}\b", html)))
    return sorted(set(malos))


# ---------------------------------------------------------------- revisión
def componentes_kit() -> set[str]:
    """Nombres que exporta el KIT (window.KIT = {...} en jdt-kit.js y Object.assign(K, {...}) en las tandas)."""
    nombres: set[str] = set()
    for k in KITS:
        texto = (PLANTILLA / "assets" / k).read_text(encoding="utf-8")
        for bloque in re.findall(r"(?:window\.KIT\s*=|Object\.assign\(\s*K\s*,)\s*\{([^}]*)\}", texto):
            nombres.update(re.findall(r"[A-Za-z_$][\w$]*", bloque))
    return nombres


def kit_inexistente(codigo: str) -> list[str]:
    """KIT.algo que Lia usa y no existe: si llega al render, el script revienta y se cae todo el video (cierre incluido)."""
    validos = componentes_kit()
    errores = []
    for nombre in sorted(set(re.findall(r"\bKIT\s*\.\s*([A-Za-z_$][\w$]*)", codigo)) - validos):
        parecidos = difflib.get_close_matches(nombre, sorted(validos), n=3, cutoff=.5)
        pista = f"¿quisiste decir {', '.join('KIT.' + p for p in parecidos)}?" if parecidos else \
            "usa uno de la lista del KIT o arma ese elemento tú misma con HTML y CSS"
        errores.append(f"KIT.{nombre} no existe en el KIT: {pista}")
    return errores


def escenas_de(guion: dict) -> tuple[list[dict], dict]:
    escenas = guion.get("escenas") or []
    return escenas[:-1], (escenas[-1] if escenas else {})


def animables(guion: dict) -> int:
    """Escenas que anima Lia: todas menos la de tipo «cierre» (igual que cuenta el worker)."""
    return sum(1 for e in (guion.get("escenas") or []) if (e or {}).get("tipo") != "cierre")


def revisar(html: str, n_escenas: int) -> list[str]:
    """Errores del HTML de Lia sin ejecutarlo. n_escenas = escenas del guion SIN el cierre."""
    if not isinstance(html, str) or not html.strip():
        return ["no trae el HTML de HyperFrames"]
    errores: list[str] = []
    if len(html) > MAX_HTML:
        errores.append(f"el HTML mide {len(html)} caracteres; el máximo es {MAX_HTML}. Hazlo más corto")
    sin_comentarios = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    for patron, motivo in PROHIBIDO:
        m = re.search(patron, sin_comentarios, flags=re.I if patron.startswith(("<", "(?:src", "url")) or "<" in patron[:6] else 0)
        if m:
            linea = sin_comentarios[:m.start()].count("\n") + 1
            errores.append(f"línea ~{linea}: {motivo} («{m.group(0)[:40]}»)")
    for m in re.finditer(r"<script\b[^>]*\bsrc\s*=\s*[\"']([^\"']+)", sin_comentarios, flags=re.I):
        errores.append(f"no cargues scripts ({m.group(1)}): GSAP y sus plugins ya vienen cargados")
    for m in re.finditer(r"(?:src|href)\s*=\s*[\"']([^\"']+)", sin_comentarios, flags=re.I):
        ruta = m.group(1).strip()
        if ruta.startswith(("#", "data:image/svg")):
            continue
        if ruta not in ("assets/logo.jpeg",) and not re.fullmatch(r"assets/[\w.-]+\.(?:png|jpe?g|svg|webp)", ruta):
            errores.append(f"«{ruta}»: solo puedes usar archivos de assets/ (por ejemplo assets/logo.jpeg)")
    if not re.search(r"data-composition-id\s*=\s*[\"']main[\"']", html):
        errores.append('falta el elemento raíz con data-composition-id="main"')
    if not re.search(r"""__timelines\s*\[\s*["']main["']\s*\]\s*=""", html):
        errores.append('falta registrar la línea de tiempo: window.__timelines["main"] = tl')
    if re.search(r"gsap\.timeline\s*\(\s*\)", html) or (re.search(r"gsap\.timeline\s*\(", html) and not re.search(r"paused\s*:\s*true", html)):
        errores.append("la línea de tiempo debe crearse en pausa: gsap.timeline({ paused: true })")
    marcas = re.findall(r"data-escena\s*=\s*[\"'](\d+)[\"']", html)
    esperadas = [str(i) for i in range(1, n_escenas + 1)]
    for e in esperadas:
        if marcas.count(e) == 0:
            errores.append(f'falta la escena {e}: marca su contenedor con data-escena="{e}"')
        elif marcas.count(e) > 1:
            errores.append(f'data-escena="{e}" aparece {marcas.count(e)} veces; debe ser una sola')
    extra = sorted(set(marcas) - set(esperadas), key=int)
    if extra:
        errores.append(f"sobran escenas {', '.join(extra)}: el guion tiene {n_escenas} escenas antes del cierre (el cierre lo pone el sistema)")
    errores += kit_inexistente(sin_comentarios)
    fuera = colores_fuera(sin_comentarios)
    if fuera:
        errores.append("colores fuera de la marca: " + ", ".join(fuera[:6]) +
                       ". Usa solo azul marino (#0A0E27, #131A3A, #2A3460), amarillo/dorado (#FACC15, #EAB308), blanco y gris (#94A3B8)")
    return errores[:12]


# ---------------------------------------------------------------- armado
def _poner_attrs(etiqueta: str, attrs: dict) -> str:
    """Quita de una etiqueta de apertura los atributos dados y los vuelve a poner con su nuevo valor."""
    for k in attrs:
        etiqueta = re.sub(rf"\s{k}\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", etiqueta)
    extra = "".join(f' {k}="{html_mod.escape(str(v), quote=True)}"' for k, v in attrs.items())
    return re.sub(r"\s*(/?)>$", lambda m: extra + m.group(1) + ">", etiqueta, count=1)


def _con_clase_clip(etiqueta: str) -> str:
    m = re.search(r"\sclass\s*=\s*([\"'])(.*?)\1", etiqueta)
    if not m:
        return re.sub(r"\s*>$", ' class="clip">', etiqueta, count=1)
    if "clip" in m.group(2).split():
        return etiqueta
    return etiqueta[:m.start(2)] + m.group(2) + " clip" + etiqueta[m.end(2):]


def raiz_primero(html: str) -> str:
    """HyperFrames toma como composición raíz el PRIMER elemento del <body>. Si Lia puso algo antes (un canvas, un
    contenedor que envuelve todo...), se envuelve todo el cuerpo en un raíz propio y su elemento queda como un div normal."""
    cuerpo = re.search(r"<body[^>]*>", html, flags=re.I)
    if not cuerpo:
        return html
    resto = html[cuerpo.end():]
    sin_ruido = re.sub(r"^(?:\s+|<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>)*", "", resto, flags=re.S | re.I)
    if re.match(r"<[a-zA-Z][\w-]*\b[^>]*data-composition-id\s*=\s*[\"']main[\"']", sin_ruido):
        return html
    fin = re.search(r"</body\s*>", html, flags=re.I)
    adentro = html[cuerpo.end():fin.start() if fin else len(html)]
    adentro = re.sub(r"""\sdata-composition-id\s*=\s*["']main["']""", ' data-jdt-raiz-de-lia="1"', adentro, count=1)
    envoltura = '<div id="jdt-raiz" data-composition-id="main" style="position:relative;width:1080px;height:1920px;overflow:hidden">'
    return html[:cuerpo.end()] + envoltura + adentro + "</div>" + (html[fin.start():] if fin else "")


def tiempos(durs: list[float]) -> list[dict]:
    out, t = [], 0.0
    for d in durs:
        out.append({"inicio": round(t, 3), "duracion": round(d, 3)})
        t += d
    return out


# Kits de componentes: primero el base y luego las tandas (jdt-kit-2.js, jdt-kit-3.js...).
KITS = ["jdt-kit.js"] + sorted((p.name for p in (PLANTILLA / "assets").glob("jdt-kit-*.js")),
                               key=lambda n: int(re.sub(r"\D", "", n) or 0))


def con_textos(marcas: list[dict], escenas: list[dict] | None) -> list[dict]:
    """Agrega a cada escena su texto y su voz: Lia escribe E[2].texto y, si no existe, en pantalla sale «undefined»."""
    escenas = escenas or []
    return [{**m, "texto": str((e or {}).get("texto") or ""), "voz": str((e or {}).get("voz") or "")}
            for m, e in zip(marcas, [*escenas, *[{}] * max(0, len(marcas) - len(escenas))])]


def armar(html: str, durs: list[float], cierre: dict, audio: str | None, escenas: list[dict] | None = None, volumen: list[float] | None = None) -> str:
    """Pone en el HTML de Lia los tiempos reales (y el texto de cada escena), GSAP local, la marca, el audio y el cierre fijo."""
    t = tiempos(durs)
    total = round(sum(durs), 3)
    datos = json.dumps({"escenas": con_textos(t[:-1], escenas), "cierre": t[-1], "duracion": total, **({} if volumen is None else {"volumen": volumen})}).replace("</", "<\\/")
    plugins = "".join(f'<script src="assets/{p}.min.js"></script>' for p in PLUGINS)
    cabeza = (
        '<meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />'
        '<script src="assets/gsap.min.js"></script>' + plugins +
        f"<script>gsap.registerPlugin({', '.join(PLUGINS)});"
        f"window.JDT = {datos};"
        "window.__timelines = window.__timelines || {};</script>"
        + "".join(f'<script src="assets/{k}"></script>' for k in (KITS if volumen is None else KITS + estudio.ARCHIVOS)) +
        "<style>@font-face{font-family:\"Montserrat\";src:url(\"assets/Montserrat-Bold.ttf\");font-weight:700 900}"
        "@font-face{font-family:\"Montserrat\";src:url(\"assets/Montserrat-Regular.ttf\");font-weight:400}"
        "html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:#0A0E27}"
        ".clip{position:absolute;inset:0}"
        "#jdt-marca{position:absolute;left:80px;top:132px;z-index:60;display:flex;align-items:center;gap:16px;"
        "font:800 34px Montserrat,sans-serif;color:#fff}"
        "#jdt-marca i{width:24px;height:24px;border-radius:50%;background:#FACC15;box-shadow:0 0 24px rgba(250,204,21,.8)}"
        "#jdt-cierre{z-index:50}</style>"
    )
    html = re.sub(r"^\s*(?:<!--.*?-->\s*)*", "", html, flags=re.S)       # HyperFrames exige que empiece por <!doctype>
    if not re.match(r"<!doctype", html, flags=re.I) and re.match(r"<html", html, flags=re.I):
        html = "<!doctype html>" + html
    if re.search(r"<head[^>]*>", html, flags=re.I):
        html = re.sub(r"<head[^>]*>", lambda m: m.group(0) + cabeza, html, count=1, flags=re.I)
    elif re.search(r"<html[^>]*>", html, flags=re.I):
        html = re.sub(r"<html[^>]*>", lambda m: m.group(0) + "<head>" + cabeza + "</head>", html, count=1, flags=re.I)
    else:
        html = "<!doctype html><html lang=\"es\"><head>" + cabeza + "</head><body>" + html + "</body></html>"
    html = re.sub(r"<html(?![^>]*data-resolution)", '<html data-resolution="portrait"', html, count=1, flags=re.I)

    html = raiz_primero(html)
    raiz = re.search(r"<[a-zA-Z][\w-]*\b[^>]*data-composition-id\s*=\s*[\"']main[\"'][^>]*>", html)
    nueva = _poner_attrs(raiz.group(0), {"data-start": 0, "data-duration": total, "data-width": W, "data-height": H})
    # El cierre es SIEMPRE el mismo (regla del dueño): no se toma el texto que traiga el guion.
    variables = {"texto": "Hablemos de tu *proyecto*", "subtexto": "@technologicsjdt", "pie": "Te respondemos en menos de 24 horas"}
    fijo = (f'<div id="jdt-marca"><i></i>JDT TECHNOLOGICS</div>'
            f'<div id="jdt-cierre" class="clip" data-composition-id="cierre" data-composition-src="compositions/cierre.html" '
            f'data-start="{t[-1]["inicio"]}" data-duration="{t[-1]["duracion"]}" data-track-index="8" '
            f"data-variable-values='{html_mod.escape(json.dumps(variables, ensure_ascii=False), quote=False)}'></div>")
    if audio:
        fijo += f'<audio id="jdt-audio" src="{audio}" data-start="0" data-duration="{total}" data-track-index="9"></audio>'
    html = html[:raiz.start()] + nueva + fijo + html[raiz.end():]

    def escena(m):
        i = int(re.search(r"data-escena\s*=\s*[\"'](\d+)", m.group(0)).group(1)) - 1
        if not 0 <= i < len(t) - 1:
            return m.group(0)
        return _con_clase_clip(_poner_attrs(m.group(0), {"data-start": t[i]["inicio"], "data-duration": t[i]["duracion"], "data-track-index": 1}))
    html = re.sub(r"<[a-zA-Z][\w-]*\b[^>]*data-escena\s*=\s*[\"']\d+[\"'][^>]*>", escena, html)
    # Antes del primer <script> de Lia en el cuerpo: achicar los textos que no caben (con el DOM ya armado).
    cuerpo = re.search(r"<body[^>]*>", html, flags=re.I)
    if cuerpo:
        m = re.search(r"<script\b", html[cuerpo.end():], flags=re.I)
        if m:
            pos = cuerpo.end() + m.start()
            html = html[:pos] + "<script>KIT.ajustarTodo();</script>" + html[pos:]
    return html


def duraciones(guion: dict, audio: Path | None) -> list[float]:
    """Con voz: las mismas del motor Pillow (render_video.repartir). Sin voz: estimadas por el largo de cada frase."""
    escenas = guion.get("escenas") or []
    if audio and audio.exists():
        sys.path.insert(0, str(CARPETA))
        import render_video
        return render_video.repartir(guion, audio)
    durs = [float(e["duracion"]) if e.get("duracion") else max(1.8, len(str(e.get("voz", ""))) / 15 + 0.4) for e in escenas]
    if durs:
        durs[-1] = max(durs[-1], 3.2)
    return durs


def proyecto(guion: dict, destino: Path, audio: Path | None) -> tuple[Path, list[float]]:
    """Arma la carpeta del proyecto HyperFrames (plantilla + recursos + audio + index.html)."""
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(PLANTILLA, destino, ignore=shutil.ignore_patterns("node_modules", ".hyperframes", "renders"))
    assets = destino / "assets"
    for f in ("logo.jpeg",):
        shutil.copy2(CARPETA / "recursos" / f, assets / f)
    for f in (CARPETA / "recursos" / "fuentes").glob("Montserrat-*.ttf"):
        shutil.copy2(f, assets / f.name)
    rel, direccion, vol = None, guion.get("estudio"), None
    if direccion:                                         # JDT Estudio: bocas con la voz y sonidos de lo que se ve
        voz = CARPETA / str(guion.get("audio") or "")
        vol = estudio.volumen(voz if guion.get("audio") and voz.is_file() else audio)
        if audio and audio.exists() and not guion.get("efectos"):   # con sonidos reales ya vienen en la mezcla
            audio = estudio.efectos(direccion, duraciones(guion, audio), audio, destino / "assets" / "mezcla-estudio.mp3")
    if audio and audio.exists():
        rel = f"assets/audio{audio.suffix.lower()}"
        if audio.resolve() != (destino / rel).resolve():
            shutil.copy2(audio, destino / rel)
    durs = duraciones(guion, audio)
    _, cierre = escenas_de(guion)
    (destino / "index.html").write_text(armar(estudio.html(direccion) if direccion else guion["hyperframes"], durs, cierre, rel, escenas_de(guion)[0], vol), encoding="utf-8")
    return destino, durs


# ---------------------------------------------------------------- CLI de HyperFrames
def binario() -> list[str]:
    propio = PLANTILLA / "node_modules" / ".bin" / "hyperframes"
    if os.environ.get("HYPERFRAMES_BIN"):
        return [os.environ["HYPERFRAMES_BIN"]]
    if propio.exists():
        return [str(propio)]
    if shutil.which("npx"):
        return ["npx", "--yes", f"hyperframes@{VERSION}"]
    raise RuntimeError("No hay Node/HyperFrames instalado: corre `npm ci --prefix hyperframes/plantilla`")


def _entorno() -> dict:
    env = dict(os.environ, HYPERFRAMES_SKIP_SKILLS="1", HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", CI="1")
    for c in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium"):
        if Path(c).exists():
            env.setdefault("PUPPETEER_EXECUTABLE_PATH", c)
            env.setdefault("CHROME_PATH", c)
            break
    return env


def lint(carpeta: Path) -> list[str]:
    r = subprocess.run(binario() + ["lint", "--json"], cwd=carpeta, capture_output=True, text=True, errors="replace", env=_entorno(), timeout=240)
    try:
        datos = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        return [] if r.returncode == 0 else [f"hyperframes lint no respondió: {(r.stderr or r.stdout)[-300:]}"]
    return [f"{f.get('message', '')}" + (f" Arreglo: {f['fixHint']}" if f.get("fixHint") else "")
            for f in datos.get("findings", []) if f.get("severity") == "error"][:8]


CODIGOS_GRAVES = {"text_box_overflow", "canvas_overflow"}


CONTRASTE_ILEGIBLE = 1.5      # blanco sobre crema da 1,2: se rechaza aunque salga en un solo cuadro; lo demás, si se repite en 2 cuadros


def legibilidad(datos: dict, momentos: list[float] | None = None) -> list[str]:
    """Textos que no se leen: poco contraste con su fondo, o tapados / encimados por otro elemento (auditor de `hyperframes check`).
    Los tapados que solo aparecen en una muestra (entradas y salidas) ya vienen como «info» y no cuentan."""
    errores, vistos = [], set()
    def hallazgos(sec):
        v = datos.get(sec) or {}
        fs = v.get("findings", []) if isinstance(v, dict) else (v if isinstance(v, list) else [])
        if not momentos:
            return fs
        # Solo cuenta lo visto con la escena ya armada (los cuadros pedidos), no el primer cuadro ni entradas a medias.
        return [f for f in fs if any(abs(float(x) - m) < .06 for x in (f.get("times") or [f.get("time", -9)]) for m in momentos)]
    for f in hallazgos("contrast"):
        texto = re.sub(r"\s+", " ", str(f.get("text") or "")).strip()[:50]
        ratio = float(f.get("ratio") or 99)
        if (f.get("code") != "contrast_aa_failure" or len(texto) < 3 or "JDT TECHNOLOGICS" in texto
                or not (ratio < CONTRASTE_ILEGIBLE or len(f.get("times") or []) >= 2) or ("c", texto) in vistos):
            continue
        vistos.add(("c", texto))
        errores.append(f"el texto «{texto}» no se lee (contraste {ratio:.1f}:1, letra {f.get('fg')} sobre fondo {f.get('bg')}, en el segundo {f.get('time')}): "
                       "en escenas claras el texto va en azul marino #0A0E27, sobre fondos oscuros en blanco o amarillo")
    for f in hallazgos("layout"):
        if f.get("code") not in ("text_occluded", "content_overlap") or f.get("severity") != "error":
            continue
        texto = re.sub(r"\s+", " ", str(f.get("text") or "")).strip()[:50]
        if len(texto) < 3 or "JDT TECHNOLOGICS" in texto or ("o", texto) in vistos:
            continue
        vistos.add(("o", texto))
        que = "queda tapado por otro elemento" if f["code"] == "text_occluded" else "se encima con otro texto o componente"
        errores.append(f"el texto «{texto}» {que} en el segundo {f.get('time')}: dale su propia zona (otro top o una escena aparte), "
                       "no pongas dos componentes en el mismo sitio")
    return errores


CORTE_MAX = 24                # px que puede asomarse un panel por un lado; el anillo cortado de diciembre se salía 53


def cortados(datos: dict, momentos: list[float]) -> list[str]:
    """Paneles con texto que quedan cortados por la izquierda o la derecha con la escena ya quieta (en sus dos cuadros).
    No cuentan los fondos sin texto, los teléfonos que se asoman por abajo ni las bandas que cruzan de lado a lado."""
    errores, vistos = [], set()
    capa = datos.get("layout") or {}
    for f in (capa.get("findings") or []) if isinstance(capa, dict) else []:
        texto = re.sub(r"\s+", " ", str(f.get("text") or "")).strip()[:50]
        sobra = f.get("overflow") or {}
        izq, der = float(sobra.get("left") or 0), float(sobra.get("right") or 0)
        if (f.get("code") != "panel_out_of_canvas" or f.get("severity") not in ("warning", "error") or len(texto) < 3
                or max(izq, der) <= CORTE_MAX or (izq and der) or texto in vistos):
            continue
        tiempos_f = [float(x) for x in (f.get("times") or [f.get("time", -9)])]
        for i in range(0, len(momentos) - 1, 2):
            if all(any(abs(x - m) < .06 for x in tiempos_f) for m in momentos[i:i + 2]):
                vistos.add(texto)
                errores.append(f"escena {i // 2 + 1}: el panel «{texto}» queda cortado por la {'derecha' if der else 'izquierda'} ({max(izq, der):.0f} px fuera): "
                               "hazlo más angosto o muévelo para que quepa entre 40 y 1040 px")
                break
    return errores


MOMENTOS_ESCENA = (.3, .6, .85)
CONTENIDO_MINIMO = .05        # medido en 52 escenas reales de diciembre: las 8 vacías dan 0-3 %, las demás 7 % o más


def contenido_bajo_titular(imagen) -> float:
    """Parte de la pantalla (0 a 1), debajo del titular, con bordes marcados: tarjetas, texto, iconos. Antes se contaban
    píxeles distintos al azul marino, y un fondo claro o amarillo VACÍO daba casi 100 %."""
    import numpy as np
    a = np.asarray(imagen.convert("RGB").resize((270, 480)), dtype=np.int16)[150:430]
    borde = (np.abs(np.diff(a, axis=1)).sum(axis=2)[:-1] + np.abs(np.diff(a, axis=0)).sum(axis=2)[:, :-1]) > 120
    alto, ancho = (x // 14 for x in borde.shape)
    celdas = borde[:alto * 14, :ancho * 14].reshape(alto, 14, ancho, 14).mean(axis=(1, 3))
    return float((celdas > .05).mean())


def revisar_visual(carpeta: Path, durs: list[float]) -> list[str]:
    """Con Chrome: textos que se salen (hyperframes check) y escenas casi vacías (se mira un cuadro a la mitad de cada una)."""
    errores: list[str] = []
    # Dos cuadros por escena ya armada (55 % y 85 %): ahí se mide contraste y textos tapados, no en entradas a medias.
    t0, quietos = 0.0, []
    for d in durs[:-1]:
        quietos += [round(t0 + d * .55, 2), round(t0 + d * .85, 2)]
        t0 += d
    r = subprocess.run(binario() + ["check", "--json"] + (["--at", ",".join(map(str, quietos))] if quietos else []), cwd=carpeta, capture_output=True, text=True, errors="replace", env=_entorno(), timeout=420)
    try:
        datos = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        datos = {}
    vistos = set()
    def recorrer(o):
        if isinstance(o, dict):
            sobra = max([float(v) for v in (o.get("overflow") or {}).values() if isinstance(v, (int, float))] or [99])
            texto = re.sub(r"\s+", " ", str(o.get("text") or ""))[:60]
            if (o.get("code") in CODIGOS_GRAVES and o.get("severity") in ("error", "warning")
                    and len(texto.strip()) > 2 and sobra > 12):          # letras sueltas de SplitText o rasantes de 6 px no cuentan
                clave = (o["code"], texto)
                if clave not in vistos and "JDT TECHNOLOGICS" not in texto:
                    vistos.add(clave)
                    errores.append(f"un texto se sale del cuadro{f' («{texto}»)' if texto else ''}: hazlo más pequeño o en varias líneas (máx. 920 px de ancho)")
            for v in o.values():
                recorrer(v)
        elif isinstance(o, list):
            for v in o:
                recorrer(v)
    recorrer({k: v for k, v in datos.items() if k in ("layout", "craft", "runtime")})
    errores += legibilidad(datos, quietos)
    errores += cortados(datos, quietos)
    # Escenas casi vacías: se miran tres momentos de cada una y cuenta el más lleno (hay componentes que entran tarde).
    t, momentos = 0.0, []
    for d in durs[:-1]:
        momentos += [round(t + d * q, 2) for q in MOMENTOS_ESCENA]
        t += d
    if momentos:
        r = subprocess.run(binario() + ["snapshot", "--at", ",".join(str(x) for x in momentos)], cwd=carpeta,
                           capture_output=True, text=True, errors="replace", env=_entorno(), timeout=300)
        fotos = sorted((carpeta / ".hyperframes" / "artifacts" / "snapshots").glob("*/frame-*-at-*.png"),
                       key=lambda f: float(re.search(r"-at-([\d.]+)s", f.name).group(1)))
        from PIL import Image
        n = len(MOMENTOS_ESCENA)
        if len(fotos) >= len(momentos):
            for i in range(len(durs) - 1):
                lleno = max(contenido_bajo_titular(Image.open(f)) for f in fotos[i * n:(i + 1) * n])
                if lleno < CONTENIDO_MINIMO:
                    errores.append(f"la escena {i + 1} se ve casi vacía (debajo del titular solo hay contenido en el {lleno * 100:.0f} % de la pantalla): "
                                   "llénala con el producto en uso (KIT.telefono, KIT.anillo, KIT.terminal, KIT.kanban...); el fondo y los destellos no cuentan")
        else:
            print(f"AVISO: solo salieron {len(fotos)} de {len(momentos)} cuadros; no se midieron las escenas vacías.", file=sys.stderr)
    return errores[:8]


def _ffmpeg() -> str:
    return shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()


def control_paleta(video: Path, durs: list[float]) -> list[str]:
    """Mira un cuadro a la mitad de cada escena con la regla de render_html (colores fuera de la marca)."""
    sys.path.insert(0, str(CARPETA))
    from PIL import Image
    import render_html
    malos, t = [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, d in enumerate(durs, 1):
            png = Path(tmp) / f"{i}.png"
            subprocess.run([_ffmpeg(), "-loglevel", "error", "-y", "-ss", f"{t + d / 2:.2f}", "-i", str(video), "-frames:v", "1", str(png)], check=False)
            if png.exists() and render_html.fuera_de_paleta(Image.open(png)) > 0.006:
                malos.append(f"escena {i}: hay colores fuera de la marca en pantalla")
            t += d
    return malos


def renderizar(guion: dict, salida: Path, audio: Path | None = None, trabajo: Path | None = None) -> dict:
    """Renderiza el Reel y lo deja en `salida` (MP4 H.264, <= ~8 MB para Google Drive)."""
    _, cierre = escenas_de(guion)
    errores = revisar_codigo(guion)
    if errores:
        raise SystemExit("animador: HyperFrames: " + " | ".join(errores))
    trabajo = trabajo or Path(tempfile.mkdtemp(prefix="jdt-hf-"))
    carpeta, durs = proyecto(guion, trabajo / "proyecto", audio)
    errores = lint(carpeta) or revisar_visual(carpeta, durs)
    if errores:
        raise SystemExit("animador: HyperFrames: " + " | ".join(errores))
    crudo = trabajo / "crudo.mp4"
    r = subprocess.run(binario() + ["render", "-o", str(crudo), "--quality", "looks", "--quiet"], cwd=carpeta,
                       capture_output=True, text=True, errors="replace", env=_entorno(), timeout=1500)
    if r.returncode != 0 or not crudo.exists():
        raise SystemExit("animador: HyperFrames render: " + (r.stderr or r.stdout)[-700:])
    total = sum(durs)
    kbps = int(min(4200, 6.8 * 8 * 1024 / max(total, 1)))
    salida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([_ffmpeg(), "-loglevel", "error", "-y", "-i", str(crudo), "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k",
                    "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(salida)], check=True)
    malos = [] if guion.get("estudio") else control_paleta(salida, durs)      # los colores del Estudio son fijos (piel, cielo, madera)
    if malos:
        raise SystemExit("animador: HyperFrames paleta: " + " | ".join(malos))
    return {"video": str(salida), "duracion_s": round(total, 2), "cuadros": int(total * FPS), "con_audio": bool(audio),
            "motor": "hyperframes", "peso_mb": round(salida.stat().st_size / 1e6, 2), "escenas_s": [round(d, 2) for d in durs]}


# ---------------------------------------------------------------- ensayo en seco del JavaScript de Lia
# Corre cada <script> de Lia en Node con un "navegador de mentiras": document, gsap, KIT, los elementos... son un
# objeto comodín que acepta cualquier cosa (leer, llamar, asignar), y JDT trae tiempos de verdad. Así, lo único que
# puede fallar es el JavaScript mismo: errores de sintaxis o cosas como `"50%".style.left = ...` o E[9].inicio
# con 4 escenas, que en el render real tumban la composición entera (cierre incluido) con "scriptThrew".
_ENSAYO_JS = r"""
const vm = require("vm");
const { scripts, escenas } = JSON.parse(require("fs").readFileSync(0, "utf8"));
const P = new Proxy(function () {}, {
  get(t, k) {
    if (k === Symbol.toPrimitive) return (h) => (h === "string" ? "" : 1);   // «toque + .2» debe dar un número
    if (k === Symbol.iterator) return function* () { for (let i = 0; i < 12; i++) yield P; };   // listas de 12 elementos comodín
    if (k === "length") return 12;
    if (k === "then") return undefined;
    return P;
  },
  apply: () => P, construct: () => P, set: () => true, has: () => true, deleteProperty: () => true,
});
const JDT = { escenas, cierre: { inicio: escenas.length ? escenas[escenas.length - 1].inicio + escenas[escenas.length - 1].duracion : 0, duracion: 3 } };
JDT.duracion = JDT.cierre.inicio + 3;
// El KIT de mentira apunta cada llamada: así se ve si falta el segundo de entrada (el componente no saldría nunca) y qué cifras muestra.
const llamadas = [];
const plano = (v, n = 0) => typeof v === "function" ? { comodin: true } : v === undefined ? { falta: true } : (typeof v === "number" && !Number.isFinite(v)) ? { falta: true }
  : v === null || typeof v !== "object" ? v : n > 2 ? null : Array.isArray(v) ? v.slice(0, 12).map(x => plano(x, n + 1)) : Object.fromEntries(Object.entries(v).slice(0, 12).map(([k, x]) => [k, plano(x, n + 1)]));
const KIT = new Proxy(function () {}, {
  get: (t, k) => typeof k === "symbol" ? P[k] : (...args) => { if (llamadas.length < 200) llamadas.push({ n: String(k), args: args.slice(1).map(x => plano(x)) }); return P; },
  apply: () => P, set: () => true, has: () => true,
});
const raiz = { JDT, KIT, gsap: P, document: P, console: { log() {}, warn() {}, error() {}, info() {} } };
for (const n of ["SplitText", "DrawSVGPlugin", "MorphSVGPlugin", "MotionPathPlugin", "Physics2DPlugin", "TextPlugin",
  "ScrambleTextPlugin", "CustomEase", "CustomWiggle", "CustomBounce", "Flip", "Element", "HTMLElement", "SVGElement", "Node",
  "NodeList", "getComputedStyle", "matchMedia", "Image", "DOMParser", "CSS", "location", "history", "screen", "devicePixelRatio",
  "innerWidth", "innerHeight", "Path2D", "OffscreenCanvas", "ResizeObserver", "IntersectionObserver", "MutationObserver"]) raiz[n] = P;
raiz.window = raiz; raiz.self = raiz; raiz.globalThis = raiz; raiz.__timelines = {};
const ctx = vm.createContext(raiz);
const errores = [];
scripts.forEach((codigo, i) => {
  let script;
  try { script = new vm.Script(codigo, { filename: "script" + (i + 1) }); }
  catch (e) { errores.push({ i, tipo: "SyntaxError", msg: e.message, pila: String(e.stack || "") }); return; }
  try { script.runInContext(ctx, { timeout: 1500 }); }
  catch (e) {
    const tipo = (e && e.constructor && e.constructor.name) || "Error";
    if (tipo === "TypeError" || tipo === "SyntaxError" || tipo === "RangeError" || /Script execution timed out/.test(String(e && e.message)))
      errores.push({ i, tipo, msg: String(e && e.message), pila: String((e && e.stack) || "") });
  }
});
process.stdout.write(JSON.stringify({ errores, llamadas }));
"""


def scripts_de_lia(html: str) -> list[str]:
    """El código de los <script> en línea de Lia (los que traen src ya los rechaza la revisión estática)."""
    sin_comentarios = re.sub(r"<!--.*?-->", "", html or "", flags=re.S)
    return [m.group(1) for m in re.finditer(r"<script\b(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script\s*>", sin_comentarios, flags=re.S | re.I)
            if m.group(1).strip()]


def firmas_kit(obligatorios: bool = False) -> dict[str, list[str]]:
    """Parámetros de cada componente del KIT, sin contar «tl»: {"terminal": ["donde", "t", "comando", "logs"], ...}.
    Con obligatorios=True, solo los que no tienen valor por defecto."""
    firmas: dict[str, list[str]] = {}
    for k in KITS:
        texto = (PLANTILLA / "assets" / k).read_text(encoding="utf-8")
        for m in re.finditer(r"^\s*function (\w+)\(tl,\s*([^{)]*)", texto, flags=re.M):
            firmas[m.group(1)] = [x.split("=")[0].strip() for x in m.group(2).split(",") if x.strip() and not (obligatorios and "=" in x)]
    return firmas


TOLERAN_ORDEN = {"carrusel", "notas"}      # el KIT acepta la lista y el segundo en cualquier orden
SOLO_TEXTO = {"titular", "subtitulo", "etiqueta", "fondo", "claro", "profundidad", "rayos", "galaxia", "transicion", "destello", "icono", "rnd"}
GANCHO_MAX_S = 0.6                         # el problema de la escena 1 se tiene que ver casi desde el primer cuadro


def mal_llamados(llamadas: list[dict]) -> list[str]:
    """Componentes del KIT sin su segundo de entrada. GSAP toma un texto como «etiqueta» y manda el componente al final del
    video: no da error, simplemente nunca se ve (3 de 12 Reels de diciembre salieron con escenas vacías por esto)."""
    firmas, errores = firmas_kit(), []
    for ll in llamadas:
        params, args = firmas.get(ll["n"]), ll.get("args") or []
        if not params or "t" not in params or ll["n"] in TOLERAN_ORDEN:
            continue
        i = params.index("t")
        t = args[i] if i < len(args) else {"falta": True}
        if isinstance(t, (int, float)) and not isinstance(t, bool) or isinstance(t, dict) and t.get("comodin"):
            continue
        error = (f"KIT.{ll['n']} no trae su segundo de entrada, así que nunca aparece en el video: el orden es "
                 f"KIT.{ll['n']}(tl, {', '.join('n' if p == 'donde' else p for p in params)}, ...) y t es un número como E[0].inicio + .3")
        if error not in errores:
            errores.append(error)
    return errores


def textos_rotos(llamadas: list[dict]) -> list[str]:
    """Datos vacíos o «undefined» que terminarían escritos en pantalla."""
    def roto(v, n=0):
        if isinstance(v, str):
            return bool(re.search(r"\bundefined\b|\bNaN\b|\[object Object\]", v))
        if isinstance(v, dict):
            return v.get("falta") is True or any(roto(x, n + 1) for x in v.values())
        return isinstance(v, list) and any(roto(x, n + 1) for x in v)
    firmas, faltables, errores = firmas_kit(), firmas_kit(obligatorios=True), []
    for ll in llamadas:
        params, args = firmas.get(ll["n"]) or [], ll.get("args") or []
        args = args + [{"falta": True}] * (len([x for x in params if x in (faltables.get(ll["n"]) or [])]) - len(args))   # KIT.frase(tl,3,t) sin su texto
        malos = [params[i] if i < len(params) else "opciones" for i, a in enumerate(args)
                 if (params[i] if i < len(params) else "") != "t" and roto(a)]
        textos = [i for i, x in enumerate(params) if x in ("texto", "comando", "consulta") and i < len(args) and args[i] == ""]
        if malos or textos:
            errores.append(f"KIT.{ll['n']} recibe un dato que no existe ({', '.join(malos or [params[i] for i in textos])}): en pantalla saldría «undefined» o vacío. "
                           "Escribe el texto entre comillas; E[i] solo trae inicio, duracion, texto y voz")
    return list(dict.fromkeys(errores))


def gancho_tarde(llamadas: list[dict]) -> list[str]:
    """La escena 1 trae componentes del KIT, pero todos entran tarde: el gancho arranca solo con un titular."""
    firmas, entradas = firmas_kit(), []
    for ll in llamadas:
        params, args = firmas.get(ll["n"]) or [], ll.get("args") or []
        if ll["n"] in SOLO_TEXTO or "t" not in params or not args or args[0] != 1:
            continue
        t = next((a for a in args[1:] if isinstance(a, (int, float)) and not isinstance(a, bool)), None) if ll["n"] in TOLERAN_ORDEN \
            else (args[params.index("t")] if params.index("t") < len(args) else None)
        if isinstance(t, (int, float)) and not isinstance(t, bool):
            entradas.append((t, ll["n"]))
    if not entradas or min(entradas)[0] <= GANCHO_MAX_S:
        return []
    t, nombre = min(entradas)
    return [f"el gancho llega tarde: en la escena 1 lo primero que se ve además del titular es KIT.{nombre} en el segundo {t:.1f}; "
            f"muestra el problema desde E[0].inicio (máximo {GANCHO_MAX_S} s)"]


def ensayo(html: str, n_escenas: int, guion: dict | None = None) -> list[str]:
    """Errores del código de Lia al ejecutarlo sin navegador: JavaScript que se cae, componentes sin segundo de entrada,
    gancho tardío y (si se pasa el guion) cifras que el guion no dice. Sin Node, no revisa nada."""
    scripts = scripts_de_lia(html)
    node = shutil.which("node")
    if not scripts or not node:
        return []
    escenas = [{"inicio": round(i * 3.2, 3), "duracion": 3.2} for i in range(max(n_escenas, 0))]
    escenas = con_textos(escenas, escenas_de(guion)[0] if guion else [{"texto": "Texto", "voz": "Voz"}] * len(escenas))
    try:
        r = subprocess.run([node, "-e", _ENSAYO_JS], input=json.dumps({"scripts": scripts, "escenas": escenas}),
                           capture_output=True, text=True, timeout=30)
        datos = json.loads(r.stdout or "{}")
        fallos, llamadas = datos.get("errores") or [], datos.get("llamadas") or []
    except (subprocess.SubprocessError, ValueError, OSError):
        return []
    errores = []
    for f in fallos[:3]:
        codigo = scripts[f["i"]]
        m = (re.search(rf"script{f['i'] + 1}:(\d+):(\d+)", f.get("pila", "")) or re.search(rf"script{f['i'] + 1}:(\d+)()", f.get("pila", "")))
        donde = ""
        if m:
            linea, col = int(m.group(1)), int(m.group(2) or 1)
            texto = (codigo.splitlines() or [""])[min(linea, len(codigo.splitlines())) - 1] if codigo.splitlines() else ""
            trozo = texto[max(col - 70, 0):col + 50].strip()
            donde = f" en la línea {linea} de tu <script>: «{trozo}»"
        if "timed out" in f.get("msg", ""):
            errores.append("tu código se queda en un ciclo infinito (while/for que nunca termina): reescríbelo con un número fijo de vueltas")
            continue
        errores.append(f"tu JavaScript se cae al ejecutarse ({f['tipo']}: {f['msg'][:160]}){donde}. "
                       "Si tu código lanza un error, el video entero se cae (cierre incluido). Corrige esa línea: "
                       "una asignación por línea (el.style.top = \"50%\"; el.style.left = \"50%\";), y no leas escenas que no existen en JDT.escenas")
    if errores:
        return errores
    errores = mal_llamados(llamadas) + textos_rotos(llamadas) + gancho_tarde(llamadas)
    if guion:
        import reglas_contenido
        errores += reglas_contenido.cifras_inventadas(llamadas, guion)
        errores += reglas_contenido.promesas_en_pantalla(llamadas)
    return errores[:8]


def revisar_codigo(guion: dict) -> list[str]:
    """Lo que escribió Lia: la dirección de JDT Estudio, o su HTML (revisión estática y ensayo en seco)."""
    if guion.get("estudio"):
        errores = estudio.revisar(guion["estudio"], guion, animables(guion))
        kit = "" if errores else estudio.lineas_kit(guion["estudio"]["escenas"])
        return errores or (ensayo(f"<script>const E=JDT.escenas;const tl=gsap.timeline({{paused:true}});{kit}</script>", animables(guion), guion) if kit else [])
    return revisar(guion.get("hyperframes", ""), animables(guion)) or ensayo(guion.get("hyperframes", ""), animables(guion), guion)


def revisar_guion(guion: dict, con_lint: bool = True) -> list[str]:
    """Errores del HTML de Lia (estáticos, el ensayo en seco de su JavaScript y, si hay Node, `hyperframes lint`), sin renderizar."""
    errores = revisar_codigo(guion)
    if errores or not con_lint:
        return errores
    try:
        with tempfile.TemporaryDirectory() as tmp:
            carpeta, durs = proyecto(guion, Path(tmp) / "proyecto", None)
            return lint(carpeta) or revisar_visual(carpeta, durs)
    except RuntimeError as err:                       # sin Node en este entorno: solo la revisión estática
        print(f"AVISO: {err}", file=sys.stderr)
        return []


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    ruta = Path(args[0])
    guion = json.loads(ruta.read_text(encoding="utf-8"))
    if "--revisar" in sys.argv:
        errores = revisar_guion(guion)
        print(json.dumps({"ok": not errores, "errores": errores}, ensure_ascii=False))
        return
    audio = None
    if "--sin-audio" not in sys.argv:
        clave = guion.get("audio_mezcla") or guion.get("audio")
        audio = (CARPETA / clave) if clave and not Path(clave).is_absolute() else (Path(clave) if clave else None)
    salida = Path(sys.argv[sys.argv.index("--salida") + 1]) if "--salida" in sys.argv else CARPETA / (guion.get("salida") or f"videos/{ruta.stem}.mp4")
    print(json.dumps(renderizar(guion, salida, audio), ensure_ascii=False))


if __name__ == "__main__":
    main()
