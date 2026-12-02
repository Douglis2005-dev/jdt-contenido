"""Prueba de generación de audio con el pipeline de voz actualizado (24 kHz)."""
import json
import sys
from pathlib import Path
from array import array
import wave
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from voz_local import cargar_motor, decir, normalizar

def main() -> None:
    # Guion representativo de JDT con 4 escenas típicas
    guion_prueba = {
        "escenas": [
            {
                "tipo": "titular",
                "voz": "JDT TECHNOLOGICS: automatizamos tu caos en flujo."
            },
            {
                "tipo": "caos",
                "voz": "Antes: planillas rotas, WhatsApp a medianoche, clientes que se escapan."
            },
            {
                "tipo": "flujo",
                "voz": "Después: un solo tablero, alertas en Slack, facturación al día, equipo tranquilo."
            },
            {
                "tipo": "cierre",
                "voz": "Escríbenos a arroba tecnolóyics jota de te y probamos tu primer bot gratis."
            }
        ]
    }

    print("Cargando motor de voz local...")
    voz, Config = cargar_motor()
    config = Config(length_scale=1 / 1.1)  # velocidad por defecto 1.1

    hz = 22050
    pista = array("h")
    duraciones = []
    PAUSA, ENTRADA, COLA = 0.24, 0.30, 0.9
    MIN_ESCENA, MIN_CIERRE = 2.6, 3.4

    for i, escena in enumerate(guion_prueba["escenas"]):
        texto = normalizar(escena["voz"])
        print(f"  Escena {i+1} ({escena['tipo']}): {texto[:60]}...")
        muestras, hz = decir(voz, config, texto)
        ultima = i == len(guion_prueba["escenas"]) - 1
        antes = int(hz * ENTRADA) if i == 0 else 0
        despues = int(hz * (COLA if ultima else PAUSA))
        minimo = int(hz * (MIN_CIERRE if ultima else MIN_ESCENA))
        total = max(minimo, antes + len(muestras) + despues)
        pista.extend(array("h", bytes(2 * antes)))
        pista.extend(muestras)
        pista.extend(array("h", bytes(2 * (total - antes - len(muestras)))))
        duraciones.append(round(total / hz, 3))

    # Guardar WAV temporal
    wav_path = Path("/tmp/prueba_voz_nueva.voz.wav")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(pista.tobytes())

    # Convertir a MP3 con ffmpeg (48 kHz, 192k)
    mp3_path = Path("/tmp/prueba_voz_nueva.mp3")
    try:
        import imageio_ffmpeg
        r = subprocess.run([
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-i", str(wav_path),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", "48000", "-codec:a", "libmp3lame", "-b:a", "192k",
            str(mp3_path)
        ], capture_output=True, text=True, errors="replace")
        if r.returncode != 0 or not mp3_path.exists():
            raise RuntimeError(r.stderr[-400:])
        wav_path.unlink()
    except Exception as err:
        print(f"AVISO: no se pudo pasar a MP3 ({err}); queda en WAV.")
        mp3_path = wav_path.rename(Path("/tmp/prueba_voz_nueva.wav"))

    # Logs de la generación
    duracion_total = round(sum(duraciones), 2)
    tamaño_bytes = mp3_path.stat().st_size
    tamaño_kb = round(tamaño_bytes / 1024, 1)
    
    print("\n=== RESULTADO DE PRUEBA ===")
    print(f"Sample rate final: 48000 Hz (convertido desde {hz} Hz)")
    print(f"Duración total: {duracion_total} s")
    print(f"Tamaño archivo: {tamaño_kb} KB ({tamaño_bytes} bytes)")
    print(f"Ruta: {mp3_path}")
    print(f"Duraciones por escena: {duraciones}")

if __name__ == "__main__":
    main()
