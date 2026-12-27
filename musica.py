"""Musica y efectos de sonido generados por codigo (numpy/scipy), mezclados con la voz en off. Sin musica de terceros.

Uso:
    python3 musica.py --voz videos/X.mp3 --salida videos/X-mezcla.mp3 --cortes 4.2,8.2,12.2,16.2 --logo 16.2 [--duracion 26] [--retardo 0.3]
  --estilo   uno de ESTILOS (opcional). Sin él se elige según el nombre de la voz; la oficina evita los últimos usados
  --semilla  numero (opcional): cambia tono, acordes y melodia dentro del estilo
  --cortes   segundos donde hay transicion: lleva un "whoosh" en cada uno
  --logo     segundo en que aparece el logo: riser antes e impacto grave al llegar (opcional)
  --sin-efectos  solo la musica (al mismo volumen que con efectos): los cortes y el logo los pone sonidos_reales.py
  --ritmo    t_ini,t_fin  (opcional) bombo y hi-hat en ese tramo (por ejemplo la parte de servicios)
La musica baja sola cuando habla la voz (sidechain) y hay un limitador al final. Luego se usa la mezcla como --audio
en render_html.py (con --retardo 0, porque la mezcla ya incluye el retardo de la voz).
"""
import functools
import os
import subprocess
import sys
import zlib
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def env(n, a=.01, r=.3):
    e = np.ones(n)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    e[:na] = np.linspace(0, 1, na)
    if nr > 0:
        e[-nr:] = np.minimum(e[-nr:], np.linspace(1, 0, nr))
    return e


def ruido_filtrado(n, f0, f1, q=3):
    x = np.random.default_rng(7).normal(0, 1, n)
    y = np.zeros(n)
    bloques = 40
    for i in range(bloques):
        a, b = i * n // bloques, (i + 1) * n // bloques
        f = f0 * (f1 / f0) ** (i / bloques)
        bb, aa = butter(2, [max(30, f * .7) / (SR / 2), min(.99, f * 1.3 / (SR / 2))], btype="band")
        y[a:b] = lfilter(bb, aa, x[a:b])
    return y / (np.abs(y).max() + 1e-9)


