"""Mezcla de contenido del agente (pedido del dueño, 2026-11-29).

En 50 publicaciones hubo cero guardados y cero compartidos: todo era anuncio. La cuenta
pasa a una mezcla 70/20/10 para que la gente tenga motivos para guardar, compartir y
seguir, y JDT siga apareciendo en cada pieza:

- util (70 %): enseña algo que el dueño de un negocio puede aplicar hoy (lista, señales,
  errores, antes/después). Primero el valor; JDT y su servicio aparecen al cierre.
- detras (20 %): cómo trabaja JDT (proceso, decisiones, cómo se piensa una solución),
  sin inventar clientes, casos ni cifras.
- venta (10 %): oferta directa de un servicio con CTA fuerte.

Uso:
    python3 mezcla.py --ver                -> JSON con el tipo que toca hoy (no escribe nada)
    python3 mezcla.py --marcar ID TIPO     -> registra el tipo usado por ese contenido
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
ESTADO = CARPETA / "mezcla_estado.json"
VENTANA = 10  # se mira la proporción en los últimos 10 contenidos

TIPOS = {
    "util": {
        "meta": 0.7,
        "que_es": "Contenido que se guarda: lista de pasos, señales de alerta, errores comunes, "
                  "plantilla mental o antes/después que el dueño de un negocio aplica hoy mismo.",
        "gancho": "Promete algo práctico y concreto («3 señales de que…», «Antes de contratar una app, revisa esto»).",
        "jdt": "El valor va primero y completo. JDT y UN servicio aparecen al cierre como el atajo "
               "(«¿Prefieres que lo hagamos por ti? Hablemos de tu proyecto»).",
        "cta": "Doble: «Guárdalo para cuando lo necesites» + CTA de marca.md con @technologicsjdt.",
    },
    "detras": {
        "meta": 0.2,
        "que_es": "Cómo trabaja JDT: el proceso Analizamos/Desarrollamos/Entregamos, qué se pregunta en la "
                  "primera reunión, cómo se decide entre web, app o automatización. Nada de clientes, "
                  "casos ni cifras inventadas.",
        "gancho": "Curiosidad sobre el oficio («Así decidimos si tu negocio necesita una app o no»).",
        "jdt": "JDT es el narrador; el servicio se nombra en el desarrollo.",
        "cta": "CTA de marca.md con @technologicsjdt.",
    },
    "venta": {
        "meta": 0.1,
        "que_es": "Oferta directa de UN servicio de marca.md para un dolor concreto.",
        "gancho": "El dolor del cliente en una frase.",
        "jdt": "JDT y el servicio desde la mitad del video.",
        "cta": "Fuerte: «Escríbenos y te respondemos en menos de 24 horas» + @technologicsjdt.",
    },
}


def cargar() -> list[dict]:
    if ESTADO.exists():
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    return []


def tipo_de_hoy(registros: list[dict] | None = None) -> dict:
    """El tipo que más lejos está de su proporción en la ventana reciente."""
    recientes = (cargar() if registros is None else registros)[-VENTANA:]
    total = len(recientes) + 1  # cuenta la pieza de hoy
    conteo = {t: sum(1 for r in recientes if r.get("tipo") == t) for t in TIPOS}
    # Déficit = cuántas piezas le faltan a cada tipo para su meta; gana el mayor.
    # El orden de TIPOS desempata a favor de «util».
    deficit = {t: TIPOS[t]["meta"] * total - conteo[t] for t in TIPOS}
    elegido = max(TIPOS, key=lambda t: deficit[t])
    return {"tipo": elegido, **TIPOS[elegido], "ultimos": conteo, "ventana": len(recientes)}


def marcar(id_contenido: str, tipo: str) -> None:
    if tipo not in TIPOS:
        raise SystemExit(f"Tipo desconocido: {tipo}. Usa uno de: {', '.join(TIPOS)}")
    registros = [r for r in cargar() if r.get("id") != id_contenido]
    registros.append({"id": id_contenido, "tipo": tipo, "fecha": datetime.now(timezone.utc).isoformat()})
    ESTADO.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Registrado: {id_contenido} -> {tipo}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ver", action="store_true")
    parser.add_argument("--marcar", nargs=2, metavar=("ID", "TIPO"))
    args = parser.parse_args()
    if args.marcar:
        marcar(*args.marcar)
    else:
        print(json.dumps(tipo_de_hoy(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
