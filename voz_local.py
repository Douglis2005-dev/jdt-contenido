"""Voz en off LOCAL de respaldo para los Reels de JDT TECHNOLOGICS.

Sirve para que NINGUN video salga sin locucion: no usa internet ni creditos. Lee las
frases "voz" del guion, las dice con una voz en espanol (motor Piper, modelo guardado
en recursos/voz) y deja el guion listo para render_video.py:
  - "audio": ruta del MP3 generado
  - "duracion" de cada escena = lo que dura su frase (sincronia exacta voz-imagen)
  - "sincronia": "exacta" y "voz_motor": "local"

Uso:
    python3 voz_local.py videos/2026-11-16-0300-tema.json
    python3 voz_local.py videos/2026-11-16-0300-tema.json --velocidad 1.0   (por defecto 1.1; 1 = ritmo normal)

La primera vez instala solo el paquete piper-tts (de PyPI). Si algo falla, el mensaje
dice que hacer; el script termina con codigo 1.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import wave
from array import array
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
MODELO = CARPETA / "recursos" / "voz" / "es_MX-claude-high.onnx"
PAUSA, ENTRADA, COLA = 0.18, 0.25, 0.7      # silencio optimizado entre escenas, inicio y final para mayor fluidez
# Una pregunta o una exclamación respiran un poco más que un punto: el ritmo parejo es lo que más suena a robot.
PAUSA_EXTRA = {"?": 0.14, "!": 0.10, "…": 0.16}
# Cadena de audio para quitar lo «seco» del TTS: corta graves sucios, baja lo opaco (≈250 Hz), da presencia
# a la voz (≈3.5 kHz), comprime suave y le pone una sala muy corta (sin eco audible) antes de normalizar.
FILTROS_VOZ = ("highpass=f=70,"
               "equalizer=f=250:t=q:w=1.1:g=-2.5,"
               "equalizer=f=3500:t=q:w=1.3:g=2.5,"
               "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=120:makeup=1.5,"
               "aecho=0.85:0.5:23|41:0.07|0.04,"
               "loudnorm=I=-16:TP=-1.5:LRA=9")
MIN_ESCENA, MIN_CIERRE = 2.6, 3.4           # una escena no dura menos que esto

# Como se LEE lo que en pantalla se escribe distinto (siglas, marca, anglicismos).
PRONUNCIA = [
    (r"\[[^\]]*\]", " "),                               # etiquetas de interpretacion de ElevenLabs
    (r"\*", ""),
    (r"@technologicsjdt", "arroba tecnolóyics jota de te"),
    (r"\bJDT\s+TECHNOLOGICS\b", "jota de te tecnolóyics"),
    (r"\bTECHNOLOGICS\b", "tecnolóyics"),
    (r"\bJDT\b", "jota de te"),
    (r"\bIA\b", "i a"),  # Sin acento: evita pronunciación "í a" que suena artificial (ref: test_voz_local.py)
    (r"\bTI\b", "te í"),
    (r"\bAPIs?\b", "A P I"),
    (r"\bCRM\b", "ce erre eme"),
    (r"\bERP\b", "e erre pe"),
    (r"\bSEO\b", "seo"),
    (r"\bMVP\b", "eme uve pe"),
    (r"\bWhatsApp\b", "guatsap"),
    (r"\bsoftware\b", "sóftuer"),
    (r"\bonline\b", "onláin"),
    (r"\be-?mails?\b", "correo"),
    (r"\bapps\b", "aps"),
    (r"\bapp\b", "ap"),
]


ACENTOS_SUELTOS = str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU")


def quitar_acento_suelto(texto: str) -> str:
    """Quita el acento solo a las vocales que quedan sueltas (las que arma la tabla PRONUNCIA):
    Piper las lee como letras sueltas y la voz suena mal. No toca palabras como "país" o "también".
    Nota: PRONUNCIA ya no genera "í a" para IA (ref: test_voz_local.py)."""
    return re.sub(r"(?<![\wáéíóúñüÁÉÍÓÚÑÜ])[áéíóúÁÉÍÓÚ](?![\wáéíóúñüÁÉÍÓÚÑÜ])",
                  lambda m: m.group().translate(ACENTOS_SUELTOS), texto)


def normalizar(texto: str) -> str:
    for patron, cambio in PRONUNCIA:
        texto = re.sub(patron, cambio, texto, flags=re.IGNORECASE)
    texto = quitar_acento_suelto(texto)
    texto = texto.replace('/', ' ')
    return puntuar(re.sub(r"\s+", " ", texto).strip())


def puntuar(texto: str) -> str:
    """Toda frase termina en signo: sin él, Piper la corta en seco y sin la caída de tono de un final."""
    if not texto:
        return texto
    if texto[-1] not in ".!?…":
        texto += "."
    if texto.endswith("?") and "¿" not in texto:
        texto = "¿" + texto
    if texto.endswith("!") and "¡" not in texto:
        texto = "¡" + texto
    return texto


def pausa_tras(texto: str) -> float:
    return PAUSA + PAUSA_EXTRA.get(texto.strip()[-1:] if texto.strip() else "", 0.0)


def inferencia_modelo() -> dict:
    """Los valores con que se entrenó la voz (en su .onnx.json): son los que menos suenan a robot."""
    base = {"noise_scale": 0.65, "length_scale": 1.1, "noise_w": 0.75}  # Ajuste fino: noise_scale menor reduce variabilidad, length_scale >1 alarga y suaviza, noise_w menor da más naturalidad (ref: test_voz_local.py)
    try:
        datos = json.loads(MODELO.with_suffix(".onnx.json").read_text(encoding="utf-8")).get("inference") or {}
        base.update({k: float(v) for k, v in datos.items() if k in base})
    except (OSError, ValueError):
        pass
    return base


def cargar_motor():
    try:
        from piper import PiperVoice, SynthesisConfig
    except ImportError:
        for extra in ([], ["--break-system-packages"]):
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *extra, "piper-tts"], capture_output=True, text=True)
            if r.returncode == 0:
                break
        try:
            from piper import PiperVoice, SynthesisConfig
        except ImportError:
            raise SystemExit("No pude instalar piper-tts (pip install piper-tts). Detalle:\n" + r.stderr[-600:])
    if not MODELO.exists() or not MODELO.with_suffix(".onnx.json").exists():
        raise SystemExit(f"Falta el modelo de voz local: {MODELO} (y su .onnx.json). Debe venir en el repositorio.")
    return PiperVoice.load(str(MODELO)), SynthesisConfig


# Nombres que ha usado Piper para el mismo ajuste según la versión (1.2 usaba noise_w; 1.3+ usa noise_w_scale).
ALIAS_CONFIG = {"noise_w_scale": ("noise_w_scale", "noise_w", "noise_scale_w")}


def configuracion(Config, velocidad: float):
    """SynthesisConfig con solo los parámetros que acepta la versión instalada de Piper.

    Antes se pasaban nombres que la versión nueva ya no acepta (noise_w, noise_scale_w,
    sentence_silence) y la voz local se caía con TypeError: así fallaron las vistas
    previas del 2 de diciembre. Lo que la versión no conoce se omite en vez de romper.
    """
    import inspect
    modelo = inferencia_modelo()
    # noise_scale y noise_w del modelo (antes 0.7 / 0.7: noise_w bajo aplana la duración de las sílabas y la
    # voz queda «de robot»); la velocidad se aplica sobre el length_scale del modelo.
    deseado = {"length_scale": modelo["length_scale"] * 1.1 / max(0.8, min(1.3, velocidad)),
               "noise_scale": modelo["noise_scale"], "noise_w_scale": modelo["noise_w"]}
    try:
        acepta = set(inspect.signature(Config).parameters)
    except (TypeError, ValueError):
        acepta = set(deseado)
    kwargs = {}
    for clave, valor in deseado.items():
        nombre = next((n for n in ALIAS_CONFIG.get(clave, (clave,)) if n in acepta), None)
        if nombre:
            kwargs[nombre] = valor
    return Config(**kwargs)


def decir(voz, config, texto: str) -> tuple[array, int]:
    """Devuelve (muestras de 16 bits, frecuencia) de una frase, sin silencios largos en las puntas."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voz.synthesize_wav(texto, w, syn_config=config)
    buf.seek(0)
    with wave.open(buf) as w:
        hz, canales = w.getframerate(), w.getnchannels()
        datos = array("h", w.readframes(w.getnframes()))
    if canales == 2:
        datos = array("h", datos[::2])
    umbral, n = 350, len(datos)
    ini = next((i for i in range(0, n, 32) if abs(datos[i]) > umbral), 0)
    fin = next((i for i in range(n - 1, 0, -32) if abs(datos[i]) > umbral), n - 1)
    margen = int(hz * 0.04)
    return datos[max(0, ini - margen): min(n, fin + margen)], hz


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    velocidad = float(sys.argv[sys.argv.index("--velocidad") + 1]) if "--velocidad" in sys.argv else 1.08
    salida_arg = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else None
    args = [a for a in args if not re.fullmatch(r"[\d.]+", a)]
    ruta = Path(args[0]).resolve()
    salida_path = Path(salida_arg).resolve() if salida_arg else None
    guion = json.loads(ruta.read_text(encoding="utf-8"))
    # Permitir override de velocidad desde el JSON del guion
    velocidad = guion.get("velocidad", velocidad)
    escenas = guion.get("escenas") or []
    faltan = [i for i, e in enumerate(escenas, 1) if not str(e.get("voz", "")).strip()]
    if faltan:
        raise SystemExit(f"Las escenas {faltan} no tienen \"voz\". Cada escena debe traer la frase que dice la locucion.")

    voz, Config = cargar_motor()
    # Ajuste de longitud y modulación para suavizar el ritmo del motor Piper
    config = configuracion(Config, velocidad)
    hz, pista, duraciones = 22050, array("h"), []
    for i, e in enumerate(escenas):
        frase = normalizar(str(e["voz"]))
        muestras, hz = decir(voz, config, frase)
        ultima = i == len(escenas) - 1
        antes = int(hz * ENTRADA) if i == 0 else 0
        despues = int(hz * (COLA if ultima else pausa_tras(frase)))
        minimo = int(hz * (MIN_CIERRE if ultima else MIN_ESCENA))
        total = max(minimo, antes + len(muestras) + despues)
        pista.extend(array("h", bytes(2 * antes)))
        pista.extend(muestras)
        pista.extend(array("h", bytes(2 * (total - antes - len(muestras)))))
        duraciones.append(round(total / hz, 3))

    pico = max((abs(x) for x in pista[::16]), default=0)
    if pico < 800:
        raise SystemExit("La voz local salio en silencio; revisa el modelo de recursos/voz.")

    salida = salida_path if salida_path else ruta.with_suffix(".mp3")
    wav = salida.with_suffix(".voz.wav")
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(pista.tobytes())
    try:
        import imageio_ffmpeg
        # Ajustado a 48 kHz y bitrate optimizado para mitigar artefactos robóticos de TTS
        r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(wav),
                            "-af", FILTROS_VOZ, "-ar", "48000", "-codec:a", "libmp3lame", "-b:a", "192k", str(salida)],
                           capture_output=True, text=True, errors="replace")
        if r.returncode != 0 or not salida.exists():
            raise RuntimeError(r.stderr[-400:])
        wav.unlink()
    except Exception as err:            # sin ffmpeg el WAV tambien sirve para render_video.py
        salida = wav.rename(ruta.with_suffix(".wav"))
        print(f"AVISO: no se pudo pasar a MP3 ({err}); queda en WAV.")

    try:
        relativa = salida.relative_to(CARPETA).as_posix()
    except ValueError:
        relativa = str(salida)
    guion["audio"] = relativa
    guion["sincronia"] = "exacta"
    guion["voz_motor"] = "local"
    for e, dur in zip(escenas, duraciones):
        e["duracion"] = dur
    ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"audio": relativa, "voz": "local (Piper es_MX)", "duracion_s": round(sum(duraciones), 2),
                      "escenas_s": duraciones, "guion_actualizado": str(ruta)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