# ---------- La música ----------
# Cada estilo: tempo, acordes posibles (grados en semitonos desde la tónica + tipo), quién toca y qué percusión lleva.
# Percusión por compás en 16 pasos: x fuerte, o suave, . silencio. Los instrumentos son notas grabadas de earshot
# (~/.sonidos/notas); si no están instaladas, _sintetica() hace una parecida y el Reel sale igual con música distinta.
ESTILOS = {
    "marimba-optimista": dict(bpm=112, modo="mayor", acordes=[[0, 7, 9, 5], [0, 5, 9, 7], [5, 7, 0, 9]], melodia="note/marimba", colchon="note/felt_piano", bajo="note/upright_bass",
                              dibujos=["x.x.x..xx.x.x...", "x..x..x.x..x..x."], bateria={"kick/soft": "x.......x.......", "clap/hands": "....x.......x...", "shaker/tick": "o.o.o.o.o.o.o.o."}),
    "lofi-calmado": dict(bpm=82, modo="menor", acordes=[[0, 8, 3, 10], [0, 5, 10, 3], [8, 10, 0, 0]], melodia="note/electric_piano", colchon="note/electric_piano", bajo="note/round_bass", septimas=True,
                         dibujos=["x.....x...x.....", "..x...x.....x..."], bateria={"kick/deep": "x......x..x.....", "snare/brush": "....x.......x...", "hat/closed": "o.o.o.oo.o.o.o.o"}),
    "piano-inspirador": dict(bpm=96, modo="mayor", acordes=[[9, 5, 0, 7], [0, 7, 9, 5], [0, 4, 5, 7]], melodia="note/grand_piano", colchon="note/felt_piano", bajo="note/upright_bass",
                             dibujos=["x.x.x.x.x.x.x.x.", "x.xx..x.x.xx..x."], bateria={"kick/deep": "x.......x.......", "rim/click": "....o.......o..."}),
    "guitarra-cercana": dict(bpm=104, modo="mayor", acordes=[[0, 5, 0, 7], [0, 9, 5, 7], [5, 0, 7, 9]], melodia="note/nylon_guitar", colchon="note/steel_guitar", bajo="note/upright_bass",
                             dibujos=["x..xx.x.x..xx.x.", "x.x.xx.xx.x.xx.x"], bateria={"kick/soft": "x.....x.x.......", "clap/group": "....x.......x...", "tambourine/shake": "..o...o...o...o."}),
    "tecno-limpio": dict(bpm=122, modo="menor", acordes=[[0, 0, 8, 10], [0, 3, 10, 5], [0, 8, 3, 10]], melodia="note/soft_pluck", colchon="note/warm_keys", bajo="note/pluck_bass",
                         dibujos=["x..x..x.x..x..x.", "xx.xx.x.xx.xx.x."], bateria={"kick/electro": "x...x...x...x...", "clap/electro": "....o.......o...", "hat/electro": "..x...x...x...x."}),
    "latino-suave": dict(bpm=100, modo="menor", acordes=[[0, 5, 7, 0], [0, 10, 8, 7], [0, 3, 10, 7]], melodia="note/nylon_guitar", colchon="note/electric_piano", bajo="note/upright_bass",
                         dibujos=["x..x..x...x.x...", "..x.x..x..x.x..x"], bateria={"conga/open": "......x.......xx", "conga/muted": "x..o..o.x..o....", "rim/click": "x..x..x...x.x...", "shaker/tick": "oooooooooooooooo"}),
    "kalimba-curiosa": dict(bpm=108, modo="mayor", acordes=[[0, 9, 2, 7], [0, 2, 5, 0], [9, 7, 5, 7]], melodia="note/kalimba", colchon="note/harp", bajo="note/round_bass",
                            dibujos=["x.xx.x.xx.xx.x..", "x..x.x..x..x.xx."], bateria={"bongo/low": "x.....x.x.......", "bongo/high": "...x......x.x...", "shaker/tick": "..o...o...o...o."}),
    "cuerdas-con-pulso": dict(bpm=116, modo="menor", acordes=[[0, 8, 10, 0], [0, 10, 3, 8], [8, 3, 10, 0]], melodia="note/pizzicato", colchon="note/harp", bajo="note/upright_bass",
                              dibujos=["x.x.x.x.x.x.x.x.", "x..x..x.x.x.x.x."], bateria={"kick/deep": "x.......x..x....", "snare/tight": "....o.......o...", "hat/closed": "..o...o...o...o."}),
}
ESCALAS = {"mayor": (0, 2, 4, 5, 7, 9, 11), "menor": (0, 2, 3, 5, 7, 8, 10)}
NOTAS_GRABADAS = range(36, 92, 5)                          # una cada 5 semitonos; las del medio se afinan desde la más cercana
NOTAS = Path(os.environ.get("SONIDOS_DIR") or Path.home() / ".sonidos") / "notas"


def elegir(semilla: int, usados=()) -> str:
    """Un estilo que no haya sonado en los últimos Reels (usados: del más viejo al más nuevo)."""
    recientes = [u for u in usados if u in ESTILOS][-(len(ESTILOS) - 2):]
    libres = [e for e in ESTILOS if e not in recientes]
    return libres[semilla % len(libres)]


def instrumentos() -> list[str]:
    """Todo lo que instalar_sonidos.sh debe grabar: notas de cada instrumento y golpes de percusión."""
    tonos = {"melodia": range(56, 92), "colchon": range(46, 80), "bajo": range(30, 60)}
    fuera = {f"{e[papel]}:{m}" for e in ESTILOS.values() for papel, r in tonos.items() for m in NOTAS_GRABADAS if m in r}
    return sorted(fuera | {g for e in ESTILOS.values() for g in e["bateria"]})


def _sintetica(que: str, midi: int | None) -> np.ndarray:
    k = np.arange(int(1.6 * SR)) / SR
    if midi is None:
        azar = np.random.default_rng(zlib.crc32(que.encode())).normal(0, 1, len(k))
        if "kick" in que or "low" in que or "conga" in que:
            return np.sin(2 * np.pi * (52 * k + 5 * (1 - np.exp(-k * 28)))) * np.exp(-k * 10)
        return np.diff(azar, prepend=0) * np.exp(-k * (22 if "clap" in que or "snare" in que else 60)) * .4
    f = 440 * 2 ** ((midi - 69) / 12)
    brillo, cae = {"kalimba": (.2, 5), "marimba": (.3, 6), "pizzicato": (.5, 9), "soft_pluck": (.4, 7)}.get(que.split("/")[1], (.4, 2.5))
    return sum(np.sin(2 * np.pi * f * h * k) * brillo ** (h - 1) * np.exp(-k * cae * h ** .7) for h in (1, 2, 3, 4)) * np.minimum(1, k / .004)


