"""Efectos de sonido reales para los Reels: qué suena, cuándo suena y de dónde sale.

Fuentes, en este orden:
  1. earshot: sonidos reconstruidos de grabaciones de dominio público (cortes, logo, teléfono, teclado, lo que pida Lia).
  2. real-sfx (uisfx, CC0): sonidos de interfaz (globos, avisos, botones). Su mezclador pone cada sonido en su momento
     y los baja cuando habla la voz.
  3. Openverse: respaldo para lo que earshot no tenga. Solo CC0 y dominio público (no exigen crédito).
Los instala oficina/instalar_sonidos.sh en ~/.sonidos. Si no están o algo falla, mezclar() lanza un error y
oficina_render.poner_musica usa los efectos sintéticos de siempre: nunca deja un Reel sin video.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

DIR = Path(os.environ.get("SONIDOS_DIR") or Path.home() / ".sonidos")
EARSHOT = DIR / "venv" / "bin" / "earshot"
PYTHON = DIR / "venv" / "bin" / "python"
REAL_SFX = DIR / "clipwing" / "skills" / "real-sfx"
OPENVERSE = "https://api.openverse.org/v1/audio/"
DESCARGA_DE = ("freesound.org", "wikimedia.org")          # de dónde se aceptan archivos de Openverse
MAX_BYTES = 6_000_000
AGENTE = "JDT-oficina/1.0 (technologicsjdt@gmail.com)"
CUANDO = {"inicio": .08, "medio": .5, "final": .8}
# Corte de la escena -> sonidos posibles (se turnan, para que dos Reels no suenen igual)
CORTES = {"barrido": ["whoosh/fast", "whoosh/blade"], "iris": ["whoosh/sweep", "whoosh/deep"], "persiana": ["slide/paper", "whoosh/cloth"],
          "boton": ["click/cursor", "tick/key"], "": ["whoosh/soft", "whoosh/cloth", "slide/paper"]}
LOGOS = ["logo/bag", "logo/door", "title/bag"]


def disponible() -> bool:
    return EARSHOT.exists() and (REAL_SFX / "scripts" / "mix.py").exists() and bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def limpiar_pedido(v) -> dict | None:
    """Lo que Lia escribe en "sonido": "cash register" o {"que": "cash register", "cuando": "medio"}. Lo que no sirva se quita."""
    v = {"que": v} if isinstance(v, str) else v
    if not isinstance(v, dict) or not isinstance(v.get("que"), str):
        return None
    que = re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", v["que"].lower())).strip()
    if not 3 <= len(que) <= 50 or len(que.split()) > 6:
        return None
    cuando = str(v.get("cuando") or "inicio").strip().lower()
    return {"que": que, "cuando": cuando if cuando in CUANDO else "inicio"}


def lista(guion: dict, durs: list[float], semilla: int = 0) -> list[dict]:
    """Los momentos del Reel con el sonido que le toca a cada uno. No genera audio: solo decide."""
    fichas = (guion.get("estudio") or {}).get("escenas") or []
    escenas = guion.get("escenas") or []
    inicios = [sum(durs[:i]) for i in range(len(durs))]
    out: list[dict] = []

    def pon(t, etiqueta, rol, db=0.0, **fuente):
        out.append({"t": round(max(0.0, t), 3), "label": etiqueta, "role": rol, "gain_db": db, **fuente})

    for i, (t0, d) in enumerate(zip(inicios, durs)):
        cierre = i == len(durs) - 1 and (i >= len(escenas) or escenas[i].get("tipo") == "cierre")
        e = fichas[i] if i < len(fichas) and not cierre else {}
        if i:
            corte = e.get("corte") or ""
            op = CORTES.get(corte, CORTES[""])
            pon(t0, f"corte {corte}".strip(), "click" if corte == "boton" else "whoosh", 0 if corte else -4, sonido=op[(semilla + i) % len(op)])
        if cierre:
            logo = t0 + .45                                     # el logo del cierre aterriza ~0,45 s después de entrar
            pon(logo, "subida al logo", "riser", -5, sonido="rise/breath")
            pon(logo, "logo", "hit", -5, sonido=LOGOS[semilla % len(LOGOS)])
            continue
        if any(isinstance(o, dict) and o.get("que") == "telefono" and o.get("suena") for o in e.get("objetos") or []):
            t, primero = 0.0, True
            while t < d - .6:
                pon(t0 + t, "teléfono", "foley", -2 if primero else -8, sonido="phone/ring", max_dur=round(min(1.5, d - t), 2))
                t, primero = t + 1.9, False
        globos = (e.get("globos") or [])[:6]
        for j in range(len(globos)):
            pon(t0 + .25 + j * (d - 1.1) / len(globos), "globo", "ui", 0, uisfx=["receive", "mention", "reaction"][j % 3])
        k = e.get("kit") or {}
        if k:
            nombre, datos = k.get("componente"), k.get("datos") or {}
            pon(t0 + .3, f"entra {nombre}", "ui", 0, uisfx={"notificacion": "notification", "chat": "send", "terminal": "start", "documentos": "drop"}.get(nombre, "open"))
            if nombre == "telefono" and isinstance(datos.get("toca"), int) and datos.get("queda"):
                pon(t0 + d * .35 + .1, "toque", "ui", 1, uisfx="press")
                pon(t0 + d * .35 + .4, "queda listo", "ui", 0, uisfx="success")
        if e.get("aviso"):
            pon(t0 + d * .55, "aviso", "ui", 0, uisfx="notification")
        p = e.get("pantalla") or {}
        if p:
            a = .45
            if p.get("pregunta"):
                pon(t0 + a, "pregunta", "ui", 0, uisfx="send")
                a += 1.0
            if p.get("respuesta"):
                pon(t0 + a, "respuesta", "ui", 0, uisfx="receive")
        for persona in e.get("personajes") or []:                # teclear se oye mientras dura esa acción
            ac = persona.get("acciones") or []
            if "teclea" in ac:
                paso = d / len(ac)
                pon(t0 + ac.index("teclea") * paso + .15, "teclado", "typing", -3, sonido="keyboard/laptop", max_dur=round(max(.5, min(2.2, paso - .2)), 2))
                break
        pedido = limpiar_pedido(e.get("sonido"))
        if pedido:
            pon(t0 + max(.35, CUANDO[pedido["cuando"]] * d), f"pedido: {pedido['que']}", "foley", 0, palabras=pedido["que"], max_dur=round(max(.5, min(2.5, d * .7)), 2))
    return sorted(out, key=lambda c: c["t"])


def _earshot(salida: Path, semilla: int, *pedido: str) -> str:
    entorno = {**os.environ, "EARSHOT_OFFLINE": "1"}
    r = subprocess.run([str(EARSHOT), "make", *pedido, "--seed", str(semilla % 50), "-o", str(salida)], capture_output=True, text=True, errors="replace", timeout=90, env=entorno)
    if r.returncode or not salida.exists():
        raise RuntimeError(f"earshot no pudo hacer {pedido}: {(r.stderr or r.stdout)[-300:]}")
    return r.stdout


def _baja(url: str, tope: int) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=20) as r:
        datos = r.read(tope + 1)
    if len(datos) > tope:
        raise RuntimeError("archivo demasiado grande")
    return datos


def elegir_openverse(resultados: list[dict], palabras: str) -> list[dict]:
    """Los que sirven: CC0 o dominio público, cortos, de un sitio conocido y que nombren lo que se pidió."""
    claves = [w for w in palabras.split() if len(w) > 2]
    buenos = []
    for r in resultados or []:
        host = urllib.parse.urlsplit(str(r.get("url") or ""))
        nombre = f"{r.get('title') or ''} {' '.join(str(t.get('name') or '') for t in r.get('tags') or [] if isinstance(t, dict))}".lower()
        if (r.get("license") in ("cc0", "pdm") and host.scheme == "https" and any((host.hostname or "").endswith(x) and (host.hostname == x or host.hostname.endswith("." + x)) for x in DESCARGA_DE)
                and 150 <= (r.get("duration") or 0) <= 12_000 and all(w in nombre for w in claves)):
            buenos.append(r)
    return buenos


def _openverse(palabras: str, salida: Path) -> dict | None:
    q = urllib.parse.urlencode({"q": palabras, "license": "cc0,pdm", "category": "sound_effect", "page_size": 20})
    datos = json.loads(_baja(f"{OPENVERSE}?{q}", 2_000_000))
    for r in elegir_openverse(datos.get("results"), palabras)[:3]:
        try:
            crudo = salida.with_suffix(".descarga")
            crudo.write_bytes(_baja(r["url"], MAX_BYTES))
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(crudo), "-vn", "-af", "silenceremove=start_periods=1:start_threshold=-45dB", "-t", "3", "-ar", "48000", str(salida)],
                           check=True, timeout=60)
            crudo.unlink(missing_ok=True)
            if salida.stat().st_size > 10_000:
                return {"titulo": str(r.get("title"))[:80], "licencia": r["license"], "pagina": r.get("foreign_landing_url")}
        except Exception:                                      # noqa: BLE001 - se prueba con el siguiente
            continue
    return None


def conseguir(cue: dict, carpeta: Path, n: int, semilla: int) -> dict | None:
    """El archivo de un momento, o None si nadie tiene ese sonido (mejor silencio que un sonido que no es)."""
    c = dict(cue)
    if "uisfx" in c:
        return {**c, "fuente": "real-sfx"}
    salida = carpeta / f"{n:02d}.wav"
    if "sonido" in c:
        _earshot(salida, semilla + n, "--sound", c.pop("sonido"))
        return {**c, "file": str(salida), "fuente": "earshot"}
    palabras = c.pop("palabras")
    dicho = _earshot(salida, semilla + n, palabras)
    if "is a guess" not in dicho and "not understood" not in dicho:
        return {**c, "file": str(salida), "fuente": "earshot"}
    try:
        origen = _openverse(palabras, salida)
    except Exception:                                          # noqa: BLE001 - sin red o sin cupo: se queda sin ese sonido
        origen = None
    return {**c, "file": str(salida), "fuente": "openverse", "origen": origen} if origen else None


def mezclar(guion: dict, durs: list[float], base: Path, voz: Path, salida: Path, trabajo: Path) -> dict:
    """base = voz + música sin efectos. Deja en salida (mp3) la mezcla final y devuelve qué sonó, para el informe."""
    if not disponible():
        raise RuntimeError("los sonidos reales no están instalados (oficina/instalar_sonidos.sh)")
    trabajo.mkdir(parents=True, exist_ok=True)
    semilla = zlib.crc32(" ".join(str(e.get("voz", "")) for e in guion.get("escenas") or []).encode())
    cues, sin = [], []
    for n, c in enumerate(lista(guion, durs, semilla)):
        try:
            hecho = conseguir(c, trabajo, n, semilla)
        except Exception as err:                               # noqa: BLE001
            if "palabras" not in c:
                raise
            hecho = None
            print(f"AVISO: {err}", file=sys.stderr)          # la salida normal es el JSON del resultado
        if hecho:
            cues.append(hecho)
        else:
            sin.append(c["label"])
    if not cues:
        raise RuntimeError("no salió ningún sonido")
    hoja = trabajo / "cues.json"
    hoja.write_text(json.dumps({"duration": round(sum(durs), 3), "base_audio": [{"file": str(base.resolve()), "keep_level": True}, {"file": str(voz.resolve()), "key_only": True}],
                                "cues": [{k: v for k, v in c.items() if k not in ("fuente", "origen")} for c in cues]}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([str(PYTHON), str(REAL_SFX / "scripts" / "mix.py"), str(hoja), "--out", str(trabajo / "mezcla.wav"), "--voice-safe", "--voice-depth", "light", "--no-loudnorm"],
                       capture_output=True, text=True, errors="replace", timeout=300, cwd=trabajo)
    hecha = trabajo / "mezcla_mix.wav"                         # sin video, mix.py deja la mezcla con este nombre
    if r.returncode or not hecha.exists():
        raise RuntimeError(f"real-sfx no pudo mezclar: {(r.stderr or r.stdout)[-500:]}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(hecha), "-t", f"{sum(durs):.2f}", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", str(salida)], check=True)
    return {"motor": "reales", "sonidos": [{"t": c["t"], "que": c["label"], "fuente": c["fuente"], **({"origen": c["origen"]} if c.get("origen") else {})} for c in cues],
            **({"sin_sonido": sin} if sin else {})}
