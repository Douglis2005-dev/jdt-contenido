"""Reglas de contenido que se pueden medir sin opinión (revisión de la oficina, 2026-12-21).

  - tema_del_banner: el banner debe hablar del tema que se le asignó (11 banners de diciembre hablaban de otra cosa).
  - promesas: marca.md prohíbe garantías («sin errores», «garantizado», «100 %»...).
  - cifras_inventadas: un contador o una gráfica del Reel no puede mostrar números que el guion no dice.
  - ajustar_hashtags: quita etiquetas de un nicho del que la pieza no habla (#AppsParaRestaurantes salía en todo).

Todas reciben datos ya leídos y devuelven listas de errores (o el texto corregido); no leen ni escriben archivos.
"""
from __future__ import annotations

import re
import unicodedata

_VACIAS = set("""sobre desde hasta cuando donde porque entre negocio negocios empresa empresas cada todavia nadie alguien tiene
tienen puede pueden quien quienes hacer vive viven forma tuyo tuya medida software sistema sistemas propio propia manera siempre
nunca ahora antes despues trabajo trabajar""".split())
_SIGLAS = r"\b(?:web|seo|erp|crm|api|app|ia)\b"


def normal(texto: str) -> str:
    return unicodedata.normalize("NFKD", str(texto or "").lower()).encode("ascii", "ignore").decode()


def raices(texto: str) -> set[str]:
    """Palabras con contenido, recortadas a 5 letras para que «factura» y «facturación» cuenten igual."""
    t = normal(texto)
    return {p[:5] for p in re.findall(r"[a-z]{4,}", t) if p not in _VACIAS} | set(re.findall(_SIGLAS, t))


def texto_banner(banner: dict) -> str:
    b = banner or {}
    return " ".join(str(x) for x in [b.get("titulo") or "", b.get("subtitulo") or "", *(b.get("puntos") or []), b.get("etiqueta") or ""])


def tema_del_banner(banner: dict, caption: str, banner_tema: dict) -> list[str]:
    titulo = str((banner_tema or {}).get("titulo") or "")
    pedidas = raices(titulo)
    if not pedidas or pedidas & raices(texto_banner(banner) + " " + str(caption or "")):
        return []
    return [f"habla de otro tema: el que tiene asignado es «{titulo[:90]}». Reescribe título, subtítulo, puntos y caption sobre ESE tema."]


# ---------------------------------------------------------------- promesas
_PROMESA = re.compile(r"(?:sin|cero|libres?\s+de)\s+(?:ning[uú]n\s+)?\*?error(?:es)?|garantiz\w*|resultados?\s+inmediat\w*|100\s?%", re.I)


def promesas(texto: str) -> list[str]:
    halladas = sorted({re.sub(r"\s+", " ", m.group(0)).strip("* ").lower() for m in _PROMESA.finditer(str(texto or ""))})
    return [f"promete algo que JDT no garantiza («{'», «'.join(halladas)}»): di qué hace el sistema (avisa, revisa, registra), no que todo saldrá perfecto."] if halladas else []


# ---------------------------------------------------------------- cifras
_NUMEROS = {"uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
            "once": 11, "doce": 12, "quince": 15, "veinte": 20, "veinticuatro": 24, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
            "sesenta": 60, "noventa": 90, "cien": 100, "ciento": 100, "mil": 1000}


def numeros_en(texto: str) -> set[float]:
    t = normal(texto)
    hallados = set()
    for m in re.findall(r"\d+(?:[.,]\d+)*", t):
        entero = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", m)            # 10.000 -> 10000
        try:
            hallados.add(float(entero.replace(",", ".")))
        except ValueError:
            pass
    palabras = re.findall(r"[a-z]+", t)
    for i, p in enumerate(palabras):
        if p in _NUMEROS:
            hallados.add(float(_NUMEROS[p]))
            if i + 1 < len(palabras) and palabras[i + 1] == "mil" and p != "mil":
                hallados.add(float(_NUMEROS[p] * 1000))
    return hallados


def cifras_inventadas(llamadas: list[dict], guion: dict) -> list[str]:
    """llamadas = lo que registró el ensayo: [{"n": "contador", "args": [...]}]. Solo mira contador y edificios con sufijo."""
    dichas = numeros_en(" ".join(f"{e.get('voz', '')} {e.get('texto', '')}" for e in (guion.get("escenas") or []) if isinstance(e, dict)))
    errores = []
    for ll in llamadas or []:
        args = ll.get("args") or []
        opciones = next((a for a in reversed(args) if isinstance(a, dict)), {})
        sufijo = str(opciones.get("sufijo") or "")
        if ll.get("n") == "contador":
            valores = [args[2]] if len(args) > 2 else []
        elif ll.get("n") == "edificios" and sufijo.strip():
            valores = args[2] if len(args) > 2 and isinstance(args[2], list) else []
        else:
            continue
        sobran = [v for v in valores if isinstance(v, (int, float)) and not isinstance(v, bool) and v != 0 and float(v) not in dichas]
        if sobran:
            muestra = ", ".join(f"{v:g}{sufijo}" for v in sobran[:4])
            errores.append(f"KIT.{ll['n']} muestra cifras que el guion no dice ({muestra}): usa solo números de la voz o cambia ese componente por uno sin cifras")
    return errores


# ---------------------------------------------------------------- hashtags
_NICHOS = {
    "appspararestaurantes": r"restaurant|menu|mesa|domicilio|comida|cocina|cafe|reserva|pedido",
    "inventariopyme": r"inventari|bodega|stock|existencia|almacen|producto",
}
_RELEVOS = ["#SoftwareAMedida", "#AutomatizacionDeProcesos", "#DesarrolloWeb", "#AppsMoviles"]


def ajustar_hashtags(caption: str, contexto: str = "") -> str:
    """Cambia una etiqueta de nicho que no viene al caso por una del servicio (o la quita si ya hay suficientes)."""
    caption = str(caption or "")
    cuerpo = normal(re.sub(r"#\w+", " ", caption) + " " + str(contexto or ""))
    for etiqueta in re.findall(r"#\w+", caption):
        patron = _NICHOS.get(normal(etiqueta[1:]))
        if not patron or re.search(patron, cuerpo):
            continue
        presentes = [normal(x) for x in re.findall(r"#\w+", caption)]
        relevo = next((r for r in _RELEVOS if normal(r) not in presentes), "") if len(presentes) <= 3 else ""
        caption = re.sub(rf"\s*{re.escape(etiqueta)}\b", f" {relevo}" if relevo else "", caption, count=1)
    return caption.strip()
