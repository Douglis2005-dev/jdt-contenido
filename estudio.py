"""JDT Estudio: películas 2D con personajes para los Reels (motor 3, sobre HyperFrames).

Lia no programa: manda en el guion, junto a `escenas`, un campo "estudio" con la DIRECCIÓN de cada escena (lugar, plano,
cámara, quién sale y qué hace). Este módulo la revisa, la convierte en el HTML que dibuja
hyperframes/plantilla/assets/jdt-estudio*.js, mide la voz para mover las bocas y pone los efectos de sonido.
Guía para Lia: hyperframes/ESTUDIO.md
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ARCHIVOS = ["jdt-estudio-caras.js", "jdt-estudio.js", "jdt-estudio-director.js"]
# Estas listas son las mismas del director (lo comprueba tests/test_estudio.py).
PERSONAJES = ["leo", "dani", "vale", "nico"]
LUGARES = ["tienda", "oficina", "bodega", "calle"]
CON_MESA = {"tienda", "oficina"}
PLANOS = ["entero", "medio", "cerca"]
CAMARAS = ["acerca", "aleja", "sigue", "fija", "tension"]
HORAS = ["mañana", "dia", "tarde", "noche"]
OBJETOS = ["telefono", "portatil", "taza", "caja", "planta"]
DONDE = ["izquierda", "centro", "derecha"]
ACCIONES = ["quieto", "habla", "saluda", "contesta", "contesta_agobio", "celular", "celular_feliz", "agobio", "celebra", "señala", "teclea",
            "empaca", "lleva_caja", "entrega", "recibe", "piensa", "idea", "pulgar", "paz", "cruza", "cafe", "camina", "enojo", "sorpresa"]
FPS = 30


def _textos(e: dict) -> list[str]:
    p = e.get("pantalla") if isinstance(e.get("pantalla"), dict) else {}
    resp = p.get("respuesta")
    return [str(x) for x in [e.get("titulo"), *(e.get("globos") or []), p.get("titulo"), p.get("pregunta"),
                             *(resp if isinstance(resp, list) else [resp]), *(p.get("pasos") or [])] if x]


def normalizar(direccion: dict, escenas: list[dict]) -> dict:
    """Arregla lo mecánico: tildes, mayúsculas en los nombres y el título (si falta, el texto de la escena)."""
    import reglas_contenido as rc
    limpio = lambda s: str(s or "").strip().lower().replace(" ", "_")
    tildes = lambda v: rc.poner_tildes(v) if isinstance(v, str) else [tildes(x) for x in v] if isinstance(v, list) else v
    salida = []
    for i, e in enumerate((direccion or {}).get("escenas") or []):
        if not isinstance(e, dict):
            continue
        e = json.loads(json.dumps(e))
        for k in ("lugar", "plano", "camara", "hora", "corte"):
            if e.get(k):
                e[k] = limpio(e[k])
        if e.get("hora") == "manana":
            e["hora"] = "mañana"
        for p in e.get("personajes") or []:
            if isinstance(p, dict):
                p["quien"] = limpio(p.get("quien"))
                ac = p.get("acciones") or p.get("accion") or []
                p["acciones"] = [{"senala": "señala"}.get(limpio(a), limpio(a)) for a in ([ac] if isinstance(ac, str) else ac)]
        e["titulo"] = tildes(e.get("titulo") or (escenas[i].get("texto") if i < len(escenas) else "") or "")
        e["globos"] = tildes([g for g in (e.get("globos") or []) if isinstance(g, str)])
        if isinstance(e.get("pantalla"), dict):
            e["pantalla"] = {k: tildes(v) for k, v in e["pantalla"].items()}
        salida.append(e)
    return {"escenas": salida}


def revisar(direccion: dict, guion: dict, n: int) -> list[str]:
    """Errores de la dirección, con el arreglo exacto. n = escenas del guion sin el cierre."""
    import reglas_contenido as rc
    escenas = (direccion or {}).get("escenas") if isinstance(direccion, dict) else None
    if not isinstance(escenas, list) or not escenas:
        return ['el campo "estudio" debe ser {"escenas":[...]} con una dirección por escena']
    if len(escenas) != n:
        return [f"la dirección trae {len(escenas)} escenas y el guion tiene {n} antes del cierre: deben ser las mismas (el cierre lo pone el sistema)"]
    errores: list[str] = []
    voz = " ".join(str(e.get("voz", "")) for e in guion.get("escenas") or [] if isinstance(e, dict))
    dichos = rc.numeros_en(voz)
    for i, e in enumerate(escenas, 1):
        def lista(campo, validos, valor, falta=False):
            if (valor or falta) and valor not in validos:
                errores.append(f"escena {i}: {campo} «{valor or 'vacío'}» no existe; usa {', '.join(validos)}")
        lista("lugar", LUGARES, e.get("lugar"), True)
        lista("plano", PLANOS, e.get("plano"))
        lista("camara", CAMARAS, e.get("camara"))
        lista("hora", HORAS, e.get("hora"))
        lista("corte", ["barrido"], e.get("corte"))
        gente = [p for p in e.get("personajes") or [] if isinstance(p, dict)]
        if not 1 <= len(gente) <= 3:
            errores.append(f"escena {i}: debe tener de 1 a 3 personajes ({', '.join(PERSONAJES)})")
        quienes = [p.get("quien") for p in gente]
        if len(set(quienes)) < len(quienes):
            errores.append(f"escena {i}: un mismo personaje no puede salir dos veces")
        for p in gente:
            lista("personaje", PERSONAJES, p.get("quien"), True)
            lista("donde", DONDE, p.get("donde"))
            lista("entra", ["izquierda", "derecha"], p.get("entra"))
            if not 1 <= len(p.get("acciones") or []) <= 4:
                errores.append(f"escena {i}: {p.get('quien')} necesita de 1 a 4 acciones")
            for a in p.get("acciones") or []:
                lista("acción", ACCIONES, a, True)
            if "camina" in (p.get("acciones") or []) and (e.get("plano") != "entero" or e.get("lugar") in CON_MESA):
                errores.append(f'escena {i}: para «camina» usa "plano":"entero" en calle o bodega (si no, no se ven las piernas)')
        lugares = [p.get("donde") for p in gente if p.get("donde")]
        if len(set(lugares)) < len(lugares):
            errores.append(f"escena {i}: dos personajes en el mismo sitio; repártelos en izquierda, centro y derecha")
        acc = [a for p in gente for a in p.get("acciones") or []]
        if ("entrega" in acc) != ("recibe" in acc):
            errores.append(f"escena {i}: «entrega» y «recibe» van juntas, una en cada personaje")
        if e.get("objetos") and (e.get("lugar") not in CON_MESA or e.get("plano") == "cerca"):
            errores.append(f"escena {i}: los objetos van sobre la mesa: usa tienda u oficina con plano medio")
        for o in e.get("objetos") or []:
            lista("objeto", OBJETOS, o.get("que") if isinstance(o, dict) else o, True)
        p = e.get("pantalla")
        if p is not None:
            if not isinstance(p, dict) or not (p.get("respuesta") or p.get("pasos") or p.get("barras")):
                errores.append(f'escena {i}: "pantalla" necesita "respuesta", "pasos" o "barras"')
            elif len(gente) > 1 or e.get("globos"):
                errores.append(f"escena {i}: con pantalla va un solo personaje y sin globos, para que nada quede tapado")
        for g in e.get("globos") or []:
            if len(g) > 28:
                errores.append(f"escena {i}: el globo «{g[:40]}» es muy largo (máx. 28 letras)")
        if len(str(e.get("titulo") or "").replace("*", "")) > 34:
            errores.append(f"escena {i}: el título pasa de 34 letras")
        for t in _textos(e):
            errores += [f"escena {i}: el texto «{t[:60]}» {x}" for x in rc.promesas(t)]
            raras = [x for x in rc.numeros_en(t) if x not in dichos]
            if raras:
                errores.append(f"escena {i}: «{t[:60]}» muestra cifras que la voz no dice ({', '.join(map(str, raras))})")
    if n > 2 and len({(e.get("lugar"), e.get("plano") or "medio") for e in escenas}) < 2:
        errores.append("todas las escenas tienen el mismo lugar y plano: cambia de lugar o de plano al menos una vez")
    acciones = [tuple(p.get("acciones") or []) for e in escenas for p in (e.get("personajes") or [])[:1] if isinstance(p, dict)]
    if n > 2 and len(set(acciones)) == 1:
        errores.append("el protagonista hace lo mismo en todas las escenas: cuenta un antes (problema) y un después (solución)")
    return list(dict.fromkeys(errores))[:12]


def html(direccion: dict) -> str:
    """HTML de HyperFrames que dibuja la dirección en un lienzo, cuadro por cuadro."""
    n = len(direccion["escenas"])
    datos = json.dumps(direccion, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return ('<!doctype html><html lang="es"><head><style>body{margin:0;background:#0A0E27}#root{position:relative;width:1080px;height:1920px;font-family:Montserrat}'
            '#jdt-pelicula{position:absolute;left:0;top:0;width:1080px;height:1920px}</style></head><body>'
            '<div id="root" data-composition-id="main"><canvas id="jdt-pelicula" width="1080" height="1920"></canvas>'
            + "".join(f'<div data-escena="{i}"></div>' for i in range(1, n + 1)) +
            f'</div><script>const dibuja=ESTUDIO.dirige({datos},JDT.escenas,JDT.volumen);const reloj={{t:0}};const tl=gsap.timeline({{paused:true}});'
            'tl.to(reloj,{t:JDT.duracion,duration:JDT.duracion,ease:"none",onUpdate(){dibuja(reloj.t)}},0);dibuja(0);'
            'document.fonts.load("900 40px Montserrat").then(()=>dibuja(reloj.t));window.__timelines["main"]=tl;</script></body></html>')


def _pcm(audio: Path, hz: int):
    import numpy as np
    ff = shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()
    r = subprocess.run([ff, "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(hz), "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype("float32") / 32768


def volumen(voz: Path | None) -> list[float]:
    """Volumen de la voz a 30 por segundo (0 a 1): con eso abren y cierran la boca los personajes."""
    if not voz or not Path(voz).exists():
        return []
    import numpy as np
    x = _pcm(voz, 9000)
    c = x[: len(x) // 300 * 300].reshape(-1, 300)
    v = np.sqrt((c ** 2).mean(1))
    tope = float(np.percentile(v, 93)) or 1.0
    v = np.clip((v / tope - .12) / .88, 0, 1)
    v = np.convolve(v, [.2, .6, .2], "same")
    return [round(float(a), 2) for a in v]


def efectos(direccion: dict, durs: list[float], audio: Path, salida: Path) -> Path:
    """Mezcla sobre el audio los sonidos de lo que se ve: teléfono, globos, respuestas de la pantalla y cortes."""
    import numpy as np
    R = 44100
    o = np.zeros(int((sum(durs) + .1) * R), "float32")
    seg = lambda d: np.arange(int(d * R)) / R
    def pon(t, x, g):
        i = int(max(t, 0) * R)
        x = x[:max(0, len(o) - i)]
        o[i:i + len(x)] += (x * g).astype("float32")
    caida = lambda k, a, d: np.minimum(k / a, 1) * np.exp(-k / d)
    def timbre(d):
        k = seg(d)
        x = sum(a * np.sin(2 * np.pi * f * k) for f, a in ((1180, 1), (1590, .8), (2370, .45), (3150, .25)))
        am = np.convolve(.5 + .5 * np.sign(np.sin(2 * np.pi * 22 * k)), np.ones(300) / 300, "same")
        return x * am * np.minimum(1, np.minimum(k / .01, (d - k) / .06)) / 2.5
    def pop(f):
        k = seg(.12)
        return np.sin(2 * np.pi * (f * k + 1500 * k * k)) * caida(k, .002, .035)
    def nota(f, d=.5):
        k = seg(d * 2)
        return (np.sin(2 * np.pi * f * k) + .35 * np.sin(4 * np.pi * f * k)) * caida(k, .003, d * .4)
    def aire(d=.45):
        k = seg(d)
        return np.convolve(np.random.default_rng(3).normal(size=len(k)), np.ones(14) / 14, "same") * np.sin(np.pi * k / d) ** 2
    t0 = 0.0
    for i, (e, d) in enumerate(zip(direccion["escenas"], durs)):
        if i and e.get("corte") == "barrido":
            pon(t0 - .24, aire(), .45)
        if any(isinstance(x, dict) and x.get("que") == "telefono" and x.get("suena") for x in e.get("objetos") or []):
            t = 0.0
            while t < d - .3:
                pon(t0 + t, timbre(min(1.15, d - t)), .14 if t == 0 else .07)
                t += 1.9
        gl = (e.get("globos") or [])[:6]
        for j in range(len(gl)):
            pon(t0 + .25 + j * (d - 1.1) / len(gl), pop(480 + j * 35), .24)
        p = e.get("pantalla")
        if p:
            a = .45
            if p.get("pregunta"):
                pon(t0 + a, pop(700), .22)
                a += .5
            if p.get("respuesta"):
                a += .5 if p.get("pregunta") else 0
                pon(t0 + a, nota(880), .13)
                pon(t0 + a + .1, nota(1318), .13)
        t0 += d
    crudo = salida.with_suffix(".sfx.raw")
    (np.clip(o, -1, 1) * 32767).astype("<i2").tofile(crudo)
    ff = shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-v", "error", "-i", str(audio), "-f", "s16le", "-ar", str(R), "-ac", "1", "-i", str(crudo), "-filter_complex",
                    "[1]aformat=channel_layouts=stereo[s];[0]aformat=channel_layouts=stereo:sample_rates=44100[m];[m][s]amix=2:duration=first:normalize=0,alimiter=limit=0.95",
                    "-b:a", "192k", str(salida)], check=True)
    crudo.unlink(missing_ok=True)
    return salida
