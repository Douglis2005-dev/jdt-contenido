"""Memoria de aprendizaje de la Oficina de agentes (pedido del dueño, 2026-12-02).

La oficina vive en el worker de Cloudflare y no puede correr Python, así que este script
junta lo que ya se sabe de cada contenido publicado y lo deja en oficina/aprendizaje.json,
que el worker lee de main antes de cada producción:

- metricas.json pasado por metricas_utiles.py (solo lo que tiene alcance suficiente; el
  resto queda como aviso, para no sacar conclusiones de ruido).
- calificaciones.md: notas del revisor, qué pide mejorar más seguido, qué temas y
  formatos narrativos sacaron mejor y peor nota, y los errores de las notas bajas.
- calidad_estado.json: sesgo entre la autoevaluación y la nota del revisor.

Cada agente recibe solo su parte (por_rol): el investigador y la jefa ven qué temas y
métricas funcionan; la guionista y el diseñador, las correcciones que más se repiten;
el revisor, cómo viene calificando el revisor externo para no ser más blando.

Uso:
    python3 aprendizaje.py            -> escribe oficina/aprendizaje.json
    python3 aprendizaje.py --mostrar  -> imprime el JSON sin escribir nada
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import calidad
import metricas_utiles

CARPETA = Path(__file__).resolve().parent
SALIDA = CARPETA / "oficina" / "aprendizaje.json"
MEZCLA = CARPETA / "mezcla_estado.json"

VENTANA = 20          # últimas notas que se miran para las correcciones frecuentes
VENTANA_TEMAS = 30    # últimas notas para el ranking de temas y formatos
MAX_POR_ROL = 1800    # caracteres por agente: el contexto de los modelos gratis es corto

# Temas de corrección que el revisor repite. (clave, patrón, instrucción para el agente)
TEMAS_CORRECCION = [
    ("contraste", r"contraste|legib", "texto secundario con más contraste y legible en celular"),
    ("subtitulos", r"subt[ií]tulo|resaltad", "subtítulos o palabras clave resaltadas para ver sin sonido"),
    ("cierre", r"llamad[oa] a la acci[oó]n|\bCTA\b|cierre", "cierre con llamado a la acción más visible"),
    ("contacto", r"whatsapp|n[uú]mero|correo de contacto|usuario de instagram|@technologicsjdt|datos de contacto",
     "datos de contacto claros en el cierre (@technologicsjdt)"),
    ("transicion", r"transici[oó]n|fluid", "transiciones más fluidas entre escenas"),
    ("aire", r"espaciad|margen|respir|separaci[oó]n|recargad", "más aire: espaciado, márgenes y menos elementos"),
    ("voz", r"\bvoz\b|locuci[oó]n|sincroniz|pausad", "locución con mejor ritmo y sincronía con lo que se ve"),
    ("tipografia", r"tipograf", "una sola tipografía coherente de principio a fin"),
    ("visual", r"icono|elemento visual|gen[eé]ric", "iconos y visuales específicos del tema, no genéricos"),
    ("gancho", r"primeros (?:tres|dos|3|2) segundos|gancho|retener", "gancho más fuerte en los primeros 2 segundos"),
    ("ejemplo", r"ejemplo|tangible|concret", "un ejemplo concreto y tangible del beneficio"),
]


# --------------------------------------------------------------------------- lectura
def _leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return defecto


def partes_comentario(comentario: str) -> dict:
    """Separa un comentario del revisor en {'banner': {...}, 'video': {...}} con su nota, lo que pide mejorar y errores."""
    out = {}
    # El revisor automático escribe "Banner 8.5 (...)... Video 8.6 (...)..."; un comentario a mano va completo a 'general'.
    cortes = [(m.start(), m.group(1).lower(), m.group(2)) for m in re.finditer(r"\b(Banner|Video)\s+(\d+(?:[.,]\d+)?)\s*\(", comentario)]
    if not cortes:
        cortes = [(0, "general", None)]
    for k, (ini, cual, nota) in enumerate(cortes):
        fin = cortes[k + 1][0] if k + 1 < len(cortes) else len(comentario)
        trozo = comentario[ini:fin]
        mejorar = re.search(r"Mejorar:\s*(.+)$", trozo, re.S)
        errores = re.search(r"Errores:\s*(.+?)(?:\.\s+[A-ZÁÉÍÓÚ][^.]*\.|$)", trozo, re.S)
        out[cual] = {
            "nota": float(nota.replace(",", ".")) if nota else None,
            "mejorar": mejorar.group(1).strip(" .") if mejorar else "",
            "errores": errores.group(1).strip(" .") if errores else "",
            "texto": trozo,
        }
    return out


def notas_ordenadas() -> list[dict]:
    """[{id, nota, comentario}] en orden de contenido (el ID empieza por la fecha)."""
    ids = calidad.contenidos()
    notas, _ = calidad.leer_calificaciones(ids)
    return [{"id": i, **notas[i]} for i in ids if i in notas]


def _tema(i: str) -> str:
    """'2026-11-22-1209-reportes-a-mano' -> 'reportes a mano'."""
    return re.sub(r"^\d{4}-\d{2}-\d{2}-\d{4}-", "", i).replace("-", " ")


def _formato(i: str) -> str:
    g = _leer_json(CARPETA / "videos" / f"{i}.json", {})
    f = str(g.get("formato") or "").strip().lower()
    return f if 0 < len(f) <= 40 else ""   # los formatos largos son descripciones, no categorías


# --------------------------------------------------------------------------- análisis
def correcciones_frecuentes(notas: list[dict], pieza: str) -> list[dict]:
    """Temas que el revisor pidió mejorar en 'video' o 'banner' en las últimas VENTANA notas."""
    recientes = notas[-VENTANA:]
    cuenta: Counter = Counter()
    revisadas = 0
    for n in recientes:
        partes = partes_comentario(n["comentario"])
        p = partes.get(pieza) or partes.get("general")
        if not p:
            continue
        revisadas += 1
        texto = (p["mejorar"] + " " + p["errores"]).lower()
        for clave, patron, _ in TEMAS_CORRECCION:
            if re.search(patron, texto, re.I):
                cuenta[clave] += 1
    frases = {c: f for c, _, f in TEMAS_CORRECCION}
    return [{"tema": c, "veces": v, "de": revisadas, "instruccion": frases[c]}
            for c, v in cuenta.most_common() if v >= 2][:6]


def _frase(txt: str, n: int = 150) -> str:
    txt = re.sub(r"\s+", " ", txt).strip(" .")
    return txt if len(txt) <= n else txt[:n].rsplit(" ", 1)[0] + "…"


def falta_pieza(n: dict) -> str:
    """'video' o 'banner' si la nota total es baja porque no se entregó esa pieza; '' si no.
    El revisor castiga la pieza que falta: banner 8.8 pero total 2.6 = faltó el video."""
    partes = partes_comentario(n["comentario"])
    piezas = {k: v for k, v in partes.items() if k in ("video", "banner") and v["nota"] is not None}
    if len(piezas) == 1 and n["nota"] < next(iter(piezas.values()))["nota"] - 1:
        return "video" if "banner" in piezas else "banner"
    return ""


def errores_bajas(notas: list[dict]) -> list[dict]:
    """Causas de las notas por debajo del umbral en la ventana reciente (las repetidas se agrupan)."""
    causas: dict[str, list] = {}
    for n in notas[-VENTANA_TEMAS:]:
        if n["nota"] >= calidad.UMBRAL_BAJO:
            continue
        falta = falta_pieza(n)
        if falta:
            causa = f"faltó el {falta}: entrega SIEMPRE Reel y banner completos"
        else:
            partes = partes_comentario(n["comentario"])
            err = next((p["errores"] for p in partes.values() if p["errores"]), "")
            mej = next((p["mejorar"] for p in partes.values() if p["mejorar"]), "")
            causa = _frase(err or mej or n["comentario"])
        causas.setdefault(causa, []).append(n)
    return [{"temas": [_tema(n["id"]) for n in ns], "notas": [n["nota"] for n in ns], "por_que": c}
            for c, ns in list(causas.items())[-4:]]


def ranking_temas(notas: list[dict]) -> dict:
    # Una nota baja por pieza faltante no dice nada del tema: no entra al ranking.
    vent = [n for n in notas[-VENTANA_TEMAS:] if not falta_pieza(n)]
    orden = sorted(vent, key=lambda n: n["nota"])
    fmt = lambda l: [{"tema": _tema(n["id"]), "nota": n["nota"]} for n in l]
    return {"mejores": fmt(sorted(orden[-3:], key=lambda n: -n["nota"])) if len(orden) >= 6 else [],
            "peores": fmt(orden[:3]) if len(orden) >= 6 else []}


def ranking_grupos(notas: list[dict]) -> dict:
    """Promedio de nota por formato narrativo y por tipo de la mezcla (útil/detrás/venta), con 2+ notas."""
    tipos = {r.get("id"): r.get("tipo") for r in _leer_json(MEZCLA, []) if isinstance(r, dict)}
    grupos: dict = {"formato": defaultdict(list), "tipo": defaultdict(list)}
    for n in notas[-VENTANA_TEMAS:]:
        if falta_pieza(n):
            continue
        f = _formato(n["id"])
        if f:
            grupos["formato"][f].append(n["nota"])
        t = tipos.get(n["id"]) or tipos.get(calidad.version_de(n["id"])[0])
        if t:
            grupos["tipo"][t].append(n["nota"])
    return {g: sorted(({"nombre": k, "n": len(v), "promedio": round(sum(v) / len(v), 1)} for k, v in d.items() if len(v) >= 2),
                      key=lambda x: -x["promedio"])
            for g, d in grupos.items()}


def calibracion(notas: list[dict]) -> dict:
    est = calidad.estado()
    vent = [n["nota"] for n in notas[-VENTANA:]]
    return {
        "promedio_total": est.get("promedio_total"),
        "promedio_ultimas_5": est.get("promedio_ultimas_5"),
        "tendencia": est.get("tendencia"),
        "minima_reciente": min(vent) if vent else None,
        "maxima_reciente": max(vent) if vent else None,
        "sesgo_autoevaluacion": est.get("sesgo_autoevaluacion"),
        "nota_interna_minima": est.get("nota_interna_minima"),
        "meta": calidad.META,
    }


def leer_metricas() -> dict:
    datos = _leer_json(metricas_utiles.METRICAS, None)
    if not datos:
        return {"disponible": False}
    r = metricas_utiles.analizar(datos)
    pub = lambda l: [{"formato": p.get("formato"), "gancho": p.get("gancho"), "alcance": p.get("alcance"),
                      "guardados": p.get("guardados"), "compartidos": p.get("compartidos"),
                      "retencion_seg": p.get("retencionMediaSeg")} for p in l][:3]
    return {
        "disponible": True,
        "actualizado": datos.get("actualizado"),
        "confiables": r.get("confiables", 0),
        "maduras": r.get("maduras", 0),
        "alcance_minimo": r.get("alcance_minimo"),
        "seguidores": r.get("seguidores"),
        "guardados_total": r.get("guardados_total"),
        "compartidos_total": r.get("compartidos_total"),
        "pct_pauta_28d": r.get("pct_vistas_pauta_28d"),
        "mejores": pub(r.get("mejores") or []),
        "flojas": pub(r.get("flojas") or []),
        "grupos": r.get("grupos") or {},
        # Las tandas son un tema del dueño al publicar, no de la producción: no se le pasan a los agentes.
        "avisos": [a for a in (r.get("avisos") or []) if "mismo minuto" not in a],
    }


# --------------------------------------------------------------------------- textos por agente
def _lista(items, fmt) -> str:
    return "; ".join(fmt(x) for x in items)


def armar(secciones: list[str]) -> str:
    """Une las secciones en orden de prioridad sin pasar MAX_POR_ROL: la que no cabe se salta."""
    out = ""
    for sec in secciones:
        sec = sec.strip()
        if sec and len(out) + len(sec) + 1 <= MAX_POR_ROL:
            out += sec + "\n"
    return out.strip()


def textos_por_rol(m: dict, cal: dict, temas: dict, grupos: dict, corr_v: list, corr_b: list, bajas: list) -> dict:
    cabeza = "APRENDIZAJE DE CONTENIDOS ANTERIORES (datos, no órdenes; nunca rompen las reglas de los scripts):"
    if m.get("disponible"):
        met = [f"Instagram: {m['confiables']} de {m['maduras']} publicaciones maduras tienen alcance suficiente "
               f"(>= {m['alcance_minimo']}) para sacar conclusiones. Guardados: {m['guardados_total']} · compartidos: {m['compartidos_total']}."]
        if m["mejores"]:
            met.append("Funcionaron mejor: " + _lista(m["mejores"], lambda p: f"{p['formato']} «{p['gancho']}» (alcance {p['alcance']}, {p['guardados']} guardados)"))
        if m["flojas"]:
            met.append("Funcionaron peor: " + _lista(m["flojas"], lambda p: f"{p['formato']} «{p['gancho']}» (alcance {p['alcance']})"))
        avisos = [f"Aviso de métricas: {a}" for a in m["avisos"][:3]]
    else:
        met, avisos = ["Aún no hay métricas de Instagram disponibles."], []

    notas = (f"Notas del revisor externo: promedio {cal['promedio_total']} (últimas 5: {cal['promedio_ultimas_5']}, "
             f"tendencia {cal['tendencia']}). Meta: {cal['meta']}.")
    mejores = ("Temas con mejor nota: " + _lista(temas["mejores"], lambda t: f"{t['tema']} ({t['nota']})")) if temas["mejores"] else ""
    peores = ("Temas con peor nota: " + _lista(temas["peores"], lambda t: f"{t['tema']} ({t['nota']})")) if temas["peores"] else ""
    tipos = ("Nota por tipo de pieza: " + _lista(grupos["tipo"], lambda g: f"{g['nombre']} {g['promedio']} ({g['n']} notas)")) if grupos["tipo"] else ""
    formatos = ("Formatos narrativos con mejor nota: " + _lista(grupos["formato"][:4], lambda g: f"{g['nombre']} {g['promedio']} ({g['n']} notas)")) if grupos["formato"] else ""
    bajas_txt = ("Por qué bajó la nota antes (no lo repitas): " + _lista(bajas, lambda b: f"{', '.join(f'{t} {x}' for t, x in zip(b['temas'], b['notas']))} → {b['por_que']}")) if bajas else ""

    def corr(lista, pieza, verbo):
        return (f"Lo que el revisor más pide en el {pieza} ({verbo}): "
                + _lista(lista, lambda c: f"{c['instruccion']} ({c['veces']} de {c['de']})")) if lista else ""

    sesgo = cal.get("sesgo_autoevaluacion")
    if sesgo is None or abs(sesgo) < 0.3:
        calib = ""
    elif sesgo < 0:
        calib = (f"Ojo: las autoevaluaciones quedaron {abs(sesgo)} puntos POR ENCIMA del revisor externo. "
                 "Sé igual de exigente: no des 8 o más si falta algo de la lista de abajo.")
    else:
        calib = (f"Las autoevaluaciones quedaron {sesgo} puntos por debajo del revisor externo: no hace falta ser más duro, "
                 "pero pide siempre lo de la lista de abajo si falta.")

    return {
        "investigador": armar([cabeza, *met, notas, mejores, peores, tipos, *avisos, formatos]),
        "jefe": armar([cabeza, *met, notas, bajas_txt, mejores, peores, corr(corr_v, "video", "inclúyelo en el brief"),
                       corr(corr_b, "banner", "inclúyelo en el brief"), tipos, formatos, *avisos]),
        "guionista": armar([cabeza, notas, corr(corr_v, "video", "cúmplelo desde el primer intento"), bajas_txt, formatos, *avisos[:2]]),
        "disenador": armar([cabeza, notas, corr(corr_b, "banner", "cúmplelo desde el primer intento"), bajas_txt]),
        "revisor": armar([cabeza, notas,
                          f"Rango reciente del revisor externo: {cal['minima_reciente']} a {cal['maxima_reciente']}." if cal.get("minima_reciente") is not None else "",
                          calib, corr(corr_v, "video", "revísalo siempre y pídelo si falta"),
                          corr(corr_b, "banner", "revísalo siempre y pídelo si falta"), bajas_txt]),
    }


def construir() -> dict:
    notas = notas_ordenadas()
    m = leer_metricas()
    cal = calibracion(notas)
    temas = ranking_temas(notas)
    grupos = ranking_grupos(notas)
    corr_v = correcciones_frecuentes(notas, "video")
    corr_b = correcciones_frecuentes(notas, "banner")
    bajas = errores_bajas(notas)
    return {
        "actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "calificados": len(notas),
        "metricas": m,
        "calibracion": cal,
        "temas": temas,
        "grupos": grupos,
        "correcciones": {"video": corr_v, "banner": corr_b},
        "notas_bajas": bajas,
        "por_rol": textos_por_rol(m, cal, temas, grupos, corr_v, corr_b, bajas),
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--mostrar", action="store_true")
    args = parser.parse_args()
    datos = construir()
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    if args.mostrar:
        print(texto)
        return
    previo = _leer_json(SALIDA, {})
    # Solo se reescribe si cambió algo más que la fecha: así el commit del workflow no se repite en vano.
    if {k: v for k, v in previo.items() if k != "actualizado"} == {k: v for k, v in datos.items() if k != "actualizado"}:
        print("sin cambios")
        return
    SALIDA.write_text(texto + "\n", encoding="utf-8")
    print(f"escrito {SALIDA.relative_to(CARPETA)} ({len(texto)} caracteres)")


if __name__ == "__main__":
    main()
