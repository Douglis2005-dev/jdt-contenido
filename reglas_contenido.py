"""Reglas de contenido que se pueden medir sin opinión (revisión de la oficina, 2026-12-21).

  - tema_del_banner: el banner debe hablar del tema que se le asignó (11 banners de diciembre hablaban de otra cosa).
  - promesas: marca.md prohíbe garantías («sin errores», «garantizado», «100 %»...).
  - cifras_inventadas: un contador o una gráfica del Reel no puede mostrar números que el guion no dice.
  - poner_tildes / tildes_en_html: corrige solas las palabras que SIEMPRE llevan tilde («Envias», «facturacion», «dia»).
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
# Prometer un resultado del negocio con fecha («Tu flujo de caja mejora hoy», «tus ventas crecen desde el primer día») o multiplicarlo.
# Las invitaciones («Mejora tu flujo de caja», «Automatiza hoy») no cuentan: el resultado va como sujeto, antes del verbo.
_METRICA = r"(?:flujo\s+de\s+caja|ventas|ingresos|ganancias|utilidades|clientes|rentabilidad|productividad|negocio|empresa)"
_RESULTADO = re.compile(
    rf"\b{_METRICA}\s+(?:\w+\s+)?(?:mejora|crece|aumenta|sube|se\s+duplica|se\s+triplica|se\s+multiplica|se\s+recupera)n?\b[^.!?|]{{0,30}}?"
    r"\b(?:hoy(?!\s+en\s+d[ií]a)|desde\s+(?:el\s+)?primer\s+(?:d[ií]a|mes)|desde\s+ya|al\s+instante|de\s+inmediato|inmediatamente|en\s+(?:\w+\s+)?(?:horas?|d[ií]as?|semanas?))\b"
    rf"|\b(?:du|tri|multi)plica(?:r|mos|s)?\s+(?:tus?|sus?|las?|los)\s+{_METRICA}\b", re.I)


def promesas(texto: str) -> list[str]:
    texto = str(texto or "")
    halladas = {re.sub(r"\s+", " ", m.group(0)).strip("* ").lower() for m in _PROMESA.finditer(texto)}
    halladas = sorted(halladas | {re.sub(r"\s+", " ", m.group(0)).lower() for m in _RESULTADO.finditer(texto.replace("*", ""))})
    return [f"promete algo que JDT no garantiza («{'», «'.join(halladas)}»): di qué hace el sistema (avisa, revisa, registra), no que todo saldrá perfecto."] if halladas else []


def textos_de(llamadas: list[dict]) -> list[str]:
    """Las frases (con espacio) que el Reel escribe en pantalla, según lo que registró el ensayo del KIT."""
    salida: list[str] = []
    def recorrer(v):
        if isinstance(v, str):
            if " " in v.strip():
                salida.append(v)
        elif isinstance(v, (list, dict)):
            for x in (v.values() if isinstance(v, dict) else v):
                recorrer(x)
    for ll in llamadas or []:
        recorrer(ll.get("args") or [])
    return salida


def promesas_en_pantalla(llamadas: list[dict]) -> list[str]:
    return list(dict.fromkeys(f"el texto «{t[:70]}» {e}" for t in textos_de(llamadas) for e in promesas(re.sub(r"100\s?%", "", t))))


# ---------------------------------------------------------------- tildes
# Solo palabras que sin tilde no existen (o casi nunca se usan en una pieza). Fuera a propósito las que cambian de sentido:
# esta/está, tu/tú, si/sí, solo, practica, publico, perdida, tramite, deposito, envio, calculo, fabrica, ordenes, que, como, cuando.
_TILDES = {normal(p): p for p in """envía envías envían día días más también jamás así aquí ahí además todavía después atrás detrás según ningún algún quizás
través demás fácil fáciles difícil difíciles rápido rápida rápidos rápidas rápidamente fácilmente automáticamente únicamente útil útiles móvil móviles
número números línea líneas página páginas teléfono teléfonos código códigos catálogo catálogos crédito créditos módulo módulos método métodos
título títulos artículo artículos vehículo vehículos máquina máquinas área áreas imágenes márgenes índice índices análisis éxito éxitos botón camión razón
gestión cuestión país países tecnología tecnologías energía compañía compañías garantía garantías categoría categorías mayoría guía guías vacío vacía vacíos vacías
automático automática automáticos automáticas electrónico electrónica electrónicos electrónicas técnico técnica técnicos técnicas
básico básica básicos básicas gráfico gráfica gráficos gráficas económico económica económicos económicas logística estadística estadísticas
último última últimos últimas único única únicos únicas próximo próxima próximos próximas mínimo mínima máximo máxima
había podría podrías debería deberías tendría tendrías tenía tenías bogotá medellín sábado miércoles
escríbenos contáctanos cuéntanos conócenos escríbeme pídenos llámanos descúbrelo agéndala agéndalo""".split()}
_PALABRA = re.compile(r"(?<![#@\w./-])[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?![\w@/-]|\.\w)")
_PREGUNTA = re.compile(r"(¿\s*)(cuant[oa]s?|donde|quien(?:es)?|cual(?:es)?)\b", re.I)
_CON_TILDE = {"cuanto": "cuánto", "cuanta": "cuánta", "cuantos": "cuántos", "cuantas": "cuántas", "donde": "dónde", "quien": "quién",
              "quienes": "quiénes", "cual": "cuál", "cuales": "cuáles"}


def _como(original: str, corregida: str) -> str:
    return corregida.upper() if original.isupper() and len(original) > 1 else corregida[0].upper() + corregida[1:] if original[0].isupper() else corregida


def poner_tildes(texto: str) -> str:
    """Pone la tilde a las palabras que siempre la llevan. No toca etiquetas (#...), usuarios (@...), enlaces ni palabras dudosas."""
    def palabra(m):
        w = m.group(0)
        if re.search(r"[áéíóúÁÉÍÓÚ]", w):
            return w
        b = w.lower()
        c = _TILDES.get(b) or (b[:-2] + "ón" if re.search(r"[a-zñ]{2}(?:ci|si|xi)on$", b) else None)
        return _como(w, c) if c else w
    texto = _PALABRA.sub(palabra, str(texto or ""))
    return _PREGUNTA.sub(lambda m: m.group(1) + _como(m.group(2), _CON_TILDE[m.group(2).lower()]), texto)


_LITERAL = re.compile(r"""(["'])((?:(?!\1)[^\\\n<>{}=;#$`])*)\1""")


def tildes_en_html(html: str) -> str:
    """Igual que poner_tildes, pero dentro del HTML de Lia: solo en frases entre comillas y en el texto de las etiquetas.
    Una palabra suelta en minúscula («telefono», «grafica») es el nombre de un icono o de un componente y no se toca."""
    def literal(m):
        dentro = m.group(2)
        frase = " " in dentro.strip() or dentro[:1].isupper()
        return m.group(1) + (poner_tildes(dentro) if frase else dentro) + m.group(1)
    def en_codigo(m):
        return m.group(1) + _LITERAL.sub(literal, m.group(2)) + m.group(3)
    html = re.sub(r"(<script\b[^>]*>)(.*?)(</script\s*>)", en_codigo, str(html or ""), flags=re.S | re.I)
    # Texto entre etiquetas, fuera de <script> y <style>.
    partes = re.split(r"(<(?:script|style)\b.*?</(?:script|style)\s*>)", html, flags=re.S | re.I)
    return "".join(x if i % 2 else re.sub(r">([^<>]+)<", lambda m: ">" + poner_tildes(m.group(1)) + "<", x) for i, x in enumerate(partes))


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
