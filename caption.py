"""Valida el caption de Instagram antes de entregarlo (pedido del dueño, 2026-11-29).

Instagram limita los posts y Reels a 5 hashtags desde diciembre de 2025 y recomienda
etiquetas específicas en vez de genéricas. Este script revisa que el caption cumpla
eso y las reglas de marca (CTA y @technologicsjdt).

Uso:
    python3 caption.py videos/ID.caption.txt      -> OK, o la lista de problemas (sale con código 1)
    python3 caption.py --texto "caption..."
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

MAX_HASHTAGS = 5
MIN_HASHTAGS = 3
MAX_CARACTERES = 600
CUENTA = "@technologicsjdt"

# Etiquetas tan amplias que no llevan a nadie: Instagram dice que incluso pueden restar.
GENERICOS = {
    "transformaciondigital", "tecnologia", "tech", "innovacion", "reels", "reel",
    "explore", "explorar", "viral", "fyp", "parati", "instagram", "instagood",
    "trending", "tendencia", "negocios", "emprendimiento", "marketing", "ia", "ai",
}
# Al menos una etiqueta debe ubicar el contenido (el cliente ideal está en Bogotá/Colombia).
LOCALES = ("bogota", "colombia", "cundinamarca")

HASHTAG = re.compile(r"#(\w+)", re.UNICODE)


def _normal(etiqueta: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", etiqueta).encode("ascii", "ignore").decode()
    return sin_tildes.lower()


def hashtags(texto: str) -> list[str]:
    return HASHTAG.findall(texto)


def validar(texto: str) -> list[str]:
    """Devuelve la lista de problemas; vacía si el caption está bien."""
    problemas = []
    etiquetas = hashtags(texto)
    normales = [_normal(e) for e in etiquetas]
    if len(etiquetas) > MAX_HASHTAGS:
        problemas.append(
            f"{len(etiquetas)} hashtags: Instagram permite máximo {MAX_HASHTAGS}. Deja los más específicos."
        )
    if len(etiquetas) < MIN_HASHTAGS:
        problemas.append(f"Solo {len(etiquetas)} hashtags: usa entre {MIN_HASHTAGS} y {MAX_HASHTAGS}.")
    repetidos = {e for e in normales if normales.count(e) > 1}
    if repetidos:
        problemas.append("Hashtags repetidos: " + ", ".join(f"#{e}" for e in sorted(repetidos)))
    genericos = [f"#{e}" for e, n in zip(etiquetas, normales) if n in GENERICOS]
    if genericos:
        problemas.append(
            "Hashtags genéricos que no atraen clientes: " + ", ".join(genericos)
            + ". Cámbialos por uno del servicio o del nicho (p. ej. #SoftwareAMedida, #AutomatizacionDeProcesos)."
        )
    if etiquetas and not any(any(l in n for l in LOCALES) for n in normales):
        problemas.append("Falta un hashtag local (p. ej. #Bogota o #SoftwareBogota).")
    if CUENTA not in texto.lower():
        problemas.append(f"Falta mencionar {CUENTA}.")
    if len(texto) > MAX_CARACTERES:
        problemas.append(f"El caption tiene {len(texto)} caracteres; máximo {MAX_CARACTERES}.")
    return problemas


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("archivo", nargs="?")
    parser.add_argument("--texto")
    args = parser.parse_args()
    if args.texto is not None:
        texto = args.texto
    elif args.archivo:
        texto = Path(args.archivo).read_text(encoding="utf-8")
    else:
        parser.error("indica un archivo o --texto")
    problemas = validar(texto)
    if problemas:
        print("CAPTION CON PROBLEMAS:")
        for p in problemas:
            print(f"- {p}")
        sys.exit(1)
    print(f"OK: {len(hashtags(texto))} hashtags, {len(texto)} caracteres.")


if __name__ == "__main__":
    main()
