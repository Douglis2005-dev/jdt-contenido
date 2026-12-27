"""Render de una propuesta APROBADA en la Oficina de agentes (admin de la web JDT).

La oficina (worker "jdt" en Cloudflare) arma con varios modelos de IA el guion del Reel, el banner y
sus captions, y el dueño los aprueba en /admin. Al aprobar, GitHub Actions corre este script
(.github/workflows/oficina-render.yml), que hace lo mismo que los pasos 5 a 10 de INSTRUCCIONES.md
pero sin Claude:

  1. Guarda el guion en videos/AAAA-MM-DD-HHMM-slug.json y el banner en banners/...json.
  2. Voz en off: ElevenLabs (si hay ELEVENLABS_API_KEY y créditos) con la voz de turno de
     recolector.py; si algo falla, la voz local (voz_local.py: Chatterbox y, si no, Piper). Nunca sale sin voz.
  3. Video con el motor Pillow (render_video.py) y banner con render_banner_html.py
     (si Chrome falla, render_banner.py).
  4. Captions, borrador, historial (recolector.py --marcar) y mezcla (mezcla.py --marcar).

Uso:
    python3 oficina_render.py propuesta.json            -> imprime JSON con los archivos creados
    python3 oficina_render.py propuesta.json --sin-voz-elevenlabs
    python3 oficina_render.py propuesta.json --previa DIR    -> renderiza sin registrar nada y deja los archivos en DIR
    python3 oficina_render.py propuesta.json --publicar DIR  -> pasa al repo los archivos de DIR (aprobados) y registra
    python3 oficina_render.py propuesta.json --validar  -> {"ok": true} o {"ok": false, "errores": [...]}
        Revisa la propuesta con las MISMAS reglas de render_video.py, render_banner_html.py, sincronia.py
        y caption.py (incluida la comparación con los 4 guiones anteriores), sin escribir nada en el repo.

propuesta.json (lo manda el worker):
{
  "id": "Firestore id", "slug": "inventario-en-libreta", "tipo": "util",
  "tema": {"titulo": "...", "url": "jdt:inventario-en-una-libreta" | "https://...", "servicio": "..."},
  "guion": {"formato": "...", "concepto": "...", "produccion": "...", "escenas": [...]},
  "caption": "...",
  "banner": {"titulo": "...", "subtitulo": "...", "puntos": [...], "cta": "...", "icono": "...", "etiqueta": "..."},
  "banner_tema": {"titulo": "...", "url": "jdt:..."},
  "caption_banner": "...",
  "nota": 8, "agentes": {"guion": "Sofi · gemini-3.8-flash", ...}
}
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
BOGOTA = timezone(timedelta(hours=-5))
PY = sys.executable


def correr(*args: str, permitir_error: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run([PY, *args], cwd=CARPETA, capture_output=True, text=True, errors="replace")
    if r.returncode != 0 and not permitir_error:
        raise RuntimeError(f"{' '.join(args[:2])} falló:\n{(r.stdout + r.stderr)[-1500:]}")
    return r


def slug_limpio(texto: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:48] or "contenido"


def acortar_punto(punto: str, maximo: int = 32) -> str:
    """«Configura notificaciones automáticas» (36) -> «Configura notificaciones». Quita como mucho dos palabras del final (sin
    dejar una preposición colgando); si ni así cabe, lo deja igual y el control se lo devuelve al diseñador."""
    if len(punto) <= maximo:
        return punto
    palabras = punto.split()
    corte, colgantes = palabras[:], set("a al con de del el en la las los mas más o para por que sin su sus tu tus un una y".split())
    for _ in range(2):
        corte.pop()
        while corte and corte[-1].lower().strip(",;:") in colgantes:
            corte.pop()
        nuevo = " ".join(corte).rstrip(" ,;:")
        if len(corte) < 2:
            break
        if len(nuevo) <= maximo:
            return nuevo + ("*" if nuevo.count("*") % 2 else "")
    return punto


def normalizar(p: dict) -> dict:
    """Arregla solo lo mecánico del guion antes de validar y renderizar (pedido del dueño, 2026-12-02).

    Los modelos repetían errores de forma que no cambian el contenido y cada uno costaba una vuelta
    de GitHub con la guionista: 'fx' como texto en vez de lista, un 'look' donde no vale, una
    transición o cámara con otro nombre, o un video con menos de 4 escenas «nuevas». Aquí se
    corrigen solos y de forma predecible; lo que sí es del contenido (largo de la voz, frases
    largas, iconos) se sigue informando al equipo.
    """
    import copy
    sys.path.insert(0, str(CARPETA))
    import render_video as rv
    p = copy.deepcopy(p)
    import reglas_contenido
    if p.get("caption"):
        p["caption"] = reglas_contenido.ajustar_hashtags(p["caption"], (p.get("tema") or {}).get("titulo", ""))
    if p.get("caption_banner"):
        p["caption_banner"] = reglas_contenido.ajustar_hashtags(
            p["caption_banner"], (p.get("banner_tema") or {}).get("titulo", "") + " " + reglas_contenido.texto_banner(p.get("banner")))
    # Tildes que siempre van («Envias», «facturacion»): salían mal escritas en pantalla y la voz las leía mal. Se ponen solas.
    for campo in ("caption", "caption_banner"):
        if isinstance(p.get(campo), str):
            p[campo] = reglas_contenido.poner_tildes(p[campo])
    banner_p = p.get("banner")
    if isinstance(banner_p, dict):
        for campo in ("titulo", "subtitulo", "cta", "etiqueta"):
            if isinstance(banner_p.get(campo), str):
                banner_p[campo] = reglas_contenido.poner_tildes(banner_p[campo])
        if isinstance(banner_p.get("puntos"), list):
            banner_p["puntos"] = [acortar_punto(reglas_contenido.poner_tildes(x)) if isinstance(x, str) else x for x in banner_p["puntos"]]
    escenas = (p.get("guion") or {}).get("escenas") or []
    for e in escenas:
        for campo in ("voz", "texto"):
            if isinstance(e, dict) and isinstance(e.get(campo), str):
                e[campo] = reglas_contenido.poner_tildes(e[campo])
    if isinstance((p.get("guion") or {}).get("estudio"), dict):      # JDT Estudio: Lia manda la dirección y el HTML lo arma el sistema
        import estudio
        p["guion"]["estudio"] = estudio.normalizar(p["guion"]["estudio"], escenas)
        p["guion"]["hyperframes"] = estudio.html(p["guion"]["estudio"])
    elif isinstance((p.get("guion") or {}).get("hyperframes"), str):
        p["guion"]["hyperframes"] = reglas_contenido.tildes_en_html(p["guion"]["hyperframes"])
    # Código del animador: nombres con "esc_" de más, función con otro nombre e "import math"/PIL se arreglan solos.
    guion_p = p.get("guion") or {}
    if isinstance(guion_p.get("escenas_codigo"), dict):
        import escenas_codigo
        guion_p["escenas_codigo"] = escenas_codigo.limpiar(guion_p["escenas_codigo"], escenas)
    for e in escenas:
        if not isinstance(e, dict):
            continue
        tipo = e.get("tipo")
        fx = e.get("fx")
        if fx is not None:
            lista = [fx] if isinstance(fx, str) else (fx if isinstance(fx, list) else [])
            lista = [x for x in (str(v).strip().lower() for v in lista) if x in rv.FX_TODOS]
            if lista:
                e["fx"] = lista[:2]
            else:
                e.pop("fx", None)
        look = e.get("look")
        if look is not None:
            look = str(look).strip().lower()
            if look not in rv.LOOKS or (look != "oscuro" and tipo not in rv.LOOK_EN):
                e.pop("look", None)
            else:
                e["look"] = look
        for campo, validos in (("transicion", rv.TRANSICIONES), ("camara", rv.CAMARAS)):
            v = e.get(campo)
            if v is not None and str(v).strip().lower() not in validos:
                e.pop(campo, None)
            elif v is not None:
                e[campo] = str(v).strip().lower()
    if (p.get("guion") or {}).get("hyperframes"):
        return p                                   # motor 3: transiciones, looks y variedad los decide Lia en su HTML
    # Variedad mínima: si faltan escenas «nuevas», se les pone una transición (no cambia texto ni voz).
    codigo = set((p.get("guion") or {}).get("escenas_codigo") or {})
    nuevas = lambda e: (e.get("tipo") in rv.TIPOS_NUEVOS or e.get("tipo") in codigo or e.get("look", "oscuro") != "oscuro" or e.get("fx")
                        or e.get("transicion") or e.get("camara"))
    faltan = 4 - sum(1 for e in escenas if isinstance(e, dict) and nuevas(e))
    rotacion = ["barrido", "desliza-izq", "zoom", "desliza-arriba", "persiana", "circulo"]
    k = 0
    for e in escenas[1:]:
        if faltan <= 0:
            break
        if isinstance(e, dict) and not nuevas(e):
            e["transicion"] = rotacion[k % len(rotacion)]
            k += 1
            faltan -= 1
    # Al menos un fondo de color: la primera escena que lo admita pasa a amarillo.
    if escenas and all(isinstance(e, dict) and e.get("look", "oscuro") == "oscuro" for e in escenas):
        for e in escenas:
            if e.get("tipo") in rv.LOOK_EN:
                e["look"] = "amarillo"
                break
    return p


def validar(p: dict) -> None:
    escenas = (p.get("guion") or {}).get("escenas") or []
    if not 3 <= len(escenas) <= 7:
        raise SystemExit(f"El guion trae {len(escenas)} escenas; se esperan de 4 a 6.")
    if escenas[-1].get("tipo") != "cierre":
        raise SystemExit("La última escena debe ser de tipo \"cierre\".")
    sin_voz = [i for i, e in enumerate(escenas, 1) if not str(e.get("voz", "")).strip()]
    if sin_voz:
        raise SystemExit(f"Escenas sin \"voz\": {sin_voz}")
    if not p.get("solo_video") and not (p.get("banner") or {}).get("titulo"):
        raise SystemExit("La propuesta no trae banner.")


# ---------- Voz ----------
def voz_elevenlabs(guion: dict, ruta_json: Path) -> dict | None:
    """Locución con ElevenLabs y duración exacta de cada escena según los tiempos de cada letra."""
    clave = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not clave:
        return None
    sys.path.insert(0, str(CARPETA))
    import recolector
    voz = recolector.voz_de_turno()
    escenas = guion["escenas"]
    textos = [str(e["voz"]).strip() for e in escenas]
    texto = " ".join(textos)
    cuerpo = json.dumps({
        "text": texto,
        "model_id": os.environ.get("ELEVENLABS_MODEL", "eleven_v4"),
        "voice_settings": {"stability": 0.40, "similarity_boost": 0.85, "style": 0.40, "use_speaker_boost": True},
    }).encode()
    peticion = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voz['voice_id']}/with-timestamps?output_format=mp3_44100_128",
        data=cuerpo, headers={"xi-api-key": clave, "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(peticion, timeout=120) as r:
        datos = json.loads(r.read())
    audio = base64.b64decode(datos["audio_base64"])
    if len(audio) < 20_000:
        raise RuntimeError("audio de ElevenLabs demasiado corto")
    inicios_letra = datos["alignment"]["character_start_times_seconds"]
    finales_letra = datos["alignment"]["character_end_times_seconds"]
    # Inicio de cada escena = tiempo de su primera letra (los textos van unidos con un espacio).
    pos, inicios = 0, []
    for t in textos:
        inicios.append(inicios_letra[min(pos, len(inicios_letra) - 1)])
        pos += len(t) + 1
    fin = finales_letra[-1]
    duraciones = [round(inicios[i + 1] - inicios[i], 3) for i in range(len(inicios) - 1)]
    duraciones.append(round(fin - inicios[-1] + 1.2, 3))   # cola para el cierre
    duraciones[0] = round(duraciones[0] + inicios[0], 3)
    mp3 = ruta_json.with_suffix(".mp3")
    mp3.write_bytes(audio)
    for e, d in zip(escenas, duraciones):
        e["duracion"] = max(1.2, d)
    guion.update({"audio": mp3.relative_to(CARPETA).as_posix(), "sincronia": "exacta", "voz_motor": "elevenlabs"})
    return {"motor": "elevenlabs", "voz": voz["nombre"], "voice_id": voz["voice_id"]}


def poner_voz(guion: dict, ruta_json: Path, permitir_elevenlabs: bool) -> dict:
    # ElevenLabs que falla (clave vencida, sin créditos, red, 429…) NO es un error: se pasa en silencio a la voz local.
    # Solo si tampoco sale la voz local (dos intentos) hay error, y ahí sí se cuenta por qué fallaron las dos.
    fallo_eleven = None
    if permitir_elevenlabs:
        try:
            r = voz_elevenlabs(guion, ruta_json)
            if r:
                ruta_json.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
                return r
        except Exception as err:                       # sin créditos, red, HTTP 401/429, límite o respuesta rara -> voz local
            fallo_eleven = err
    ruta_json.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        correr("voz_local.py", str(ruta_json.relative_to(CARPETA)))
    except Exception:
        try:
            correr("voz_local.py", str(ruta_json.relative_to(CARPETA)))   # segundo intento, también en silencio
        except Exception as err_local:
            antes = f"ElevenLabs falló ({fallo_eleven}) y " if fallo_eleven else ""
            raise RuntimeError(f"No se pudo generar la voz: {antes}la voz local falló dos veces ({err_local}).") from err_local
    try:
        guion.update(json.loads(ruta_json.read_text(encoding="utf-8")))   # voz_local.py escribió audio y motor
    except (OSError, ValueError):
        pass
    if guion.get("voz_local_motor") == "chatterbox":
        clonada = (CARPETA / "recursos" / "voz" / "referencia.wav").exists()
        return {"motor": "local", "voz": "Chatterbox (tu voz)" if clonada else "Chatterbox"}
    return {"motor": "local", "voz": "Piper (respaldo)"}


# ---------- Principal ----------
def musica_reciente(ruta_json: Path) -> list[str]:
    """Los estilos de música de los últimos Reels publicados, del más viejo al más nuevo."""
    usados = []
    for f in sorted((CARPETA / "videos").glob("20*.json"))[-12:]:
        try:
            if f != ruta_json:
                usados.append(json.loads(f.read_text(encoding="utf-8")).get("musica"))
        except (OSError, ValueError, AttributeError):
            continue
    return [u for u in usados if isinstance(u, str)]


def poner_sonidos_reales(guion: dict, durs: list[float], args: list[str], voz: Path, mezcla: Path) -> dict | None:
    """Efectos grabados (earshot, real-sfx y Openverse) sobre la música sin efectos; None si no se pudo y toca usar los sintéticos."""
    import sonidos_reales
    if not sonidos_reales.disponible():
        return None
    import tempfile
    with tempfile.TemporaryDirectory(prefix="jdt-sonidos-") as tmp:
        try:
            base = Path(tmp) / "musica.mp3"
            correr(*[str(base) if a == args[4] else a for a in args], "--sin-efectos")
            return sonidos_reales.mezclar(guion, durs, base, voz, mezcla, Path(tmp) / "trabajo")
        except Exception as err:                           # noqa: BLE001 - nunca tumba el Reel
            print(f"AVISO: sin sonidos reales ({err}); van los efectos de siempre.", file=sys.stderr)
            return None


def poner_musica(guion: dict, ruta_json: Path) -> dict | None:
    """Música de fondo, whoosh en cada cambio de escena e impacto cuando aterriza el logo del cierre (musica.py).

    Los Reels de referencia del dueño (2026-12-16) llevan todos música y efectos pegados a los cortes; la oficina
    sacaba solo la voz. La mezcla queda en guion["audio_mezcla"] y guion["audio"] sigue siendo la voz sola
    (la usan la sincronía y la inspección). Si algo falla, el video sale con la voz sola: nunca rompe el render.
    """
    if guion.get("sincronia") != "exacta" or not guion.get("audio"):
        return None
    try:
        sys.path.insert(0, str(CARPETA))
        import render_video
        voz = CARPETA / guion["audio"]
        durs = render_video.repartir(guion, voz)
        inicios, acum = [], 0.0
        for d in durs:
            inicios.append(acum)
            acum += d
        cortes = ",".join(f"{x:.2f}" for x in inicios[1:])
        logo = inicios[-1] + 0.45                          # el logo del cierre aterriza ~0,45 s después de entrar
        ritmo = f"{inicios[1]:.2f},{inicios[-1]:.2f}" if len(inicios) > 2 else None
        mezcla = voz.with_name(voz.stem + "-mezcla.mp3")
        args = ["musica.py", "--voz", str(voz.relative_to(CARPETA)), "--salida", str(mezcla.relative_to(CARPETA)),
                "--cortes", cortes, "--logo", f"{logo:.2f}", "--duracion", f"{acum:.2f}", "--retardo", "0"]
        if ritmo:
            args += ["--ritmo", ritmo]
        import musica
        semilla = zlib.crc32((ruta_json.stem + str(guion.get("concepto", ""))).encode())
        estilo = musica.elegir(semilla, musica_reciente(ruta_json))
        args += ["--estilo", estilo, "--semilla", str(semilla)]
        guion.pop("efectos", None)
        efectos = poner_sonidos_reales(guion, durs, args, voz, mezcla)
        if efectos:
            guion["efectos"] = efectos                     # con esto JDT Estudio no vuelve a poner los sintéticos encima
        else:
            correr(*args)
        guion["audio_mezcla"] = mezcla.relative_to(CARPETA).as_posix()
        guion["musica"] = estilo                           # con esto el siguiente Reel elige otra
        ruta_json.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"mezcla": guion["audio_mezcla"], "cortes": len(inicios) - 1, "efectos": "reales" if efectos else "sinteticos", "estilo": estilo}
    except Exception as err:                               # noqa: BLE001 - sin música, pero con video
        print(f"AVISO: no pude mezclar la música ({err}); el video sale con la voz sola.", file=sys.stderr)
        return None


def renderizar(p: dict, permitir_elevenlabs: bool = True, registrar_estado: bool = True) -> dict:
    p = normalizar(p)
    validar(p)
    ahora = datetime.now(BOGOTA)
    base = f"{ahora:%Y-%m-%d-%H%M}-{slug_limpio(p.get('slug') or p['tema']['titulo'])}"
    (CARPETA / "videos").mkdir(exist_ok=True)
    (CARPETA / "banners").mkdir(exist_ok=True)
    (CARPETA / "borradores").mkdir(exist_ok=True)

    # 1) Guion
    guion = dict(p["guion"])
    guion["salida"] = f"videos/{base}.mp4"
    guion["origen"] = "oficina de agentes"
    guion["validacion"] = f"oficina: nota {p.get('nota', '?')} del revisor + aprobado por el dueño"
    ruta_guion = CARPETA / "videos" / f"{base}.json"

    # 2) Voz
    voz = poner_voz(guion, ruta_guion, permitir_elevenlabs)
    guion = json.loads(ruta_guion.read_text(encoding="utf-8"))   # trae audio y duraciones que dejó la voz
    musica = poner_musica(guion, ruta_guion)
    if musica:
        voz["musica"] = musica

    # 3) Video: motor 3 (HyperFrames + GSAP) si Lia mandó HTML; si no, el motor Pillow con sus escenas de código.
    if guion.get("hyperframes"):
        import hyperframes_render
        (CARPETA / "html").mkdir(exist_ok=True)
        (CARPETA / "html" / f"{base}-hyperframes.html").write_text(guion["hyperframes"], encoding="utf-8")   # la fuente queda en el repo
        pista = guion.get("audio_mezcla") or guion.get("audio")
        salida_video = hyperframes_render.renderizar(guion, CARPETA / guion["salida"], CARPETA / pista if pista else None)
    else:
        r = correr("render_video.py", str(ruta_guion.relative_to(CARPETA)))
        salida_video = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}

    # Muestra de escenas nuevas (Lía): sólo el video, antes de que exista el banner.
    if p.get("solo_video"):
        return {
            "base": base, "video": guion["salida"], "guion": f"videos/{base}.json", "banner": None,
            "audio": json.loads(ruta_guion.read_text(encoding="utf-8")).get("audio"),
            "voz": voz, "motor_banner": None, "estilo_banner": None,
            "duracion_s": salida_video.get("duracion_s"), "solo_video": True,
        }

    # 4) Banner (estilo de moda que toque hoy)
    banner = dict(p["banner"])
    banner["salida"] = f"banners/{base}.png"
    import iconos
    if banner.get("icono") and banner["icono"] not in iconos.ICONOS:   # por si llega sin validar: mejor sin icono que sin banner
        print(f"AVISO: icono '{banner['icono']}' no existe; el banner sale sin icono.", file=sys.stderr)
        banner.pop("icono")
    if not banner.get("estilo"):
        try:
            elegido = json.loads(correr("estilos.py", "--elegir").stdout)
            banner["estilo"] = elegido.get("banner", {}).get("id") or elegido.get("banner")
        except Exception:
            pass
    ruta_banner = CARPETA / "banners" / f"{base}.json"
    ruta_banner.write_text(json.dumps(banner, ensure_ascii=False, indent=2), encoding="utf-8")
    motor_banner = "html"
    if correr("render_banner_html.py", str(ruta_banner.relative_to(CARPETA)), permitir_error=True).returncode != 0:
        banner.pop("estilo", None)
        ruta_banner.write_text(json.dumps(banner, ensure_ascii=False, indent=2), encoding="utf-8")
        correr("render_banner.py", str(ruta_banner.relative_to(CARPETA)))
        motor_banner = "clasico"

    # 5) Captions y borrador (historial, mezcla y rotaciones se registran al publicar)
    (CARPETA / "videos" / f"{base}.caption.txt").write_text(p.get("caption", "").strip() + "\n", encoding="utf-8")
    (CARPETA / "banners" / f"{base}.caption.txt").write_text(p.get("caption_banner", "").strip() + "\n", encoding="utf-8")
    tema, tema_banner = p["tema"], p.get("banner_tema") or {}
    agentes = "\n".join(f"- {k}: {v}" for k, v in (p.get("agentes") or {}).items())
    (CARPETA / "borradores" / f"{base}.md").write_text(f"""# {tema['titulo']}

