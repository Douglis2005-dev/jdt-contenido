"""Voz en off LOCAL de respaldo para los Reels de JDT TECHNOLOGICS.

Sirve para que NINGUN video salga sin locucion: no usa creditos. Lee las frases "voz" del
guion y las dice con una voz en espanol. Motores, en orden:
  1. Chatterbox Multilingual (Resemble AI, MIT): voz natural. Si existe
     recursos/voz/referencia.wav, clona esa voz (la del dueño); si no, usa la del modelo.
     Usa la versión 3 del modelo (dice la frase y se calla; la 2 dejaba ruidos y palabras inventadas al final).
     Cada oración se dice varias veces, se limpia (voz_limpia.py) y se queda la toma que mejor suena.
     Necesita torch + chatterbox-tts instalados (los flujos de la oficina los instalan);
     el modelo (~3 GB) se baja de Hugging Face la primera vez y queda en caché.
  2. Piper (modelo en recursos/voz): respaldo liviano si Chatterbox no está o falla.
Deja el guion listo para render_video.py:
  - "audio": ruta del MP3 generado
  - "duracion" de cada escena = lo que dura su frase (sincronia exacta voz-imagen)
  - "sincronia": "exacta", "voz_motor": "local" y "voz_local_motor": "chatterbox" | "piper"

Uso:
    python3 voz_local.py videos/2026-11-16-0300-tema.json
    python3 voz_local.py videos/2026-11-16-0300-tema.json --velocidad 1.0   (por defecto 1.1; 1 = ritmo normal)
    python3 voz_local.py videos/2026-11-16-0300-tema.json --motor piper     (forzar un motor: chatterbox | piper)

La primera vez instala solo el paquete piper-tts (de PyPI). Si algo falla, el mensaje
dice que hacer; el script termina con codigo 1.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import wave
from array import array
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
MODELO = CARPETA / "recursos" / "voz" / "es_MX-claude-high.onnx"
# Voz a clonar con Chatterbox (10-20 s, limpia). Hoy NO se usa: el dueño prefirió la voz del modelo (2026-12-17).
# Su grabación queda guardada en recursos/voz/clon/; para activarla, moverla a recursos/voz/referencia.wav.
REFERENCIA = CARPETA / "recursos" / "voz" / "referencia.wav"
# Chatterbox: exaggeration sube la energía (0.5 = neutra); cfg_weight bajo da un ritmo más pausado y mejor acento.
# repetition_penalty 2.0 (el valor de fábrica del paquete) castiga al modelo por callarse: con la versión 3 lo hacía seguir
# hablando hasta 12 s en «Hablemos de tu proyecto». 1.2 es el valor de sus autores para la versión 3 (2026-12-23).
# temperature 0.6 (de fábrica 0.8): pronuncia mejor sin aplanar la melodía (medido en 15 frases por valor).
CHATTERBOX = {"exaggeration": 0.5, "cfg_weight": 0.3, "repetition_penalty": 1.2, "temperature": 0.6}
CHATTERBOX_V2 = {"exaggeration": 0.5, "cfg_weight": 0.5}      # solo si no se puede cargar la versión 3
# El locutor de fábrica se grabó en inglés: a veces arrancaba la frase con sílabas en inglés. Esta muestra de ÉL MISMO ya
# hablando en español (hecha con el modelo) le marca el idioma; el timbre sigue saliendo de la voz de fábrica.
GUIA_ES = CARPETA / "recursos" / "voz" / "guia_es.wav"
REPO_VOZ, REVISION_VOZ = "ResembleAI/chatterbox", "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18"
MODELO_V3 = "t3_mtl23ls_v3.safetensors"
# Tomas por oración: se generan TOMAS y se queda la mejor. Pasado PLAZO_TOMAS (segundos de toda la voz) basta con una buena.
TOMAS = 3
NITIDA, TOMA_EXCELENTE = -0.4, 0.6              # si ninguna toma llega a NITIDA se piden más; con EXCELENTE no hace falta otra
PLAZO_TOMAS = float(os.environ.get("VOZ_PLAZO", "420"))
RITMO_IDEAL, HZ_VOZ = 6.6, 138.0                # sílabas por segundo y altura habitual de este locutor
NIVEL = 0.09                                    # todas las oraciones quedan con el mismo volumen medio
ENTRE_ORACIONES = 0.26                          # aire entre dos oraciones de la misma escena
# Cada frase de Chatterbox se revisa antes de aceptarla: si dura demasiado para sus palabras o, con faster-whisper,
# si dice palabras que no están en el texto, se genera otra vez; tras INTENTOS_CHATTERBOX fallos, la voz sale con Piper.
INTENTOS_CHATTERBOX = 5
SEG_BASE, SEG_POR_PALABRA = 1.5, 0.55
PAUSA, ENTRADA, COLA = 0.28, 0.12, 0.60      # aire entre escenas: la voz ya viene cortada justo donde termina de hablar
PAUSA_EXTRA = {"?": 0.12, "!": 0.08, "…": 0.14}
# Acabado: quita retumbe, da cuerpo y claridad, suaviza las eses, compacta un poco y deja el volumen de siempre (-16 LUFS).
FILTROS_VOZ = ("highpass=f=75,"
               "equalizer=f=190:t=q:w=1:g=1.5,"
               "equalizer=f=420:t=q:w=1.2:g=-1.5,"
               "equalizer=f=3300:t=q:w=1.1:g=2,"
               "treble=g=1.5:f=8000,"
               "deesser=i=0.25,"
               "acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160:makeup=1.5,"
               "loudnorm=I=-16:TP=-1.5:LRA=11")
MIN_ESCENA, MIN_CIERRE = 2.4, 3.2           # una escena no dura menos que esto

# Como se LEE lo que en pantalla se escribe distinto (siglas, marca, anglicismos).
PRONUNCIA = [
    (r"\[[^\]]*\]", " "),                               # etiquetas de interpretacion de ElevenLabs
    (r"\*", ""),
    (r"@technologicsjdt", "arroba tecnolóyics jota de te"),
    (r"\bJDT\s+TECHNOLOGICS\b", "jota de te tecnolóyics"),
    (r"\bTECHNOLOGICS\b", "tecnolóyics"),
    (r"\bJDT\b", "jota de te"),
    (r"\bIA\b", "i a"),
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
    texto = re.sub(r"\bi a\b", "i a", texto, flags=re.IGNORECASE)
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
    ultimo = texto.strip()[-1:] if texto.strip() else ""
    if ultimo == ",":
        ultimo = ""
    return PAUSA + PAUSA_EXTRA.get(ultimo, 0.0)


def inferencia_modelo() -> dict:
    """Parámetros ajustados de síntesis para un balance óptimo de expresividad y claridad humana."""
    base = {"noise_scale": 0.65, "length_scale": 0.95, "noise_w": 0.80}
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
               "noise_scale": modelo["noise_scale"], "noise_w_scale": modelo["noise_w"], "speed": 0.95, "pitch": 1.0}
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
    """Devuelve (muestras de 16 bits, frecuencia) de una frase, sin silencios largos en las puntas, manejando reintentos o fallos."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voz.synthesize_wav(texto, w, syn_config=config)
    buf.seek(0)
    with wave.open(buf) as w:
        hz, canales = w.getframerate(), w.getnchannels()
        datos = array("h", w.readframes(w.getnframes()))
    if canales == 2:
        datos = array("h", datos[::2])
    return recortar(datos, hz), hz


