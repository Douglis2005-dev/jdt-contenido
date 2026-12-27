"""Limpieza y medida de la voz en off local (la usa voz_local.py).

El modelo de voz deja a veces respiraciones y ruidos después de la última palabra. Aquí se busca en el audio cuándo suena
cada sonido del texto (reglas fijas del español y varias pasadas sobre el propio audio; sin internet ni modelos), y con eso:
  - limpiar(): corta justo donde empieza y termina el habla, acorta las pausas internas largas y deja un cierre suave.
  - medir(): ritmo (sílabas por segundo) y melodía de la frase, para escoger la mejor de varias tomas.
Si algo no cuadra devuelve el audio sin tocar: nunca debe tumbar la voz.
"""
from __future__ import annotations

import re

PASO = 0.01          # segundos por ventana de análisis

UNI = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve".split()
DEC = "x x x treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
CEN = "x ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split()
LETRA = dict(zip("abcdefghijklmnñopqrstuvwxyz", "a be ce de e efe ge ache i jota ka ele eme ene eñe o pe cu erre ese te u uve dobleuve equis ye zeta".split()))


def numero(n: int) -> str:
    if n < 30:
        return UNI[n]
    if n < 100:
        return DEC[n // 10] + (f" y {UNI[n % 10]}" if n % 10 else "")
    if n < 1000:
        return "cien" if n == 100 else CEN[n // 100] + (f" {numero(n % 100)}" if n % 100 else "")
    if n < 1_000_000:
        return ("mil" if n < 2000 else numero(n // 1000) + " mil") + (f" {numero(n % 1000)}" if n % 1000 else "")
    return " ".join(UNI[int(c)] for c in str(n))


def palabras(texto: str) -> list[str]:
    t = re.sub(r"\[[^\]]*\]|\*", " ", texto)
    t = re.sub(r"(?<=\d)[.](?=\d{3}\b)", "", t)
    t = re.sub(r"\d+", lambda m: f" {numero(int(m[0]))} ", t).replace("%", " por ciento ").replace("$", " ").replace("@", " arroba ").replace("&", " y ")
    out = []
    for w in re.findall(r"[^\W\d_]+", t):
        if len(w) > 1 and w.isupper() and (len(w) <= 3 or not re.search("[AEIOUÁÉÍÓÚ]", w)):   # sigla: se deletrea
            out += [LETRA.get(c, c) for c in w.lower()]
        else:
            out.append(w.lower())
    return out


def sonidos(palabra: str) -> list[str]:
    """Sonidos de una palabra: a e i o u · j (i breve) w (u breve) · P (p b v m) F S T (t d) N L R K (k g j) C (ch y ll ñ)."""
    w = palabra.lower().replace("ph", "f").replace("sh", "ch").replace("ü", "W").replace("à", "a").replace("ç", "s")
    v, ac, out, i = "aeiouáéíóúW", dict(zip("áéíóú", "aeiou")), [], 0
    while i < len(w):
        c, s, s2 = w[i], w[i + 1:i + 2], w[i + 2:i + 3]
        if c == "h":
            pass
        elif c == "c" and s == "h" or c == "l" and s == "l" or c == "r" and s == "r":
            out.append({"c": "C", "l": "C", "r": "R"}[c]); i += 1
        elif c == "q":
            out.append("K"); i += 1 if s == "u" else 0
        elif c == "g" and s == "u" and s2 and s2 in "eiéí":
            out.append("K"); i += 1
        elif c == "c":
            out.append("S" if s and s in "eiéí" else "K")
        elif c == "x":
            out += ["K", "S"]
        elif c in "szSZ":
            out.append("S")
        elif c in "pbvm":
            out.append("P")
        elif c == "f":
            out.append("F")
        elif c in "td":
            out.append("T")
        elif c == "n":
            out.append("P" if s and s in "pbvm" else "N")
        elif c == "l":
            out.append("L")
        elif c == "r":
            out.append("R")
        elif c in "kgj":
            out.append("K")
        elif c == "ñ":
            out.append("C")
        elif c == "y":
            out.append("C" if s and s in v else "i")
        elif c == "w":
            out.append("w")
        elif c in v:
            b, sig, ant = ac.get(c, c), s in v if s else False, bool(out) and out[-1] in "aeiou"
            if c in "iuW" and (sig or ant):
                b = "j" if c == "i" else "w"
            out.append(b)
        i += 1
    return [a for k, a in enumerate(out) if not (k and a == out[k - 1] and a not in "aeiou")]


# ------------------------------------------------------------------ audio
def rasgos(x, hz: int = 16000):
    """Huella del sonido cada 10 ms: energía, 12 cepstrales y sus cambios. También devuelve energía y bandas para arrancar."""
    import numpy as np
    n, h = int(.025 * hz), int(PASO * hz)
    x = np.append(x[0], x[1:] - .95 * x[:-1]) if len(x) else x
    x = np.pad(x, (n // 2, n))
    T = max(1, (len(x) - n) // h)
    m = np.stack([x[i * h:i * h + n] for i in range(T)]) * np.hamming(n)
    e = np.abs(np.fft.rfft(m, 512)) ** 2 + 1e-10
    f = np.fft.rfftfreq(512, 1 / hz)
    mel, inv = (lambda v: 2595 * np.log10(1 + v / 700)), (lambda v: 700 * (10 ** (v / 2595) - 1))
    p = inv(np.linspace(mel(90), mel(7600), 28))
    banco = np.stack([np.clip(np.minimum((f - p[i]) / (p[i + 1] - p[i]), (p[i + 2] - f) / (p[i + 2] - p[i + 1])), 0, None) for i in range(26)])
    L = np.log(e @ banco.T + 1e-9)
    C = L @ np.cos(np.pi / 26 * np.outer(np.arange(26) + .5, np.arange(1, 13)))
    E = 10 * np.log10(e.sum(1))
    E = np.maximum(E - np.percentile(E, 95), -50)
    d = lambda a: np.pad(a, [(2, 2)] + [(0, 0)] * (a.ndim - 1), "edge")[4:] - np.pad(a, [(2, 2)] + [(0, 0)] * (a.ndim - 1), "edge")[:-4]
    B = lambda a, b: 10 * np.log10(e[:, (f >= a) & (f < b)].sum(1)) - 10 * np.log10(e.sum(1))
    X = np.column_stack([E / 6, C / (C.std(0) + 1e-6), d(E) / 6, d(C) / (d(C).std(0) + 1e-6) * .6])
    return X, E, np.column_stack([B(80, 450), B(450, 1000), B(1000, 1900), B(1900, 3400), B(3400, 7800)])


# Cómo suena cada grupo a grandes rasgos: energía (dB bajo el máximo) y peso de cada banda. Solo sirve para el primer reparto.
ARRANQUE = {"a": (-5, -9, -3, -6, -14, -20), "e": (-6, -5, -6, -8, -10, -17), "i": (-9, -2, -13, -15, -9, -14), "o": (-6, -5, -3, -11, -20, -24), "u": (-9, -2, -6, -16, -22, -26),
            "P": (-19, -2, -8, -14, -18, -20), "F": (-25, -8, -9, -9, -8, -5), "S": (-20, -14, -14, -12, -7, -2), "T": (-19, -4, -8, -11, -12, -11), "N": (-13, -1.5, -10, -14, -16, -21),
            "L": (-10, -3, -7, -11, -13, -18), "R": (-13, -5, -6, -8, -11, -15), "K": (-20, -5, -7, -8, -10, -12), "C": (-15, -4, -12, -13, -8, -6), "_": (-44, -7, -8, -8, -9, -8), "=": (-27, -13, -10, -7, -6, -6)}   # _ silencio · = aire o respiración
DURA = {**dict.fromkeys("aeo", .085), **dict.fromkeys("iu", .07), **dict.fromkeys("jw", .045), "S": .09, "F": .08, "C": .08, "P": .065, "T": .055, "K": .065, "N": .06, "L": .055, "R": .04}
GRUPO = {"j": "i", "w": "u"}


TOPE = {**dict.fromkeys("aeiou", 34), **dict.fromkeys("SCF", 24), **dict.fromkeys("jwR", 12)}      # cuadros de 10 ms que puede durar un sonido


def _viterbi(costo, seq, T):
    """Reparte los T cuadros entre los sonidos de seq, en orden. Las pausas ('_' y ',') pueden durar cero. Devuelve [(ini, fin)] por sonido.
    ',' es una pausa donde el texto trae puntuación: ahí callar es normal; entre dos palabras seguidas cuesta, y más si es larga."""
    import numpy as np
    INF = 1e12
    mejor, atras = np.full(T + 1, INF), []
    mejor[0] = 0
    for k, s in enumerate(seq):
        ac = np.concatenate([[0], np.cumsum(costo[s])])
        pausa = s in "_,"
        orilla = k in (0, len(seq) - 1)
        lento = 0 if orilla else .12 if s == "," else .9
        ac = ac + lento * np.arange(T + 1) if pausa else ac
        base = mejor - ac
        nuevo, de = np.full(T + 1, INF), np.zeros(T + 1, int)
        if pausa:                                                      # pausa de cualquier largo: mínimo acumulado
            i0 = np.arange(T + 1)
            m, a = np.minimum.accumulate(base), np.maximum.accumulate(np.where(base <= np.minimum.accumulate(base), i0, 0))
            nuevo, de = m + ac + (0 if orilla else 3 if s == "," else 10), a
            igual = mejor <= nuevo
            nuevo, de = np.where(igual, mejor, nuevo), np.where(igual, i0, de)
        else:
            mu = np.log(DURA[s] / PASO)
            for d in range(3 if s not in "jwR" else 2, min(TOPE.get(s, 18), T) + 1):
                c = base[:T + 1 - d] + ac[d:] + (3.2 if np.log(d) > mu else 1.6) * ((np.log(d) - mu) / .42) ** 2
                q = c < nuevo[d:]
                nuevo[d:][q], de[d:][q] = c[q], np.arange(T + 1 - d)[q]
        mejor = nuevo
        atras.append(de)
    t, out = T, []
    for de in reversed(atras):
        out.append((int(de[t]), t))
        t = int(de[t])
    return out[::-1]


def alinear(textos: list[str], tramos: list[tuple[float, float]], x, hz: int = 16000, vueltas: int = 5):
    """[(sonido, desde, hasta)] en segundos para toda la voz. tramos: inicio y fin de cada escena."""
    import numpy as np
    X, E, B = rasgos(x, hz)
    G = [g for g in ARRANQUE]
    frases = []
    for t, (a, b) in zip(textos, tramos):
        seq = ["_"]
        for trozo in re.findall(r"[^,.;:!?…()—]+|[,.;:!?…()—]+", re.sub(r"(?<=\d)[.,](?=\d)", "", t)):
            if re.match(r"[,.;:!?…()—]", trozo):
                seq[-1] = "," if len(seq) > 1 else "_"
            for w in palabras(trozo):
                seq += sonidos(w) + ["_"]
        seq[-1] = "_"
        i, j = int(a / PASO), min(len(X), int(round(b / PASO)))
        if len(seq) > 1 and j - i > 3 * len(seq):
            frases.append((seq, i, j))
    if not frases:
        return []
    m0 = np.array([ARRANQUE[g] for g in G])
    obs = np.column_stack([E, B])
    C = ((obs[:, None, :] - m0[None]) ** 2 / np.array([60, 30, 30, 30, 36, 40])[None, None]).sum(2) * .5
    usados, partes = X[np.concatenate([np.arange(i, j) for _, i, j in frases])], []
    var = usados.var(0) + .05
    for v in range(vueltas):
        costo = {g: C[:, k] for k, g in enumerate(G)}
        calla = np.minimum(costo["_"], costo["="])
        costo.update({"j": costo["i"], "w": costo["u"], "_": calla, ",": calla})
        partes = [(seq, i, _viterbi({s: costo[s][i:j] for s in set(seq)}, seq, j - i)) for seq, i, j in frases]
        if v == vueltas - 1:
            break
        junta = {g: [] for g in G}
        for seq, i, seg in partes:
            for s, (a, b) in zip(seq, seg):
                if s in "_,":
                    for q in range(i + a, i + b):
                        junta["=" if C[q, G.index("=")] < C[q, G.index("_")] else "_"].append(q)
                    continue
                c = (b - a) // 5                                          # el centro del sonido, sin las orillas
                junta[GRUPO.get(s, s)].extend(range(i + a + c, i + b - c))
        medias, res = [], []
        todo = usados.mean(0)
        for k, g in enumerate(G):
            I = junta[g]
            n = len(I)
            mu = (X[I].sum(0) + 4 * todo) / (n + 4) if n else todo
            medias.append(mu)
            if n:
                res.append(((X[I] - mu) ** 2))
        var = np.concatenate(res).mean(0) + .02
        D = ((X[:, None, :] - np.array(medias)[None]) ** 2 / var).sum(2) * .5 * .55
        C = D + (C if v == 0 else C0) * .35                               # se conserva algo del arranque para no irse por otro lado
        if v == 0:
            C0 = ((obs[:, None, :] - m0[None]) ** 2 / np.array([60, 30, 30, 30, 36, 40])[None, None]).sum(2) * .5
    return [("_" if s == "," else s, (i + a) * PASO, (i + b) * PASO) for seq, i, seg in partes for s, (a, b) in zip(seq, seg) if b > a]


# ------------------------------------------------------------------ limpieza
MARGEN_INI, MARGEN_FIN = 0.05, 0.09        # aire que se deja antes de la primera letra y después de la última
CAIDA_MAX = 0.20                           # la última vocal puede seguir apagándose hasta este tanto
PAUSA_INTERNA = 0.30                       # una pausa dentro de la frase no pasa de aquí


def _a16k(y, hz: int):
    import numpy as np
    if hz == 16000:
        return y
    try:
        from scipy.signal import resample_poly
        from math import gcd
        d = gcd(16000, hz)
        return resample_poly(y, 16000 // d, hz // d)
    except ImportError:
        n = int(len(y) * 16000 / hz)
        return np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)


def partes_de(texto: str, y, hz: int):
    """[(sonido, desde, hasta)] de una frase suelta, sin las pausas de las orillas. Vacía si no se pudo."""
    x = _a16k(y, hz)
    if len(x) < 16000 * .3:
        return [], None
    x = x + 1e-5 * __import__("numpy").sin(__import__("numpy").arange(len(x)))
    partes = alinear([texto], [(0.0, len(x) / 16000)], x)
    while partes and partes[0][0] == "_":
        partes.pop(0)
    while partes and partes[-1][0] == "_":
        partes.pop()
    return partes, x


def limpiar(texto: str, y, hz: int):
    """(audio limpio, partes) de una frase. y: muestras entre -1 y 1. Las partes son del audio de entrada."""
    import numpy as np
    partes, x = partes_de(texto, y, hz)
    if not partes:
        return y, []
    _, E, _ = rasgos(x)
    ini, fin = partes[0][1], partes[-1][2]
    tope = fin + CAIDA_MAX
    while fin < tope and int(fin / PASO) < len(E) - 1 and E[int(fin / PASO)] > -26 and E[int(fin / PASO) + 1] <= E[int(fin / PASO)] + 2:
        fin += PASO                                              # la última vocal se apaga sola; si la energía sube, ya es otro ruido
    a, b = max(0, int((ini - MARGEN_INI) * hz)), min(len(y), int((fin + MARGEN_FIN) * hz))
    trozos, desde = [], a
    for s, p, q in partes:
        if s == "_" and q - p > PAUSA_INTERNA + .06:             # pausa interna larga (o con respiración): se saca el centro
            quita = (q - p - PAUSA_INTERNA) / 2
            medio = (p + q) / 2
            trozos.append(y[desde:int((medio - quita) * hz)])
            desde = int((medio + quita) * hz)
    trozos.append(y[desde:b])
    n = int(.012 * hz)
    sale = trozos[0].copy()
    for t in trozos[1:]:                                         # unión con fundido corto: sin clics
        if len(sale) > n and len(t) > n:
            r = np.linspace(0, 1, n)
            sale = np.concatenate([sale[:-n], sale[-n:] * (1 - r) + t[:n] * r, t[n:]])
        else:
            sale = np.concatenate([sale, t])
    e, f = min(len(sale) // 4, int(.015 * hz)), min(len(sale) // 4, int((MARGEN_FIN - .01) * hz))
    if e and f:
        sale[:e] *= np.linspace(0, 1, e)
        sale[-f:] *= np.linspace(1, 0, f) ** 1.5
    return sale, partes


# ------------------------------------------------------------------ medida
def tono(x, hz: int = 16000):
    """Altura de la voz (Hz) cada 10 ms en los tramos sonoros, por autocorrelación. NaN donde no hay voz."""
    import numpy as np
    n, h = int(.04 * hz), int(PASO * hz)
    lo, hi = int(hz / 330), int(hz / 70)
    T = max(0, (len(x) - n) // h)
    if not T:
        return np.zeros(0)
    m = np.stack([x[i * h:i * h + n] for i in range(T)])
    m = (m - m.mean(1, keepdims=True)) * np.hanning(n)
    r = np.fft.irfft(np.abs(np.fft.rfft(m, 2 * n)) ** 2)[:, :hi + 2]
    v = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 2 * n)) ** 2)[:hi + 2]
    c = (r / (r[:, :1] + 1e-9)) / (v / v[0])
    k = c[:, lo:hi].argmax(1) + lo
    fuerte = (c[np.arange(T), k] > .55) & (r[:, 0] > r[:, 0].max() * .004)
    return np.where(fuerte, hz / k, np.nan)


def medir(texto: str, partes, x) -> dict:
    """{silabas_s, melodia (semitonos entre lo grave y lo agudo), hz, cierre (semitonos del final contra el centro)}."""
    import numpy as np
    ini, fin = partes[0][1], partes[-1][2]
    callado = sum(b - a for s, a, b in partes if s == "_")
    f = tono(x[int(ini * 16000):int(fin * 16000)])
    f = f[~np.isnan(f)]
    if len(f) < 12:
        return {"silabas_s": 0.0, "melodia": 0.0, "hz": 0.0, "cierre": 0.0}
    c = 12 * np.log2(f / np.median(f))
    c = c[np.abs(c) < 11]                                        # saltos de octava del detector
    return {"silabas_s": sum(s in "aeiou" for s, _, _ in partes) / max(.2, fin - ini - callado),
            "melodia": float(np.percentile(c, 92) - np.percentile(c, 8)), "hz": float(np.median(f)), "cierre": float(np.median(c[-12:]))}
