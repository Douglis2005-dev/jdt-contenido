"""Lectura confiable de las métricas de Instagram (pedido del dueño, 2026-11-29).

metricas.md lo escribe n8n y sus rankings mezclan publicaciones con alcance de 2 o 3
personas: con tan pocos datos un like del propio equipo da tasas del 150 % y el agente
saca conclusiones de ruido. Este script relee metricas.json y solo usa como evidencia
lo que tiene alcance suficiente. También separa la pauta de lo orgánico y avisa cuando
el dueño publicó muchas piezas a la vez.

Uso:
    python3 metricas_utiles.py            -> JSON con la lectura confiable
    python3 metricas_utiles.py --md       -> lo mismo en texto corto para el borrador
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
METRICAS = CARPETA / "metricas.json"

ALCANCE_MINIMO = 30      # por debajo, la publicación no sirve como evidencia
MIN_POR_GRUPO = 3        # mínimo de publicaciones confiables para comparar un grupo
FACTOR_PAUTA = 5         # alcance >= 5x la mediana orgánica = posible pauta
PAUTA_RELEVANTE = 20.0   # % de vistas por anuncios a partir del cual se separa la pauta
TANDA = 3                # 3 o más publicaciones en el mismo minuto = se subieron en tanda


def _num(x) -> float:
    return float(x or 0)


def _resumen_pub(p: dict) -> dict:
    return {
        "publicado": p.get("publicado"),
        "formato": p.get("formato"),
        "gancho": (p.get("gancho") or "")[:90],
        "alcance": p.get("alcance"),
        "vistas": p.get("vistas"),
        "guardados": p.get("guardados"),
        "compartidos": p.get("compartidos"),
        "retencionMediaSeg": p.get("retencionMediaSeg"),
        "pasoInicioPct": p.get("pasoInicioPct"),
        "link": p.get("link"),
    }


def _valor(p: dict) -> float:
    """Orden por utilidad real: compartidos y guardados primero, luego alcance y retención."""
    return (_num(p.get("compartidos")) * 10 + _num(p.get("guardados")) * 10
            + _num(p.get("alcance")) * 0.1 + _num(p.get("retencionMediaSeg")))


def analizar(datos: dict) -> dict:
    pubs = datos.get("publicaciones") or []
    cuenta = datos.get("cuenta") or {}
    maduras = [p for p in pubs if p.get("maduro") is True]

    # Pauta: Instagram solo la da a nivel de cuenta (vistasPorFormato con k = AD).
    vistas_formato = {x.get("k"): _num(x.get("pct")) for x in cuenta.get("vistasPorFormato") or []}
    pct_pauta = vistas_formato.get("AD", 0.0)
    alcances = sorted(_num(p.get("alcance")) for p in maduras)
    mediana = statistics.median(alcances) if alcances else 0.0
    posible_pauta = []
    if pct_pauta >= PAUTA_RELEVANTE and mediana > 0:
        umbral = max(FACTOR_PAUTA * mediana, 2 * ALCANCE_MINIMO)
        posible_pauta = [p for p in maduras if _num(p.get("alcance")) >= umbral]
    ids_pauta = {p.get("id") for p in posible_pauta}

    confiables = [p for p in maduras
                  if _num(p.get("alcance")) >= ALCANCE_MINIMO and p.get("id") not in ids_pauta]

    grupos = {}
    for campo in ("formato", "franja"):
        acumulado = defaultdict(list)
        for p in confiables:
            acumulado[p.get(campo) or "?"].append(p)
        grupos[campo] = {
            k: {
                "pubs": len(v),
                "alcance_prom": round(statistics.mean(_num(p.get("alcance")) for p in v), 1),
                "guardados": sum(int(_num(p.get("guardados"))) for p in v),
                "compartidos": sum(int(_num(p.get("compartidos"))) for p in v),
            }
            for k, v in acumulado.items() if len(v) >= MIN_POR_GRUPO
        }

    tandas = Counter(p.get("publicado") for p in pubs if p.get("publicado"))
    tandas = {k: n for k, n in sorted(tandas.items()) if n >= TANDA}

    temas = Counter((p.get("gancho") or "")[:40].lower() for p in pubs if p.get("gancho"))
    duplicados = sum(1 for n in temas.values() if n > 1)

    total_guardados = sum(int(_num(p.get("guardados"))) for p in pubs)
    total_compartidos = sum(int(_num(p.get("compartidos"))) for p in pubs)

    avisos = []
    if len(confiables) < MIN_POR_GRUPO:
        avisos.append(
            f"Solo {len(confiables)} publicaciones maduras con alcance >= {ALCANCE_MINIMO}: "
            "no hay evidencia suficiente para sacar reglas de formato, hora ni duración. "
            "No uses el Top 3, las Lecciones ni las tasas de metricas.md como si fueran tendencia."
        )
    if pct_pauta >= PAUTA_RELEVANTE:
        avisos.append(
            f"El {pct_pauta:.0f} % de las vistas de 28 días vino de anuncios: los picos de alcance no "
            "prueban que la idea funcione sola."
        )
    if total_guardados == 0 and total_compartidos == 0 and pubs:
        avisos.append(
            "Cero guardados y cero compartidos en todas las publicaciones: el contenido no se está "
            "percibiendo útil. Prioriza piezas de tipo «útil» (mezcla.py) que valga la pena guardar."
        )
    if tandas:
        avisos.append(
            "Se publicaron varias piezas en el mismo minuto (" + ", ".join(f"{k}: {n}" for k, n in tandas.items())
            + "). Recuérdale al dueño en el informe: una pieza al día, programada."
        )
    if duplicados:
        avisos.append(f"{duplicados} temas salieron dos veces (Reel y banner con el mismo gancho).")

    return {
        "alcance_minimo": ALCANCE_MINIMO,
        "seguidores": cuenta.get("seguidores"),
        "pct_vistas_pauta_28d": pct_pauta,
        "publicaciones": len(pubs),
        "maduras": len(maduras),
        "confiables": len(confiables),
        "posible_pauta": [_resumen_pub(p) for p in posible_pauta],
        "mejores": [_resumen_pub(p) for p in sorted(confiables, key=_valor, reverse=True)[:3]],
        "flojas": [_resumen_pub(p) for p in sorted(confiables, key=_valor)[:3]],
        "grupos": grupos,
        "guardados_total": total_guardados,
        "compartidos_total": total_compartidos,
        "tandas": tandas,
        "avisos": avisos,
    }


def como_texto(r: dict) -> str:
    lineas = [
        f"Métricas confiables: {r['confiables']} de {r['maduras']} maduras (alcance >= {r['alcance_minimo']}, sin posible pauta).",
        f"Vistas por anuncios (28 d): {r['pct_vistas_pauta_28d']:.0f} %. Guardados: {r['guardados_total']} · compartidos: {r['compartidos_total']}.",
    ]
    for etiqueta, clave in (("Posible pauta", "posible_pauta"), ("Mejores", "mejores"), ("Flojas", "flojas")):
        for p in r[clave]:
            lineas.append(f"{etiqueta}: {p['formato']} · alcance {p['alcance']} · «{p['gancho']}»")
    for a in r["avisos"]:
        lineas.append(f"Aviso: {a}")
    return "\n".join(lineas)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--md", action="store_true")
    parser.add_argument("--archivo", default=str(METRICAS))
    args = parser.parse_args()
    ruta = Path(args.archivo)
    if not ruta.exists():
        print(json.dumps({"error": "no existe metricas.json"}, ensure_ascii=False))
        return
    r = analizar(json.loads(ruta.read_text(encoding="utf-8")))
    print(como_texto(r) if args.md else json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