@functools.lru_cache(maxsize=None)
def _muestra(que: str, midi: int | None = None) -> np.ndarray:
    """La nota (o el golpe) a volumen parejo, empezando justo en su ataque."""
    base = min((m for m in NOTAS_GRABADAS), key=lambda m: (not _archivo(que, m).exists(), abs(m - midi))) if midi is not None else None
    ruta = _archivo(que, base)
    if ruta.exists():
        sr, x = wavfile.read(ruta)
        x = x.astype(np.float64)
        x = x.mean(axis=1) if x.ndim > 1 else x
        paso = sr / SR * (2 ** ((midi - base) / 12) if midi is not None else 1)
        x = np.interp(np.arange(0, len(x) - 1, paso), np.arange(len(x)), x)
    else:
        x = _sintetica(que, midi)
    fuerte = np.flatnonzero(np.abs(x) > .12 * np.abs(x).max())
    x = x[max(0, int(fuerte[0]) - int(.003 * SR)):] if len(fuerte) else x
    n = int(.35 * SR)
    return x / (np.sqrt(np.mean(x[:n] ** 2)) + 1e-9)


def _archivo(que: str, midi: int | None) -> Path:
    return NOTAS / f"{que.replace('/', '_')}{'' if midi is None else f'_{midi}'}.wav"


def componer(estilo: str, semilla: int, dur: float, ritmo=None, logo=None) -> np.ndarray:
    """La música completa del Reel: arranca con pocos elementos, crece en el tramo de ritmo y descansa cuando llega el logo."""
    e, azar = ESTILOS[estilo], np.random.default_rng(semilla)
    n = int(dur * SR)
    out = np.zeros(n)
    tonica = 57 + int(azar.integers(-4, 5))
    grados = e["acordes"][int(azar.integers(len(e["acordes"])))]
    dibujo = e["dibujos"][int(azar.integers(len(e["dibujos"])))]
    orden = azar.permutation(8)                            # el recorrido de la melodía por las notas del acorde
    fin = logo if logo and 4 < logo < dur else dur - 2
    negra = 60 / e["bpm"]
    negra = fin / max(4, round(fin / negra))               # se ajusta un poco el tempo para que el logo caiga en un tiempo
    r0, r1 = ritmo or (fin * .2, fin)

    def pon(t, que, midi, vol, largo):
        a = int(t * SR)
        if not 0 <= a < n:
            return
        x = _muestra(que, midi)[:min(n - a, int(largo * SR))].copy()
        cola = min(len(x), int(.12 * SR))
        x[len(x) - cola:] *= np.linspace(1, 0, cola)
        out[a:a + len(x)] += vol * x

    def acorde(g):
        escala = [s + 12 * o for o in range(3) for s in ESCALAS[e["modo"]]]
        i = min(range(7), key=lambda j: abs(escala[j] - g))
        return [tonica + escala[i + p] for p in ((0, 2, 4, 6) if e.get("septimas") else (0, 2, 4))]

    compas = 4 * negra
    for c in range(int(np.ceil(fin / compas - 1e-6))):
        t0 = c * compas
        notas = acorde(grados[c % 4])
        lleno = t0 + compas / 2 >= r0
        for q, m in enumerate(notas):
            pon(t0 + q * .012, e["colchon"], m - 12 if m > 67 else m, .030, min(compas * 1.05, fin - t0 + .1))
        bajo = notas[0] - 12 if notas[0] - 12 <= 52 else notas[0] - 24
        for paso in ((0, 6, 8, 14) if lleno else (0,)):
            if t0 + paso * negra / 4 < fin - .05:
                pon(t0 + paso * negra / 4, e["bajo"], bajo, .055 if paso in (0, 8) else .035, negra * 1.4)
        voces = sorted({m + 12 * o for m in notas for o in (1, 2) if m + 12 * o <= 88})
        for paso, golpe in enumerate(dibujo):
            t = t0 + paso * negra / 4
            if golpe == "." or t >= fin - .05 or (not lleno and paso % 4):
                continue
            pon(t, e["melodia"], voces[int(orden[(paso + 3 * (c % 2)) % 8]) % len(voces)], .042 if paso % 8 else .055, negra * 1.8)
        for que, patron in e["bateria"].items():
            for paso, golpe in enumerate(patron):
                t = t0 + paso * negra / 4
                if golpe != "." and r0 - .05 <= t < min(r1, fin) - .02:
                    grave = "kick" in que
                    pon(t, que, None, (.075 if grave else .030) * (1 if golpe == "x" else .55), .6)
    for q, m in enumerate(acorde(grados[0] if e["modo"] == "menor" else 0) + [tonica + 12, tonica + 24]):      # acorde final con el logo
        pon(fin + q * .05, e["melodia"] if q > 2 else e["colchon"], m, .045, 4)
    # Mismo volumen siempre, para que cambiar de estilo no tape ni pierda la voz
    hasta = max(1, int(fin * SR))
    return np.tanh(out / (np.sqrt(np.mean(out[:hasta] ** 2)) + 1e-9) * VOLUMEN * .9) / .9