def recortar(datos: array, hz: int) -> array:
    """Quita los silencios largos de las puntas y deja un margen corto."""
    umbral, n = 350, len(datos)
    ini = next((i for i in range(0, n, 32) if abs(datos[i]) > umbral), 0)
    fin = next((i for i in range(n - 1, 0, -32) if abs(datos[i]) > umbral), n - 1)
    margen = int(hz * 0.04)
    return datos[max(0, ini - margen): min(n, fin + margen)]


def oraciones(texto: str) -> list[str]:
    """El modelo se detiene en el primer punto: una escena con dos oraciones se dice en dos partes."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?…])\s+(?=[¿¡A-ZÁÉÍÓÚÑa-záéíóúñ])", texto) if p.strip()]
    sale: list[str] = []
    for p in partes:
        if sale and len(re.findall(r"\w+", sale[-1])) < 2:     # «Sí. Claro.»: una palabra suelta va con la que sigue
            sale[-1] = sale[-1].rstrip(".") + ", " + p
        else:
            sale.append(p)
    return sale or [texto]


class Chatterbox:
    """Chatterbox Multilingual en CPU. Se carga una vez y dice cada frase en español."""

    def __init__(self):
        import time
        import torch
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        try:
            self.modelo, self.ajustes, self.version = self.cargar_v3(), CHATTERBOX, 3
        except Exception as err:
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            print(f"AVISO: no cargó la versión 3 de la voz ({type(err).__name__}: {str(err)[:160]}); uso la 2.", file=sys.stderr)
            self.modelo, self.ajustes, self.version = ChatterboxMultilingualTTS.from_pretrained(device="cpu"), CHATTERBOX_V2, 2
        self.referencia = str(REFERENCIA) if REFERENCIA.exists() else None
        if self.referencia:
            self.modelo.prepare_conditionals(self.referencia, exaggeration=self.ajustes["exaggeration"])
        elif self.version == 3 and GUIA_ES.exists():
            timbre = self.modelo.conds.gen
            self.modelo.prepare_conditionals(str(GUIA_ES), exaggeration=self.ajustes["exaggeration"])
            self.modelo.conds.gen = timbre
        self.inicio, self.semilla = time.monotonic(), 0

    @staticmethod
    def cargar_v3():
        """Pide el código oficial (los flujos lo instalan de GitHub, fijado a una versión). El paquete de PyPI (0.1.7) no
        sirve para la 3: corta la voz apenas se repite un sonido, y deja un ruido corto en el último instante."""
        import inspect
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        from huggingface_hub import snapshot_download
        if "t3_model" not in inspect.signature(ChatterboxMultilingualTTS.from_local).parameters:
            raise RuntimeError("el paquete instalado no trae la versión 3")
        carpeta = snapshot_download(REPO_VOZ, revision=REVISION_VOZ, allow_patterns=[
            MODELO_V3, "ve.pt", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "Cangjie5_TC.json"])
        return ChatterboxMultilingualTTS.from_local(carpeta, "cpu", t3_model=MODELO_V3)

    def generar(self, texto: str) -> tuple[array, int]:
        import numpy as np
        import torch
        self.semilla = getattr(self, "semilla", 0) + 1
        torch.manual_seed(self.semilla)                    # el mismo guion da siempre la misma voz
        w = self.modelo.generate(texto, language_id="es", **self.ajustes).squeeze().cpu().numpy()
        return array("h", (np.clip(w, -1, 1) * 32767).astype(np.int16).tobytes()), self.modelo.sr

    def decir(self, texto: str, original: str = "") -> tuple[array, int]:
        """Una escena: cada oración por separado, todas al mismo volumen y con aire natural entre ellas."""
        trozos, hz = bytearray(), 24000
        # «jota de te» se le pegaba a la palabra siguiente («de te reemplaza» -> «de terreemplaza»). Con tilde y coma sale
        # nítido 5 de 6 veces (pegado «Jotadeté», 2 de 6). «JDT TECHNOLOGICS» va sin coma: es un solo nombre.
        texto = re.sub(r"\bjota de te\b(?=\s+(?!tecnol)\w)", "Jota de té,", texto, flags=re.IGNORECASE)
        texto = re.sub(r"\bjota de te\b", "Jota de té", texto, flags=re.IGNORECASE)
        partes = oraciones(texto[:1].upper() + texto[1:])
        for k, parte in enumerate(partes):
            muestras, hz = self.decir_oracion(parte, original if len(partes) == 1 else parte)
            if k:
                trozos.extend(bytes(2 * int(hz * ENTRE_ORACIONES)))
            trozos.extend(muestras.tobytes())
        return array("h", bytes(trozos)), hz

    def decir_oracion(self, texto: str, original: str = "") -> tuple[array, int]:
        """La mejor de varias tomas. Una toma no vale si sale larga de más o dice cosas que no están en el texto.
        Si ninguna vale, lanza RuntimeError y main() rehace toda la voz con Piper (no mezcla dos voces)."""
        import time
        motivo, buenas = "", []
        for intento in range(1, INTENTOS_CHATTERBOX + 1):
            cruda, hz = self.generar(texto)
            muestras, nota = preparar(texto, cruda, hz)
            ok, motivo = revisar_frase(original or texto, texto, muestras, hz)
            if ok:
                claro = REVISADA.get("nota", 0.0)          # lo que se le entendió, letra por letra
                buenas.append((nota + claro, muestras, hz, claro))
            else:
                print(f"AVISO: Chatterbox, toma {intento} de «{texto[:60]}»: {motivo}; la descarto.", file=sys.stderr)
            if not buenas:
                continue
            tarde = time.monotonic() - getattr(self, "inicio", time.monotonic()) > PLAZO_TOMAS
            mejor = max(buenas, key=lambda b: b[0])
            if tarde or mejor[0] >= TOMA_EXCELENTE or (intento >= TOMAS and mejor[3] >= NITIDA):
                break
        if not buenas:
            raise RuntimeError(f"no dijo bien «{texto[:60]}» en {INTENTOS_CHATTERBOX} intentos ({motivo})")
        return max(buenas, key=lambda b: b[0])[1:3]


def calificar(m: dict, texto: str) -> float:
    """Qué tan bien suena una toma (más es mejor): ritmo de locutor, melodía viva, el mismo tono de voz y un final que cierra."""
    from math import log2
    nota = -0.35 * max(0.0, abs(m["silabas_s"] - RITMO_IDEAL) - 0.4)
    nota += 0.10 * min(m["melodia"], 12.0) - 0.15 * max(0.0, m["melodia"] - 15.0)
    nota -= 0.18 * max(0.0, abs(12 * log2(max(m["hz"], 1.0) / HZ_VOZ)) - 1.0)
    if not texto.rstrip().endswith("?"):
        nota -= 0.12 * max(0.0, m["cierre"])               # una afirmación que termina hacia arriba queda en el aire
    return nota


def preparar(texto: str, cruda: array, hz: int) -> tuple[array, float]:
    """(toma limpia y con el volumen parejo, nota). Si la limpieza no puede con ella, la recorta como antes."""
    try:
        import numpy as np
        import voz_limpia
        y = np.frombuffer(cruda.tobytes(), dtype=np.int16).astype(np.float64) / 32768
        limpia, partes = voz_limpia.limpiar(texto, y, hz)
        if not partes:
            return recortar(cruda, hz), -9.0
        nota = calificar(voz_limpia.medir(texto, partes, voz_limpia._a16k(y, hz)), texto)
        fuerte = np.abs(limpia) > 0.06 * float(np.abs(limpia).max())     # solo cuenta donde hay habla
        rms = float(np.sqrt((limpia[fuerte] ** 2).mean())) if fuerte.any() else 0.0
        if rms > 0.005:
            limpia = limpia * min(NIVEL / rms, 0.97 / float(np.abs(limpia).max()))
        return array("h", (np.clip(limpia, -1, 1) * 32767).astype(np.int16).tobytes()), nota
    except Exception as err:                               # la limpieza nunca debe tumbar la voz
        print(f"AVISO: no pude limpiar la toma ({type(err).__name__}: {str(err)[:120]}).", file=sys.stderr)
        return recortar(cruda, hz), -9.0


def parecido_letras(escrito: str, oido: str) -> float:
    """De 0 a 1, cuánto se parece lo que se oyó a lo escrito, letra por letra («cada período» no es «cada pedido»).
    Los números se comparan en palabras y JDT igual, se escriba como se escriba."""
    import unicodedata
    from difflib import SequenceMatcher
    import voz_limpia

    def letras(t: str) -> str:
        t = re.sub(r"\bjota\W*de\W*t[eé]\b", "jdt", t, flags=re.IGNORECASE)
        t = re.sub(r"\bi a\b", "ia", t, flags=re.IGNORECASE)
        t = re.sub(r"\d+", lambda m: voz_limpia.numero(int(m[0])), re.sub(r"(?<=\d)[ .](?=\d{3}\b)", "", t))
        t = "".join(x for x in unicodedata.normalize("NFD", t.lower()) if x.isalnum())
        return t.replace("v", "b").replace("ll", "y").replace("h", "").replace("z", "s")      # se oyen igual
    return SequenceMatcher(None, letras(escrito), letras(oido), autojunk=False).ratio()


REVISADA: dict = {}                                        # qué tan claro se entendió la última frase revisada (0 = perfecta)


def revisar_frase(original: str, leida: str, muestras: array, hz: int) -> tuple[bool, str]:
    """(ok, motivo). `original` = el texto del guion; `leida` = como se le mandó al TTS (con «jota de te», etc.)."""
    REVISADA.clear()
    palabras = len(re.findall(r"\w+", leida))
    dur = len(muestras) / hz
    maximo = SEG_BASE + SEG_POR_PALABRA * palabras
    if dur > maximo:
        return False, f"dura {dur:.1f} s para {palabras} palabras (máximo {maximo:.1f} s): está diciendo de más"
    try:
        import numpy as np
        import inspeccion
        import faster_whisper  # noqa: F401
    except Exception:                       # sin faster-whisper solo queda el control de duración
        return True, ""
    try:
        y = np.frombuffer(muestras.tobytes(), dtype=np.int16).astype(np.float32) / 32768
        if hz != inspeccion.SR:            # Whisper espera 16 kHz
            n = int(len(y) * inspeccion.SR / hz)
            y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
        oido, motivo = inspeccion.transcribir(y)
        if oido is None:
            return True, ""
        c = inspeccion.comparar_palabras(original, oido, leida)
        p = parecido_letras(original, oido)
        REVISADA["nota"] = -12.0 * (1 - p) - (0.3 if p < 0.99 else 0.0)      # con una sola palabra cambiada ya no es nítida
        return inspeccion.voz_sana_desde(c)
    except Exception as err:               # el control nunca debe tumbar la voz
        print(f"AVISO: no pude revisar la frase con Whisper ({err}).", file=sys.stderr)
        return True, ""


def motor_chatterbox():
    """Chatterbox si está instalado y carga; None si no (entonces se usa Piper)."""
    try:
        return Chatterbox()
    except Exception as err:          # sin torch/chatterbox, sin red para bajar el modelo, poca memoria...
        print(f"AVISO: Chatterbox no disponible ({type(err).__name__}: {str(err)[:200]}); uso Piper.", file=sys.stderr)
        return None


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

    motor = sys.argv[sys.argv.index("--motor") + 1] if "--motor" in sys.argv else "auto"
    cb = motor_chatterbox() if motor in ("auto", "chatterbox") else None
    if motor == "chatterbox" and cb is None:
        raise SystemExit("Se pidió --motor chatterbox y no está disponible.")
    if cb is None:
        voz, Config = cargar_motor()
        config = configuracion(Config, velocidad)
    hz, pista, duraciones = 22050, array("h"), []
    for i, e in enumerate(escenas):
        frase = normalizar(str(e["voz"]))
        if cb is not None:
            try:
                muestras, hz = cb.decir(frase, str(e["voz"]))
            except Exception as err:   # una frase rota: se rehace todo con Piper para no mezclar dos voces
                print(f"AVISO: Chatterbox falló en la escena {i + 1} ({err}); rehago la voz con Piper.", file=sys.stderr)
                sys.argv = [a for a in sys.argv if a not in ("--motor", "chatterbox")] + ["--motor", "piper"]
                return main()
        else:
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
        r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(wav),
                            "-af", FILTROS_VOZ, "-ar", "44100", "-codec:a", "libmp3lame", "-b:a", "192k", str(salida)],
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
    guion["voz_local_motor"] = "chatterbox" if cb is not None else "piper"
    for e, dur in zip(escenas, duraciones):
        e["duracion"] = dur
    ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    nombre = ("Chatterbox, voz clonada" if cb.referencia else "Chatterbox") if cb is not None else "Piper es_MX"
    print(json.dumps({"audio": relativa, "voz": f"local ({nombre})", "duracion_s": round(sum(duraciones), 2),
                      "escenas_s": duraciones, "guion_actualizado": str(ruta)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
