"""Informe de inspeccion: lo que un agente no puede ver ni oir, convertido en datos y texto.

Para cada pieza renderizada (video + voz + banner) mide la voz (velocidad, pausas, variacion de tono, que no se corte),
revisa que cada escena alcance a decir su texto, saca una hoja de contacto con dos cuadros por escena y, si esta
disponible faster-whisper, transcribe la voz para compararla con el guion. Nunca rompe el render: si algo falla, el
informe lo dice y sigue.

    python inspeccion.py <base>            # base = nombre sin extension, con videos/<base>.mp4 ya generado
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
SR = 16000

# Umbrales (palabras por minuto, semitonos, segundos). Se ven en el informe para que el agente sepa contra que se mide.
WPM_RAPIDA, WPM_LENTA = 190, 105
TONO_PLANO_ST = 1.5
PAUSA_LARGA_S = 1.5
PALABRAS_POR_S_ESCENA = 3.6
SIN_PAUSAS_S = 15.0          # una voz de mas de esto sin ningun respiro de 0.2 s suele ser relleno o balbuceo
MODELO_WHISPER = "small"
RECUERDO_MIN = 0.75          # parte del texto que se tiene que oir
SOBRANTES_MIN, SOBRANTES_PROP = 2, 0.15   # palabras inventadas toleradas (errores de Whisper): max(2, 15 % del texto)


def _ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def decodificar(ruta: Path, sr: int = SR):
    """Audio de un mp4/mp3/wav como array float32 mono; None si no tiene pista de audio."""
    import numpy as np
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(ruta), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, dtype=np.float32)


def metricas_audio(y, sr: int = SR) -> dict:
    """Velocidad de habla (sin contar el aire inicial y final), pausas y variacion de tono de una señal mono."""
    import numpy as np
    y = np.asarray(y, dtype=np.float32)
    dur = len(y) / sr
    if dur < 0.3 or not np.isfinite(y).all() or float(np.max(np.abs(y))) < 1e-4:
        return {"duracion_s": round(dur, 2), "silencio_total": True}
    paso = int(sr * 0.02)
    n = len(y) // paso
    rms = np.sqrt(np.mean(y[: n * paso].reshape(n, paso) ** 2, axis=1) + 1e-12)
    umbral = max(float(rms.max()) * 0.03, 1e-4)
    voz = rms > umbral
    idx = np.flatnonzero(voz)
    habla_ini, habla_fin = (idx[0] * 0.02, (idx[-1] + 1) * 0.02) if len(idx) else (0.0, dur)
    # pausas internas: tramos silenciosos de 0.35 s o mas entre el principio y el final del habla
    pausas, respiros, tramo = [], 0, 0
    for i in range(int(habla_ini / 0.02), int(habla_fin / 0.02)):
        if not voz[i]:
            tramo += 1
        else:
            if tramo * 0.02 >= 0.35:
                pausas.append(tramo * 0.02)
            if tramo * 0.02 >= 0.2:
                respiros += 1
            tramo = 0
    # tono por autocorrelacion en tramos con voz
    ventana, salto = int(sr * 0.04), int(sr * 0.02)
    lmin, lmax = int(sr / 400), int(sr / 70)
    f0 = []
    for ini in range(0, len(y) - ventana, salto):
        tr = y[ini: ini + ventana]
        if float(np.sqrt(np.mean(tr ** 2))) < umbral * 1.5:
            continue
        tr = tr - tr.mean()
        ac = np.fft.irfft(np.abs(np.fft.rfft(tr, 2 * ventana)) ** 2)[:ventana]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lag = lmin + int(np.argmax(ac[lmin:lmax]))
        if ac[lag] > 0.45:
            f0.append(sr / lag)
    tono = {}
    if len(f0) >= 20:
        st = 12 * np.log2(np.array(f0) / float(np.median(f0)))
        tono = {"mediana_hz": round(float(np.median(f0))), "variacion_st": round(float(np.std(st)), 2),
                "rango_st": round(float(np.percentile(st, 90) - np.percentile(st, 10)), 2)}
    return {"duracion_s": round(dur, 2), "habla_s": round(habla_fin - habla_ini, 2), "inicio_habla_s": round(habla_ini, 2),
            "pausas": len(pausas), "pausa_mas_larga_s": round(max(pausas), 2) if pausas else 0.0, "respiros": respiros, "tono": tono,
            "silencio_total": False}


def _norm(t: str) -> list[str]:
    t = unicodedata.normalize("NFD", str(t).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9ñ]+", t)


_MODELO_WHISPER = {}


def modelo_whisper():
    """El modelo se carga una vez por proceso. "small": "tiny" se inventaba o se comia palabras y no servia para juzgar."""
    if MODELO_WHISPER not in _MODELO_WHISPER:
        from faster_whisper import WhisperModel
        _MODELO_WHISPER[MODELO_WHISPER] = WhisperModel(MODELO_WHISPER, device="cpu", compute_type="int8")
    return _MODELO_WHISPER[MODELO_WHISPER]


def transcribir_palabras(y) -> tuple[list[tuple[str, float]] | None, str]:
    """([(palabra, segundo_de_inicio)], motivo_si_no). Usa faster-whisper si esta instalado; nunca es obligatorio."""
    try:
        import faster_whisper  # noqa: F401
    except Exception:                                   # noqa: BLE001
        return None, "faster-whisper no esta instalado"
    try:
        segs, _ = modelo_whisper().transcribe(y, language="es", beam_size=1, word_timestamps=True)
        return [(w.word.strip(), float(w.start)) for s in segs for w in (s.words or []) if w.word.strip()], ""
    except Exception as err:                            # noqa: BLE001
        return None, f"no se pudo transcribir: {str(err)[:120]}"


def transcribir(y) -> tuple[str | None, str]:
    """(texto, motivo_si_no)."""
    palabras, motivo = transcribir_palabras(y)
    return (" ".join(p for p, _ in palabras).strip(), "") if palabras is not None else (None, motivo)


def _parecidas(a: str, b: str) -> bool:
    """Misma palabra aunque Whisper la escriba un poco distinto (tecnologics/tecnoloyics, reintento/reintentos)."""
    from difflib import SequenceMatcher
    return a == b or (min(len(a), len(b)) >= 4 and SequenceMatcher(None, a, b).ratio() >= 0.75)


def comparar_palabras(esperado: str, oido: str, tambien: str = "") -> dict:
    """Compara en las dos direcciones: cuanto del guion se oye (recuerdo) y cuanto de lo que se oye esta en el
    guion (precision). Sin la precision, una voz que balbucea despues del texto pasaba con 90 % o mas.
    `tambien` = otra forma valida del texto (p. ej. como se le mando al TTS: «jota de te» por «JDT»)."""
    a, b, t = _norm(esperado), _norm(oido), _norm(tambien)
    validas = a + t

    def recuerdo(ref: list[str]) -> float:
        usadas = [False] * len(ref)
        for w in b:
            for i, e in enumerate(ref):
                if not usadas[i] and _parecidas(w, e):
                    usadas[i] = True
                    break
        return sum(usadas) / len(ref) if ref else 1.0

    sobrantes = [w for w in b if not any(_parecidas(w, e) for e in validas)]
    return {"n": len(a), "recuerdo": max(recuerdo(a), recuerdo(t) if t else 0.0),
            "precision": ((len(b) - len(sobrantes)) / len(b)) if b else (1.0 if not a else 0.0),
            "sobrantes": sobrantes}


def voz_sana(esperado: str, oido: str, tambien: str = "") -> tuple[bool, str]:
    """¿La voz dijo lo escrito y nada mas? Lo usan la inspeccion (por escena) y voz_local.py (por frase, antes de aceptarla)."""
    return voz_sana_desde(comparar_palabras(esperado, oido, tambien))


def voz_sana_desde(c: dict) -> tuple[bool, str]:
    n = c.get("n", 0)
    if c["recuerdo"] < RECUERDO_MIN:
        return False, f"solo se oye el {round(c['recuerdo'] * 100)}% del texto"
    if len(c["sobrantes"]) > max(SOBRANTES_MIN, round(n * SOBRANTES_PROP)):
        return False, f"dice {len(c['sobrantes'])} palabras que no estan en el texto («{' '.join(c['sobrantes'][:8])}»)"
    return True, ""


def parecido_palabras(esperado: str, oido: str) -> float:
    a, b = _norm(esperado), _norm(oido)
    if not a:
        return 1.0
    pool = {}
    for w in b:
        pool[w] = pool.get(w, 0) + 1
    ok = 0
    for w in a:
        if pool.get(w, 0) > 0:
            pool[w] -= 1
            ok += 1
    return ok / len(a)


def _textos(esc: dict) -> list[str]:
    """Los textos que se ven en la escena (frases, titulos, items...), no los campos de formato."""
    omitir = {"tipo", "look", "camara", "voz", "fx", "icono", "color"}
    salida: list[str] = []

    def recorrer(v):
        if isinstance(v, str) and v.strip():
            salida.append(v.strip())
        elif isinstance(v, (list, tuple)):
            for x in v:
                recorrer(x)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k not in omitir:
                    recorrer(x)

    for k, v in esc.items():
        if k not in omitir:
            recorrer(v)
    return salida[:6]


def alertas_de(escenas: list[dict], audio: dict, dur_video: float | None, parecido: float | None,
               comparacion: dict | None = None) -> tuple[list[str], list[str]]:
    """(graves, avisos). Graves = fallos objetivos que justifican devolver el cambio; avisos = datos para mejorar."""
    graves, avisos = [], []
    for e in escenas:
        if e.get("fallo_voz"):
            graves.append(f"Escena {e['n']} ({e.get('tipo')}): la voz {e['fallo_voz']}. Hay que regenerar esa voz.")
    if comparacion and not any(e.get("fallo_voz") for e in escenas):
        ok, motivo = voz_sana_desde(comparacion)
        if not ok:
            graves.append(f"La voz {motivo}: no esta diciendo solo lo escrito. Hay que regenerarla.")
    if audio.get("sin_pista"):
        graves.append("El video no tiene pista de audio.")
        return graves, avisos
    if audio.get("silencio_total"):
        graves.append("La voz esta en silencio.")
        return graves, avisos
    if dur_video and audio.get("duracion_s", 0) > dur_video + 0.6 and audio.get("habla_s", 0) > dur_video:
        graves.append(f"La voz dura {audio['duracion_s']} s y el video {dur_video} s: la voz se corta.")
    if parecido is not None and parecido < 0.35:
        graves.append(f"Lo que se oye coincide solo en un {round(parecido * 100)}% con el guion: la voz no esta diciendo lo escrito.")
    wpm = audio.get("palabras_por_min")
    if wpm and wpm > WPM_RAPIDA:
        avisos.append(f"La voz va muy rapida: {wpm} palabras por minuto (comodo: {WPM_LENTA}-{WPM_RAPIDA}).")
    elif wpm and wpm < WPM_LENTA:
        avisos.append(f"La voz va lenta: {wpm} palabras por minuto (comodo: {WPM_LENTA}-{WPM_RAPIDA}).")
    st = (audio.get("tono") or {}).get("variacion_st")
    if st is not None and st < TONO_PLANO_ST:
        avisos.append(f"El tono es casi plano (variacion {st} semitonos; una voz natural ronda 2 a 4): suena robotica.")
    if audio.get("respiros") == 0 and audio.get("habla_s", 0) > SIN_PAUSAS_S:
        avisos.append(f"La voz habla {audio['habla_s']} s seguidos sin ningun respiro: suele ser relleno o balbuceo del TTS; escuchala.")
    if audio.get("pausa_mas_larga_s", 0) > PAUSA_LARGA_S:
        avisos.append(f"Hay un silencio de {audio['pausa_mas_larga_s']} s en medio de la voz.")
    for e in escenas:
        if e.get("palabras") and e.get("dur_s") and e["palabras"] / e["dur_s"] > PALABRAS_POR_S_ESCENA:
            avisos.append(f"La escena {e['n']} ({e['tipo']}) tiene {e['palabras']} palabras en {e['dur_s']} s: no alcanza a decirse con calma.")
    if parecido is not None and 0.35 <= parecido < 0.7:
        avisos.append(f"Lo que se oye coincide en un {round(parecido * 100)}% con el guion (puede haber palabras mal pronunciadas).")
    return graves, avisos


def hoja_de_contacto(base: str, destino_jpg: Path) -> dict:
    """Hoja con 2 cuadros por escena usando el modo --hoja de render_video; deja solo un JPG liviano."""
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        hoja = Path(tmp) / "hoja.png"
        r = subprocess.run([sys.executable, str(CARPETA / "render_video.py"), f"videos/{base}.json", "--hoja", str(hoja)],
                           capture_output=True, text=True, cwd=CARPETA, errors="replace")
        if r.returncode != 0 or not hoja.exists():
            # Escenas que render_video no sabe dibujar (HyperFrames, código): la hoja sale del mp4 ya renderizado.
            try:
                return hoja_desde_video(base, destino_jpg)
            except Exception as err:                    # noqa: BLE001
                raise RuntimeError(f"{(r.stderr or r.stdout or 'sin salida')[-200:]} / desde el video: {err}") from err
        datos = json.loads(r.stdout.strip().splitlines()[-1])
        Image.open(hoja).convert("RGB").save(destino_jpg, "JPEG", quality=78)
    return datos


def hoja_desde_video(base: str, destino_jpg: Path) -> dict:
    """Hoja de contacto sacada del mp4: dos cuadros por escena (al 30% y al 75% de cada una)."""
    from PIL import Image
    guion = json.loads((CARPETA / "videos" / f"{base}.json").read_text(encoding="utf-8"))
    mp4 = CARPETA / "videos" / f"{base}.mp4"
    durs = [float(e.get("duracion") or 0) for e in guion.get("escenas") or []]
    if not mp4.exists() or not durs or not all(d > 0 for d in durs):
        raise RuntimeError("no hay video o duraciones por escena")
    cuadros, t = [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, d in enumerate(durs):
            fila = []
            for k, frac in enumerate((0.3, 0.75)):
                png = Path(tmp) / f"{i}_{k}.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + d * frac:.2f}", "-i", str(mp4),
                                "-frames:v", "1", "-vf", "scale=216:-2", str(png)], check=True, capture_output=True)
                fila.append(Image.open(png).convert("RGB"))
            cuadros.append(fila)
            t += d
        w, h = cuadros[0][0].size
        hoja = Image.new("RGB", (w * 2, h * len(cuadros)), "black")
        for i, fila in enumerate(cuadros):
            for k, im in enumerate(fila):
                hoja.paste(im.resize((w, h)), (k * w, i * h))
        hoja.save(destino_jpg, "JPEG", quality=78)
    return {"escenas_s": [round(d, 2) for d in durs]}


def hoja_de_revision(base: str, carpeta: Path = CARPETA) -> str | None:
    """Una sola imagen liviana para el revisor visual: arriba el Reel (tres cuadros por escena, numerados) y abajo el banner."""
    from PIL import Image, ImageDraw
    guion = json.loads((carpeta / "videos" / f"{base}.json").read_text(encoding="utf-8"))
    mp4, banner = carpeta / "videos" / f"{base}.mp4", carpeta / "banners" / f"{base}.png"
    durs = [float(e.get("duracion") or 0) for e in guion.get("escenas") or []]
    if not mp4.exists() or not durs or not all(d > 0 for d in durs):
        return None
    ancho, alto, rotulo = 230, 409, 22
    cols = 6                                              # dos escenas por fila
    filas = -(-len(durs) // 2)
    im_banner = Image.open(banner).convert("RGB").resize((720, 900)) if banner.exists() else None
    hoja = Image.new("RGB", (cols * ancho, filas * (alto + rotulo) + (900 + rotulo if im_banner else 0)), "white")
    dibujo, t = ImageDraw.Draw(hoja), 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, d in enumerate(durs):
            for k, momento in enumerate((min(.5, d * .3), d * .6, d * .88)):
                png = Path(tmp) / f"{i}_{k}.png"
                subprocess.run([_ffmpeg(), "-v", "error", "-y", "-ss", f"{t + momento:.2f}", "-i", str(mp4), "-frames:v", "1",
                                "-vf", f"scale={ancho}:{alto}", str(png)], check=True, capture_output=True)
                x, y = (i % 2 * 3 + k) * ancho, i // 2 * (alto + rotulo)
                hoja.paste(Image.open(png).convert("RGB"), (x, y + rotulo))
                dibujo.text((x + 4, y + 5), f"ESCENA {i + 1} - {momento:.1f} s", fill="black")
            t += d
    if im_banner:
        y = filas * (alto + rotulo)
        dibujo.text((4, y + 5), "BANNER", fill="black")
        hoja.paste(im_banner, (0, y + rotulo))
    destino = carpeta / "borradores" / f"{base}.revision.jpg"
    destino.parent.mkdir(exist_ok=True)
    hoja.save(destino, "JPEG", quality=72)
    return f"borradores/{base}.revision.jpg"


def _como_se_lee(texto: str) -> str:
    """El texto tal como se le manda al TTS («jota de te» por «JDT»), para no contar eso como palabras inventadas."""
    try:
        import voz_local
        return voz_local.normalizar(texto)
    except Exception:                                   # noqa: BLE001
        return ""


def revisar_por_escena(escenas: list[dict], oidas: list[tuple[str, float]]) -> None:
    """Reparte lo oido entre las escenas por tiempo y marca `fallo_voz` donde la voz no dice lo escrito o dice
    de mas. Asi el informe dice DONDE esta el fallo (p. ej. el balbuceo despues del cierre)."""
    if not escenas or not all("dur_s" in e for e in escenas):
        return
    inicios, t = [], 0.0
    for e in escenas:
        inicios.append(t)
        t += e["dur_s"]
    for i, e in enumerate(escenas):
        fin = inicios[i + 1] if i + 1 < len(escenas) else float("inf")     # lo que sobra al final cae en el cierre
        oido = " ".join(p for p, ini in oidas if inicios[i] - 0.15 <= ini < fin - 0.15)
        e["oido"] = oido[:300]
        ok, motivo = voz_sana(e["voz"], oido, _como_se_lee(e["voz"]))
        if not ok:
            e["fallo_voz"] = motivo


def inspeccionar(base: str, carpeta: Path = CARPETA, con_hoja: bool = True) -> dict:
    guion = json.loads((carpeta / "videos" / f"{base}.json").read_text(encoding="utf-8"))
    mp4 = carpeta / "videos" / f"{base}.mp4"
    escenas = [{"n": i + 1, "tipo": e.get("tipo"), "look": e.get("look") or "oscuro", "camara": e.get("camara") or "",
                "voz": str(e.get("voz") or ""), "palabras": len(_norm(e.get("voz") or "")), "textos": _textos(e)}
               | ({"dur_s": round(float(e["duracion"]), 2)} if isinstance(e.get("duracion"), (int, float)) else {})
               for i, e in enumerate(guion.get("escenas") or [])]
    informe: dict = {"base": base, "escenas": escenas, "avisos_del_informe": []}
    dur_video = None
    if con_hoja:
        try:
            (carpeta / "borradores").mkdir(exist_ok=True)
            datos = hoja_de_contacto(base, carpeta / "borradores" / f"{base}.hoja.jpg")
            durs = datos.get("escenas_s") or []
            for e, d in zip(escenas, durs):
                e["dur_s"] = d
            dur_video = round(sum(durs), 2) if durs else None
            informe["hoja"] = f"borradores/{base}.hoja.jpg"
        except Exception as err:                           # noqa: BLE001
            informe["avisos_del_informe"].append(f"No se pudo sacar la hoja de contacto: {str(err)[:160]}")
    if dur_video is None and escenas and all("dur_s" in e for e in escenas):
        dur_video = round(sum(e["dur_s"] for e in escenas), 2)      # duraciones que deja la voz (voz_local / ElevenLabs)
    y_video = decodificar(mp4) if mp4.exists() else None
    # Se mide la VOZ SOLA (guion["audio"]): en el mp4 va mezclada con musica, que tapa los silencios
    # (salian "0 pausas") y ensucia la transcripcion. Si no esta, se usa el audio del video.
    voz_sola = carpeta / str(guion.get("audio") or "")
    y = decodificar(voz_sola) if guion.get("audio") and voz_sola.is_file() else None
    if y is None:
        y = y_video
    elif y_video is not None:
        informe["audio_medido"] = "voz sola"
    comparacion = None
    if y is None:
        audio = {"sin_pista": True}
        oido, motivo = None, "sin audio"
    else:
        audio = metricas_audio(y)
        texto_voz = " ".join(e["voz"] for e in escenas if e["voz"])
        palabras = len(_norm(texto_voz))
        if audio.get("habla_s"):
            audio["palabras_por_min"] = round(palabras / audio["habla_s"] * 60)
        oidas, motivo = transcribir_palabras(y) if not audio.get("silencio_total") else (None, "silencio")
        oido = " ".join(p for p, _ in oidas) if oidas is not None else None
        if oidas is not None:
            comparacion = comparar_palabras(texto_voz, oido, _como_se_lee(texto_voz))
            revisar_por_escena(escenas, oidas)
    parecido = comparacion["recuerdo"] if comparacion else None
    if oido is not None:
        informe["transcripcion"] = oido[:1500]
        informe["coincide_con_guion"] = round(parecido, 2)
        informe["sobra_en_la_voz"] = comparacion["sobrantes"][:40]
    elif motivo:
        informe["avisos_del_informe"].append(f"Sin transcripcion: {motivo}.")
    informe["audio"] = audio
    informe["graves"], informe["avisos"] = alertas_de(escenas, audio, dur_video, parecido, comparacion)
    banner = carpeta / "banners" / f"{base}.png"
    if banner.exists():
        try:
            from PIL import Image
            with Image.open(banner) as im:
                informe["banner"] = {"archivo": f"banners/{base}.png", "ancho": im.width, "alto": im.height}
        except Exception:                                  # noqa: BLE001
            pass
    informe["resumen"] = resumen_texto(informe)
    return informe


def resumen_texto(inf: dict) -> str:
    """Texto corto que se le pasa a los agentes (Tomas, Sofi, el desarrollador)."""
    a = inf.get("audio") or {}
    t = a.get("tono") or {}
    lineas = ["INFORME DE INSPECCION DE LA PIEZA (medido sobre el video ya renderizado"
              + ("; la voz se mide sola, sin musica" if inf.get("audio_medido") == "voz sola" else "") + "):"]
    if a.get("sin_pista"):
        lineas.append("- Voz: el video NO tiene audio.")
    elif a.get("silencio_total"):
        lineas.append("- Voz: silencio total.")
    else:
        lineas.append(f"- Voz: {a.get('duracion_s')} s, {a.get('palabras_por_min', '?')} palabras/min, {a.get('pausas', 0)} pausas "
                      f"(la mayor {a.get('pausa_mas_larga_s', 0)} s), tono {('variacion ' + str(t['variacion_st']) + ' st, mediana ' + str(t['mediana_hz']) + ' Hz') if t else 'no medible'}.")
    if "coincide_con_guion" in inf:
        tr = inf["transcripcion"]
        tr = tr if len(tr) <= 420 else f"{tr[:200]} … {tr[-200:]}"      # el final tambien: ahi suele estar el balbuceo
        sobra = inf.get("sobra_en_la_voz") or []
        n_sobra = len(sobra)
        lineas.append(f"- Se oye el {round(inf['coincide_con_guion'] * 100)}% de lo que dice el guion"
                      + (f"; ademas la voz dice {n_sobra} {'palabra' if n_sobra == 1 else 'palabras'} que no estan en el guion («{' '.join(sobra[:8])}»)" if sobra else "")
                      + f". Transcripcion: «{tr}»")
    lineas.append("- Escenas: " + "; ".join(f"{e['n']}) {e['tipo']}/{e['look']}{('/' + e['camara']) if e['camara'] else ''} {e.get('dur_s', '?')} s"
                                            + (f" — {', '.join(e['textos'])[:70]}" if e["textos"] else "") for e in inf["escenas"]))
    for g in inf.get("graves", []):
        lineas.append(f"- GRAVE: {g}")
    for av in inf.get("avisos", []):
        lineas.append(f"- Aviso: {av}")
    for av in inf.get("avisos_del_informe", []):
        lineas.append(f"- Ojo, el informe esta incompleto: {av}")
    if not inf.get("graves") and not inf.get("avisos") and not inf.get("avisos_del_informe"):
        lineas.append("- Sin alertas: las medidas estan dentro de lo comodo.")
    return "\n".join(lineas)[:3500]


def escribir(base: str, carpeta: Path = CARPETA) -> dict:
    inf = inspeccionar(base, carpeta)
    (carpeta / "borradores").mkdir(exist_ok=True)
    (carpeta / "borradores" / f"{base}.informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=2), encoding="utf-8")
    (carpeta / "borradores" / f"{base}.informe.md").write_text(inf["resumen"] + "\n", encoding="utf-8")
    return inf


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        raise SystemExit("Uso: python inspeccion.py <base>")
    print(escribir(sys.argv[1])["resumen"])