- Origen: oficina de agentes (propuesta {p.get('id', '?')}), aprobada por el dueño en /admin.
- Tipo de pieza: {p.get('tipo', '?')} · Nota del revisor: {p.get('nota', '?')}/10
- Fuente: {tema.get('url', '')} · Servicio: {tema.get('servicio', '')}
- Voz: {voz['motor']} ({voz['voz']}) · Banner: motor {motor_banner}, estilo {banner.get('estilo', 'por defecto')}
- Banner sobre: {tema_banner.get('titulo', banner['titulo'])}

## Quién hizo qué
{agentes or '- (sin detalle)'}

## Concepto
{guion.get('concepto', '')}

## Caption del Reel
{p.get('caption', '')}

## Caption del banner
{p.get('caption_banner', '')}
""", encoding="utf-8")

    resultado = {
        "base": base,
        "video": guion["salida"], "guion": f"videos/{base}.json", "banner": banner["salida"],
        "audio": json.loads(ruta_guion.read_text(encoding="utf-8")).get("audio"),
        "voz": voz, "motor_banner": motor_banner, "estilo_banner": banner.get("estilo"),
        "duracion_s": salida_video.get("duracion_s"),
    }
    if registrar_estado:
        registrar(p, resultado)
    return resultado


def registrar(p: dict, r: dict) -> None:
    """Deja constancia en el repo de lo publicado: historial de temas, mezcla, estilo del banner y voz usada."""
    tema, tema_banner = p["tema"], p.get("banner_tema") or {}
    correr("recolector.py", "--marcar", tema.get("url") or f"jdt:{r['base']}", tema["titulo"], permitir_error=True)
    if tema_banner.get("url"):
        correr("recolector.py", "--marcar", tema_banner["url"], tema_banner.get("titulo", p["banner"]["titulo"]), permitir_error=True)
    if p.get("tipo"):
        correr("mezcla.py", "--marcar", r["base"], p["tipo"], permitir_error=True)
    if r.get("estilo_banner"):
        correr("estilos.py", "--elegir", f"banner={r['estilo_banner']}", permitir_error=True)
    voz = r.get("voz") or {}
    if voz.get("voice_id"):                      # la rotación de voces avanza solo con lo publicado
        (CARPETA / "voz_estado.json").write_text(json.dumps(
            {"nombre": voz.get("voz"), "voice_id": voz["voice_id"], "asignada": datetime.now().isoformat(timespec="seconds")},
            ensure_ascii=False, indent=2), encoding="utf-8")


def archivos_de(base: str) -> list[Path]:
    return sorted(f for carpeta in ("videos", "banners", "borradores", "html") for f in (CARPETA / carpeta).glob(f"{base}*") if f.is_file())


def guardar_previa(p: dict, destino: Path, permitir_elevenlabs: bool) -> dict:
    """Renderiza sin registrar nada y deja los archivos en destino/ (videos/, banners/, borradores/) con meta.json."""
    r = renderizar(p, permitir_elevenlabs, registrar_estado=False)
    try:                                                # lo que los agentes no pueden ver ni oir, en datos y texto (nunca rompe la previa)
        import inspeccion
        inf = inspeccion.escribir(r["base"])
        r["informe"] = {k: inf.get(k) for k in ("resumen", "graves", "avisos", "hoja", "coincide_con_guion")}
        try:                                            # la imagen que mira el revisor visual de la oficina antes de tu bandeja
            r["informe"]["revision"] = inspeccion.hoja_de_revision(r["base"])
        except Exception as err:                        # noqa: BLE001
            print(f"AVISO: no se pudo armar la hoja del revisor visual ({err}).", file=sys.stderr)
        r["informe"]["audio"] = {k: (inf.get("audio") or {}).get(k) for k in ("duracion_s", "palabras_por_min", "pausas", "pausa_mas_larga_s", "tono")}
    except Exception as err:                            # noqa: BLE001
        print(f"AVISO: no se pudo generar el informe de inspeccion ({err}).", file=sys.stderr)
    destino.mkdir(parents=True, exist_ok=True)
    copiados = []
    for f in archivos_de(r["base"]):
        rel = f.relative_to(CARPETA)
        (destino / rel.parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, destino / rel)
        copiados.append(rel.as_posix())
    r["archivos"] = copiados
    (destino / "meta.json").write_text(json.dumps({**r, "propuesta": p.get("id")}, ensure_ascii=False, indent=2), encoding="utf-8")
    return r


def publicar_previa(p: dict, origen: Path) -> dict:
    """Pasa al repo los archivos ya revisados de la vista previa (sin volver a renderizar) y registra el estado."""
    meta = json.loads((origen / "meta.json").read_text(encoding="utf-8"))
    for rel in meta["archivos"]:
        if rel.endswith(".revision.jpg"):              # solo sirve para revisar la vista previa: no engorda main
            continue
        destino = CARPETA / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen / rel, destino)
    registrar(p, meta)
    return meta


CIERRE_VALIDO = {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt"}


def revisar_propuesta(p: dict) -> list[str]:
    """Todos los errores que impedirían renderizar la propuesta, sin crear archivos en el repositorio."""
    sys.path.insert(0, str(CARPETA))
    import caption
    import render_banner_html
    import render_video
    import sincronia

    errores: list[str] = []
    p = normalizar(p)

    def intentar(prefijo: str, funcion, *args) -> None:
        try:
            funcion(*args)
        except SystemExit as err:
            errores.append(f"{prefijo}: {err}")
        except Exception as err:                      # noqa: BLE001 — se informa tal cual al modelo
            errores.append(f"{prefijo}: {type(err).__name__}: {err}")

    intentar("propuesta", validar, p)
    guion = dict(p.get("guion") or {})
    escenas = guion.get("escenas") or []
    if escenas:
        # render_video.validar se detiene en el primer error. Para que el equipo corrija todo en una sola
        # pasada, cada escena se valida por separado (con un cierre válido de compañía) y se renumera el mensaje.
        if not 2 <= len(escenas) <= 8:
            errores.append("guion: El guion debe tener entre 2 y 8 escenas.")
        hf = bool(guion.get("hyperframes"))
        if hf:
            # Motor 3 (HyperFrames + GSAP): Lia manda un HTML; se revisa (red, determinismo, paleta, escenas) y con
            # `hyperframes lint` si hay Node. Sus errores son del animador. El cierre lo pone el sistema.
            import hyperframes_render
            errores += ["animador: " + e for e in hyperframes_render.revisar_guion(guion)]
        # Escenas de código del animador (sin plantillas): se revisan y se prueban UNA vez; sus errores son del animador.
        codigo = {} if hf else (guion.get("escenas_codigo") or {})
        errores_codigo = render_video.escenas_codigo.probar(guion, render_video) if codigo else []
        errores += ["animador: " + e for e in errores_codigo]
        if codigo:
            for i, escena in enumerate(escenas[:-1], 1):
                if escena.get("tipo") not in codigo:
                    errores.append(f"animador: la escena {i} no tiene código propio (tipo «{escena.get('tipo')}»); cada escena menos el cierre debe ser una escena de código.")
        for i, escena in enumerate(escenas, 1):
            if errores_codigo or (hf and escena.get("tipo") != "cierre"):
                continue                                    # en HyperFrames solo el cierre usa las reglas del motor Pillow
            sola = [escena, CIERRE_VALIDO] if escena.get("tipo") != "cierre" else [CIERRE_VALIDO, escena]
            try:
                render_video.validar({**guion, "escenas": sola})
            except SystemExit as err:
                errores.append("guion: " + re.sub(r"^Escena [12]\b", f"Escena {i}", str(err)))
            except Exception as err:                  # noqa: BLE001 — se informa tal cual al modelo
                errores.append(f"guion: Escena {i}: {type(err).__name__}: {err}")
        base = f"{datetime.now(BOGOTA):%Y-%m-%d-%H%M}-{slug_limpio(p.get('slug') or p.get('tema', {}).get('titulo', 'x'))}"
        if not hf:                                          # cada HTML de Lia ya es único: la regla de variedad era de las plantillas
            intentar("guion (variedad)", render_video.revisar_repeticion, guion, CARPETA / "videos" / f"{base}.json")
        voz = " ".join(str(e.get("voz", "")) for e in escenas)
        palabras = {sincronia.norm(w) for w in voz.split()}
        marcas = sorted(m for m in sincronia.MARCAS if sincronia.norm(m) in palabras or ("." in m and m in voz.lower()))
        if marcas:
            errores.append(f"voz: nombra marcas de terceros ({', '.join(marcas)}); reescribe esas frases sin nombrarlas.")
        largo = len(re.sub(r"\s+", " ", voz))
        if not 220 <= largo <= 340:
            # Con el conteo por escena la guionista sabe exactamente dónde recortar (antes adivinaba y se pasaba otra vez).
            por_escena = ", ".join(f"{i}: {len(str(e.get('voz', '')))}" for i, e in enumerate(escenas, 1))
            meta = "quita" if largo > 340 else "agrega"
            cuanto = largo - 300 if largo > 340 else 260 - largo
            errores.append(f"voz: la locución completa tiene {largo} caracteres; debe tener entre 220 y 340. "
                           f"{meta.capitalize()} unos {cuanto} caracteres para quedar cerca de {300 if largo > 340 else 260} "
                           f"(caracteres por escena: {por_escena}).")
    banner = dict(p.get("banner") or {})
    banner.setdefault("estilo", next(iter(render_banner_html.FUNCIONES)))
    if banner:
        intentar("banner", render_banner_html.validar, banner)
        # El icono se revisaba recién al dibujar: un nombre inventado («factura») tumbaba la vista previa.
        import iconos
        if banner.get("icono") and banner["icono"] not in iconos.ICONOS:
            errores.append(f"banner: el icono '{banner['icono']}' no existe; usa uno de: {', '.join(iconos.NOMBRES)}.")
    import reglas_contenido
    dicho = " | ".join(f"{e.get('voz', '')} | {e.get('texto', '')}" for e in escenas if isinstance(e, dict))
    errores += ["voz: " + e for e in reglas_contenido.promesas(dicho)]
    errores += ["banner: " + e for e in reglas_contenido.promesas(reglas_contenido.texto_banner(banner))]
    if not es_muestra(p):
        errores += ["banner: " + e for e in reglas_contenido.tema_del_banner(banner, p.get("caption_banner", ""), p.get("banner_tema") or {})]
    for nombre in ("caption", "caption_banner"):
        errores += [f"{nombre}: {e}" for e in reglas_contenido.promesas(p.get(nombre) or "")]
        for problema in caption.validar(str(p.get(nombre) or "")):
            errores.append(f"{nombre}: {problema}")
    return errores


def es_muestra(p: dict) -> bool:
    """Las muestras (cambios de codigo y 'Generar muestra') repiten una pieza existente: no se comparan con los videos anteriores."""
    return str(p.get("id") or "").startswith("cambio-") or p.get("slug") == "muestra"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    propuesta = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    if "--previa" in sys.argv and es_muestra(propuesta):
        os.environ["JDT_MUESTRA"] = "1"          # lo heredan render_video.py y la validacion de variedad
    if "--validar" in sys.argv:
        errores = revisar_propuesta(propuesta)
        print(json.dumps({"ok": not errores, "errores": errores}, ensure_ascii=False))
        return
    if "--previa" in sys.argv:
        r = guardar_previa(propuesta, Path(args[1]), "--sin-voz-elevenlabs" not in sys.argv)
        print(json.dumps(r, ensure_ascii=False))
        return
    if "--publicar" in sys.argv:
        print(json.dumps(publicar_previa(propuesta, Path(args[1])), ensure_ascii=False))
        return
    print(json.dumps(renderizar(propuesta, "--sin-voz-elevenlabs" not in sys.argv), ensure_ascii=False))


if __name__ == "__main__":
    main()