VOLUMEN = .125                                             # RMS de la música antes de la mezcla (el que tenía la anterior)


def main():
    if "--instrumentos" in sys.argv:
        print(" ".join(instrumentos()))
        return
    voz = arg("--voz")
    if not voz:
        raise SystemExit(__doc__)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([ff, "-i", voz], capture_output=True, text=True, errors="replace")
    import re
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    retardo = float(arg("--retardo", .3))
    dur = float(arg("--duracion", 0)) or (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) + retardo + 1.2)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    # La música: estilo, tono, acordes y dibujo cambian con la semilla (antes todos los Reels llevaban los mismos 4 acordes)
    semilla = zlib.crc32(Path(voz).stem.encode()) if arg("--semilla") is None else int(arg("--semilla"))
    estilo = arg("--estilo") or elegir(semilla)
    ritmo = [float(x) for x in arg("--ritmo").split(",")] if arg("--ritmo") else None
    out += componer(estilo, semilla, dur, ritmo, float(arg("--logo")) if arg("--logo") else None)
    solo_musica = out.copy()                             # out sigue sumando los efectos: con ellos se fija el volumen
    # whooshes en cada corte
    for c in [float(x) for x in (arg("--cortes") or "").split(",") if x]:
        L = int(.7 * SR)
        a = int((c - .35) * SR)
        if 0 <= a and a + L < n:
            out[a:a + L] += .22 * ruido_filtrado(L, 400, 5000) * np.sin(np.linspace(0, np.pi, L)) ** 2
    # riser + impacto del logo
    if arg("--logo"):
        lg = float(arg("--logo"))
        L = int(1.6 * SR)
        a = int((lg - 1.6) * SR)
        if a >= 0:
            out[a:a + L] += .18 * ruido_filtrado(L, 300, 6000) * np.linspace(0, 1, L) ** 2
        b = int(lg * SR)
        L = int(1.4 * SR)
        if b + L < n:
            tt = np.arange(L) / SR
            out[b:b + L] += .8 * np.sin(2 * np.pi * (38 + 60 * np.exp(-tt * 14)) * tt) * np.exp(-tt * 3.2)
            out[b:b + L] += .06 * ruido_filtrado(L, 2000, 9000) * np.exp(-tt * 3)
    out = np.tanh(out * 1.2)
    tope = np.abs(out).max() + 1e-9
    if "--sin-efectos" in sys.argv:
        out = np.tanh(solo_musica * 1.2)
    base = Path(arg("--salida", "mezcla.mp3")).resolve()
    wav = base.with_suffix(".musica.wav")
    wavfile.write(wav, SR, (out / tope * .9 * 32767).astype(np.int16))
    ms = int(retardo * 1000)
    filtro = (f"[0:a]adelay={ms}|{ms},apad,asplit=2[v1][v2];[1:a]volume=0.9[m];[m][v2]sidechaincompress=threshold=0.03:ratio=10:attack=20:release=400[md];"
              f"[v1][md]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[o]")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", voz, "-i", str(wav), "-filter_complex", filtro, "-map", "[o]", "-t", f"{dur:.2f}",
                    "-c:a", "libmp3lame", "-b:a", "192k", str(base)], check=True)
    wav.unlink(missing_ok=True)
    print(f"Mezcla lista: {base} ({dur:.1f} s, música {estilo}). Usala como --audio con --retardo 0 en render_html.py")


if __name__ == "__main__":
    main()
