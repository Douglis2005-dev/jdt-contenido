"""JDT Estudio: la receta con la que Lia arma un Reel sin escribir código (motor 3, sobre HyperFrames).

En el guion, junto a `escenas`, va un campo "estudio" con una ficha por escena. Cada ficha usa lo que la escena necesite:
  - "personajes": Leo, Dani, Vale y Nico actúan en un lugar;
  - "kit": un componente del KIT (celular, chat, flujo, tablero...) muestra el sistema funcionando;
  - los dos: el componente arriba y un personaje abajo que lo presenta.
Este módulo arregla solo los errores mecánicos, revisa el contenido, arma el HTML, mueve las bocas con la voz y pone los sonidos.
Guía para Lia: hyperframes/ESTUDIO.md · Componentes y ejemplos: hyperframes/catalogo.json
"""
from __future__ import annotations

import difflib
import json
import re
import unicodedata
import shutil
import subprocess
from pathlib import Path

ARCHIVOS = ["jdt-estudio-caras.js", "jdt-estudio-fisica.js", "jdt-estudio-manos.js", "jdt-estudio.js", "jdt-estudio-director.js"]
# Estas listas son las mismas del director (lo comprueba tests/test_estudio.py).
GLOBO_MAX = 28                                   # letras que caben en un globo de diálogo
PERSONAJES = ["leo", "dani", "vale", "nico"]
LUGARES = ["tienda", "oficina", "bodega", "calle"]
CON_MESA = {"tienda", "oficina"}
PLANOS = ["entero", "medio", "cerca"]
CAMARAS = ["acerca", "aleja", "sigue", "fija", "tension"]
HORAS = ["mañana", "dia", "tarde", "noche"]
OBJETOS = ["telefono", "portatil", "taza", "caja", "planta"]
DONDE = ["izquierda", "centro", "derecha"]
ACCIONES = ["quieto", "habla", "saluda", "contesta", "contesta_agobio", "celular", "celular_feliz", "agobio", "celebra", "señala", "teclea",
            "empaca", "lleva_caja", "entrega", "recibe", "piensa", "idea", "pulgar", "paz", "cruza", "cafe", "camina", "enojo", "sorpresa", "presenta"]
CORTES = ["iris", "barrido", "persiana", "boton"]
CATALOGO = json.loads((Path(__file__).resolve().parent / "hyperframes" / "catalogo.json").read_text(encoding="utf-8"))
# Lo que Lia suele escribir y lo que quiso decir: se corrige solo, sin devolverle la pieza.
SINONIMOS = {"hablar": "habla", "explica": "habla", "hablando": "habla", "saludar": "saluda", "senala": "señala", "apunta": "señala", "muestra": "presenta", "presentar": "presenta",
             "llamada": "contesta", "telefono": "contesta", "llama": "contesta", "estres": "agobio", "estresado": "agobio", "agobiado": "agobio", "preocupado": "agobio", "triste": "agobio",
             "feliz": "celebra", "festeja": "celebra", "alegre": "celebra", "salta": "celebra", "escribe": "teclea", "trabaja": "teclea", "computador": "teclea", "mira_celular": "celular",
             "revisa_celular": "celular", "ok": "pulgar", "aprueba": "pulgar", "caminar": "camina", "anda": "camina", "enojado": "enojo", "furioso": "enojo", "sorprendido": "sorpresa",
             "pensar": "piensa", "duda": "piensa", "brazos_cruzados": "cruza", "espera": "quieto", "sonrie": "quieto", "toma_cafe": "cafe", "carga_caja": "lleva_caja", "empacar": "empaca",
             "local": "tienda", "negocio": "tienda", "almacen": "bodega", "inventario": "bodega", "exterior": "calle", "ciudad": "calle", "escritorio": "oficina", "casa": "oficina",
             "cerrado": "cerca", "primer_plano": "cerca", "abierto": "entero", "completo": "entero", "general": "entero", "zoom": "acerca", "acercar": "acerca", "alejar": "aleja",
             "manana": "mañana", "medio_dia": "dia", "atardecer": "tarde", "laptop": "portatil", "computadora": "portatil", "cafe_taza": "taza", "paquete": "caja", "celular_mesa": "telefono"}
FPS = 30


def _limpio(s) -> str:
    plano = "".join(c for c in unicodedata.normalize("NFD", str(s or "").strip().lower()) if not unicodedata.combining(c))
    return re.sub(r"[\s-]+", "_", plano)


def _parecido(valor, validos: list[str], defecto=None):
    """El valor válido que Lia quiso escribir (con o sin tildes): igual, sinónimo o parecido; si no hay, el de defecto."""
    v, claves = _limpio(valor), {_limpio(x): x for x in validos}
    if not v:
        return defecto
    v = v if v in claves else _limpio(SINONIMOS.get(v, v))
    cerca = [v] if v in claves else difflib.get_close_matches(v, list(claves), 1, .72)
    return claves[cerca[0]] if cerca else defecto


def _textos(e: dict) -> list[str]:
    p = e.get("pantalla") if isinstance(e.get("pantalla"), dict) else {}
    resp = p.get("respuesta")
    sueltos = [e.get("titulo"), *(e.get("globos") or []), p.get("titulo"), p.get("pregunta"), *(resp if isinstance(resp, list) else [resp]), *(p.get("pasos") or [])]
    def hojas(v):
        return [v] if isinstance(v, str) else [h for x in (v.values() if isinstance(v, dict) else v) for h in hojas(x)] if isinstance(v, (dict, list)) else []
    k = e.get("kit") if isinstance(e.get("kit"), dict) else {}
    return [str(x) for x in [*sueltos, *hojas(k.get("datos") or {}), *hojas(e.get("aviso") or {})] if x]


def _kit(k):
    """Un componente del KIT: acepta "chat", {"componente": "chat", "datos": {...}} o {"chat": {...}}."""
    if isinstance(k, list):
        k = k[0] if k else None
    if isinstance(k, str):
        k = {"componente": k}
    if not isinstance(k, dict) or not k:
        return None
    if "componente" not in k and len(k) == 1:
        (n, d), = k.items()
        k = {"componente": n, "datos": d}
    nombre = re.sub(r"^kit\.", "", str(k.get("componente") or k.get("nombre") or "").strip(), flags=re.I)
    porbaja = {n.lower(): n for n in CATALOGO}
    cerca = difflib.get_close_matches(nombre.lower(), list(porbaja), 1, .75)
    datos = k.get("datos") if isinstance(k.get("datos"), dict) else {a: b for a, b in k.items() if a not in ("componente", "nombre", "datos")}
    nombre = porbaja[cerca[0]] if cerca else nombre
    ejemplo = CATALOGO.get(nombre, {}).get("datos", {})
    datos = {a: [v] if isinstance(ejemplo.get(a), list) and isinstance(v, (str, int, float)) and v != "" else v for a, v in datos.items()}   # "Sí" -> ["Sí"]
    # Lo que no se dé y tenga un valor de muestra con cifras o marcas se cambia por uno neutro.
    return {"componente": nombre, "datos": {**CATALOGO.get(nombre, {}).get("fijo", {}), **{a: b for a, b in datos.items() if a not in ("top", "tl", "donde", "t")}}}


def _persona(p, usados: set):
    p = {"quien": p} if isinstance(p, str) else dict(p)
    p["quien"] = _parecido(p.get("quien") or p.get("nombre") or p.get("personaje"), PERSONAJES, None) or next((x for x in PERSONAJES if x not in usados), "leo")
    ac = p.pop("accion", None) or p.get("acciones") or []
    ac = re.split(r"[,>→]| y ", ac) if isinstance(ac, str) else ac
    p["acciones"] = [_parecido(a, ACCIONES, "habla") for a in ac if a][:4]
    for k, v in (("donde", DONDE), ("entra", ["izquierda", "derecha"]), ("mira", ["izquierda", "derecha"])):
        if p.get(k):
            p[k] = _parecido(p[k], v)
        if not p.get(k):
            p.pop(k, None)
    return p


def normalizar(direccion: dict, escenas: list[dict]) -> dict:
    """Deja la receta lista para dibujar. Todo lo mecánico (nombres mal escritos, lo que falta, lo que no cabe junto) se arregla aquí;
    a Lia solo se le devuelve lo que es de contenido (cifras que nadie dice, promesas, textos largos)."""
    import reglas_contenido as rc
    import sonidos_reales
    tildes = lambda v: rc.poner_tildes(v) if isinstance(v, str) else [tildes(x) for x in v] if isinstance(v, list) else {a: tildes(b) for a, b in v.items()} if isinstance(v, dict) else v
    animar = [e for e in escenas or [] if isinstance(e, dict) and e.get("tipo") != "cierre"]
    recetas = (direccion or {}).get("escenas") if isinstance(direccion, dict) else direccion
    recetas = [json.loads(json.dumps(e)) if isinstance(e, dict) else {} for e in (recetas if isinstance(recetas, list) else [])]
    if animar and len(recetas) > len(animar):
        recetas = recetas[:len(animar)]                    # casi siempre lo que sobra es el cierre, que lo pone el sistema
    salida = []
    dichos = rc.numeros_en(" ".join(str(e.get("voz", "")) for e in escenas or [] if isinstance(e, dict)))
    for i, e in enumerate(recetas):
        texto = str((animar[i] if i < len(animar) else {}).get("texto") or "")
        e["kit"] = _kit(e.get("kit"))
        gente, usados = [], set()
        for p in (e.get("personajes") if isinstance(e.get("personajes"), list) else [e["personajes"]] if e.get("personajes") else [])[:3]:
            if isinstance(p, (dict, str)):
                p = _persona(p, usados)
                if p["quien"] not in usados:
                    usados.add(p["quien"])
                    gente.append(p)
        if not gente and not e["kit"]:
            gente = [{"quien": PERSONAJES[i % 4], "acciones": ["habla"]}]
        ambos = bool(gente and e["kit"])
        if ambos and e["kit"]["componente"] == "chat":        # con un personaje, la conversación se ve en un celular grande a su lado
            d = e["kit"]["datos"]
            e["pantalla"], e["kit"], ambos = {"titulo": d.get("titulo") or "Mensajes", "pregunta": d.get("pregunta"), "respuesta": d.get("respuesta")}, None, False
        e["personajes"] = gente = gente[:2] if ambos else gente
        if gente:
            e["lugar"] = _parecido(e.get("lugar"), LUGARES, "oficina" if ambos else "tienda")
            e["plano"] = _parecido(e.get("plano"), PLANOS, "medio")
            for p in gente:
                p["acciones"] = p["acciones"] or (["presenta", "habla"] if ambos else ["habla"])
            acc = [a for p in gente for a in p["acciones"]]
            if "camina" in acc and not ambos:                 # caminar solo se ve de cuerpo entero y sin mesa
                e["plano"] = "entero"
                e["lugar"] = "calle" if e["lugar"] in CON_MESA else e["lugar"]
            if ("entrega" in acc) != ("recibe" in acc) or ambos and "entrega" in acc:
                otro = next((p for p in gente if not {"entrega", "recibe"} & set(p["acciones"])), None)
                if otro and not ambos:
                    otro["acciones"] = ["recibe", "lleva_caja"] if "entrega" in acc else ["entrega", "saluda"]
                else:
                    for p in gente:
                        p["acciones"] = ["lleva_caja" if a in ("entrega", "recibe") else a for a in p["acciones"]]
            sitios = [p.get("donde") for p in gente if p.get("donde")]
            if len(gente) > 1 and (len(set(sitios)) < len(gente)):
                for p, d in zip(gente, DONDE if len(gente) == 3 else ["izquierda", "derecha"]):
                    p["donde"] = d
        for k, v in (("camara", CAMARAS), ("hora", HORAS), ("corte", CORTES)):
            e[k] = _parecido(e.get(k), v)
            if not e[k]:
                e.pop(k)
        objs = [{**(o if isinstance(o, dict) else {}), "que": _parecido(o.get("que") if isinstance(o, dict) else o, OBJETOS)} for o in e.get("objetos") or [] if o]
        e["objetos"] = [o for o in objs if o["que"]][:3] if gente and not ambos and e["lugar"] in CON_MESA and e["plano"] != "cerca" else []
        if e.get("pantalla") is not None and (not isinstance(e["pantalla"], dict) or ambos or not gente or not any(e["pantalla"].get(k) for k in ("respuesta", "pasos", "barras"))):
            e.pop("pantalla")
        if e.get("pantalla"):
            e["personajes"], e["globos"], e["objetos"] = gente[:1], [], []
            e["personajes"][0].pop("donde", None)
            for k in ("respuesta", "pasos"):
                if isinstance(e["pantalla"].get(k), str):
                    e["pantalla"][k] = [e["pantalla"][k]]
        # Un globo que no cabe se quita (el título ya dice de qué va la escena): devolverlo costaba una vuelta completa del equipo.
        e["globos"] = [] if e["kit"] else [g for g in (e.get("globos") or []) if isinstance(g, str) and g.strip() and len(g) <= GLOBO_MAX][:6]
        e["sonido"] = sonidos_reales.limpiar_pedido(e.get("sonido"))     # lo que no se entienda se quita, sin devolverle la ficha
        if isinstance(e.get("aviso"), str):
            e["aviso"] = {"titulo": e["aviso"], "texto": ""}
        if not e["kit"] or ambos or not isinstance(e.get("aviso"), dict):
            e.pop("aviso", None)
        e["titulo"] = "" if CATALOGO.get((e["kit"] or {}).get("componente"), {}).get("es_titulo") and not gente else str(e.get("titulo") or texto)
        if len(e["titulo"].replace("*", "")) > 40 and texto and len(texto.replace("*", "")) <= 40:
            e["titulo"] = texto
        if _cifras(e["titulo"]) - dichos and texto and not _cifras(texto) - dichos:
            e["titulo"] = texto                            # el título inventó una cifra y el texto del guion no: manda el guion
        for k in ("titulo", "globos", "pantalla", "kit", "aviso"):
            if e.get(k):
                nombre = e["kit"]["componente"] if k == "kit" else None
                e[k] = tildes(e[k])
                if nombre:
                    e["kit"]["componente"] = nombre
        salida.append({k: v for k, v in e.items() if v not in (None, [], "") or k in ("titulo", "personajes", "globos")})
    return {"escenas": salida}


def modo(direccion: dict) -> str:
    """personajes, kit o ambos: qué usa el video en total."""
    es = (direccion or {}).get("escenas") or []
    gente, kit = any(e.get("personajes") for e in es), any(e.get("kit") for e in es)
    return "ambos" if gente and kit else "kit" if kit else "personajes"


def _ejemplo(nombre: str) -> str:
    return json.dumps({"componente": nombre, "datos": CATALOGO[nombre]["datos"]}, ensure_ascii=False)


_ORDEN = r"(?:pasos?|fases?|etapas?|partes?|puntos?|claves?|razon(?:es)?|razón|consejos?|opcion(?:es)?|opción|errores|error|reglas?|n[uú]mero)"


def _cifras(texto: str) -> set[float]:
    """Cifras que el espectador leería como un dato. «Cliente 02» solo numera una fila y «una app» es un artículo: no cuentan.
    Tampoco el orden de una lista («Paso dos: desarrollamos», «Fase 3», «2. Diseñamos»): eso tumbó una pieza el 2026-12-24.
    «Ahorra dos pasos» o «Paso 1: 30 % menos» sí llevan un dato y se siguen revisando."""
    import reglas_contenido as rc
    texto = re.sub(rf"(?i)\b{_ORDEN}\s+\*?(?:dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|10|[1-9])\b\*?(?![\d.,]*\d|\s*(?:%|mil\b|veces\b|h\b|min))", " ", str(texto or ""))
    texto = re.sub(r"^\s*\*?[1-9]\s*[.):·-]\*?\s+(?=\D)", "", texto)
    sin_numerar = re.sub(r"(?<=[^\W\d_]) (?:n[.º°]+ ?|# ?)?0\d{1,3}(?![\d.,:%]| ?(?:%|h\b|min|mil))", "", str(texto or ""))
    return rc.numeros_en(sin_numerar) - {1.0}


def revisar(direccion: dict, guion: dict, n: int) -> list[str]:
    """Errores de contenido de una receta ya normalizada, cada uno con su arreglo. n = escenas del guion sin el cierre."""
    import reglas_contenido as rc
    escenas = (direccion or {}).get("escenas") if isinstance(direccion, dict) else None
    if not isinstance(escenas, list) or not escenas:
        return ['el campo "estudio" debe ser {"escenas":[...]} con una ficha por escena']
    if len(escenas) != n:
        return [f"la receta trae {len(escenas)} escenas y el guion tiene {n} antes del cierre: escribe una ficha por cada una (el cierre lo pone el sistema)"]
    errores: list[str] = []
    voz = " ".join(str(e.get("voz", "")) for e in guion.get("escenas") or [] if isinstance(e, dict))
    dichos = rc.numeros_en(voz)
    import hyperframes_render
    firmas = hyperframes_render.firmas_kit()
    for i, e in enumerate(escenas, 1):
        k = e.get("kit")
        if k:
            nombre, datos = k.get("componente"), k.get("datos") or {}
            if nombre not in CATALOGO:
                errores.append(f"escena {i}: el componente «{nombre}» no existe; usa uno de: {', '.join(CATALOGO)}")
            else:
                ejemplo = CATALOGO[nombre]["datos"]                # hacen falta los datos de la llamada y las listas (un celular sin filas sale vacío)
                faltan = [p for p, v in ejemplo.items() if not datos.get(p) and (p in firmas.get(nombre, []) or isinstance(v, list) and p != "etiquetas")]
                malos = [a for a, v in datos.items() if a in CATALOGO[nombre]["datos"] and isinstance(CATALOGO[nombre]["datos"][a], list) != isinstance(v, list)]
                if faltan or malos:
                    errores.append(f"escena {i}: a «{nombre}» le {'falta' if faltan else 'llega mal'} {', '.join(faltan or malos)}. Va así: {_ejemplo(nombre)}")
                if CATALOGO[nombre].get("cifras"):
                    nums = [v for v in [datos.get("hasta"), *(datos.get("valores") or [])] if isinstance(v, (int, float))]
                    raras = [f"{v:g}" for v in nums if float(v) not in dichos]
                    if raras:
                        errores.append(f"escena {i}: «{nombre}» muestra cifras que la voz no dice ({', '.join(raras)}): usa las de la voz o cambia a un componente sin cifras")
        for g in e.get("globos") or []:
            if len(g) > GLOBO_MAX:
                errores.append(f"escena {i}: el globo «{g[:40]}» es muy largo (máx. {GLOBO_MAX} letras)")
        if len(str(e.get("titulo") or "").replace("*", "")) > 40:
            errores.append(f"escena {i}: el título pasa de 40 letras; déjalo en 2 a 5 palabras")
        for t in _textos(e):
            errores += [f"escena {i}: el texto «{t[:60]}» {x}" for x in rc.promesas(t)]
            raras = [x for x in _cifras(t) if x not in dichos]
            if raras:
                errores.append(f"escena {i}: «{t[:60]}» muestra cifras que la voz no dice ({', '.join(f'{x:g}' for x in raras)}): escribe ese texto sin números (si es el título, cambia el campo \"titulo\")")
    # Que el video cuente algo: ni todas las escenas iguales ni el protagonista haciendo siempre lo mismo.
    vistas = [(e.get("lugar"), e.get("plano"), (e.get("kit") or {}).get("componente"), tuple((e.get("personajes") or [{}])[0].get("acciones") or [])) for e in escenas]
    if n > 2 and len({v[:3] for v in vistas}) < 2:
        errores.append("todas las escenas se ven igual: cambia de lugar, de plano o de componente al menos una vez")
    if n > 2 and all(v[3] for v in vistas) and len({v[3] for v in vistas}) == 1:
        errores.append("el protagonista hace lo mismo en todas las escenas: muéstralo primero con el problema y después con la solución")
    usados = [v[2] for v in vistas if v[2]]
    for c in {c for c in usados if usados.count(c) > 1}:
        errores.append(f"el componente «{c}» sale {usados.count(c)} veces: usa cada uno una sola vez por video")
    return list(dict.fromkeys(errores))[:12]


def _llamada(nombre: str, n: int, t: str, datos: dict) -> str:
    """KIT.chat(tl, 1, E[0].inicio+.3, "pregunta", [...], {...}) a partir de los datos con nombre."""
    import hyperframes_render
    js = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    datos, args = dict(datos), []
    for p in hyperframes_render.firmas_kit().get(nombre, ["donde", "t"]):
        args.append(str(n) if p == "donde" else t if p == "t" else f"E[{n - 1}].duracion-.6" if p == "dur" else js(datos.pop(p, None) or ("" if p in ("texto", "titulo") else [])))
    if "dur" not in datos and nombre in ("globo", "rejilla"):
        datos["dur"] = 3
    return f"KIT.{nombre}(tl,{','.join(args)}{',' + js(datos) if datos else ''})"


def lineas_kit(escenas: list[dict]) -> str:
    """Las líneas de GSAP de las escenas con componentes y los cortes entre escenas."""
    out = []
    for i, e in enumerate(escenas):
        n, ini, k = i + 1, f"E[{i}].inicio", e.get("kit")
        if e.get("corte") and i:
            out.append(f'KIT.transicion(tl,{ini},"{e["corte"]}")')
        if not k:
            continue
        ficha, datos, sola = CATALOGO.get(k["componente"], {}), dict(k.get("datos") or {}), not e.get("personajes")
        titulo = json.dumps(e.get("titulo") or "", ensure_ascii=False).replace("</", "<\\/")
        if sola and (e.get("fondo") == "claro" or ficha.get("claro")):
            out.append(f"KIT.claro(tl,{n},{ini})")
            if e.get("titulo"):
                out.append(f"KIT.subtitulo(tl,{n},{ini}+.1,{titulo},{{top:250}})")
        elif sola and e.get("titulo"):
            out.append(f"KIT.titular(tl,{n},{titulo},{ini},{{top:250,tam:110}})")
        toca, queda, exito = datos.pop("toca", None), datos.pop("queda", None), datos.pop("exito", None)
        t = f"{ini}+{'.05' if i == 0 else '.25'}"
        if k["componente"] == "telefono" and isinstance(toca, int) and queda:
            out.append(f"{{const f={_llamada('telefono', n, t, datos)};const q=f.filas[{max(0, toca - 1)}]||f.filas[0];const m=KIT.toca(tl,q,{ini}+E[{i}].duracion*.35,{{llegada:.6}});"
                       f"KIT.estado(tl,q,m+.1,{json.dumps(queda, ensure_ascii=False)});{f'KIT.exito(tl,f.pantalla,m+.35,{json.dumps(exito, ensure_ascii=False)});' if exito else ''}}}")
        else:
            if sola and ficha.get("top"):
                datos["top"] = ficha["top"]                   # más abajo que de fábrica, para no pisar el título
            out.append(_llamada(k["componente"], n, t, datos))
        if e.get("aviso"):
            out.append(_llamada("notificacion", n, f"{ini}+E[{i}].duracion*.55", {**e["aviso"], "top": 1560}))
    return ";".join(out)


def _sitio(e: dict) -> str:
    """Con personaje, el componente se encoge y se corre para caber justo entre el título y la cabeza de quien lo presenta."""
    if not (e.get("kit") and e.get("personajes")):
        return ""
    ficha = CATALOGO.get(e["kit"]["componente"], {})
    x0, y0, x1, y1 = ficha.get("zona") or [60, 520, 1020, 1500]
    k = min(1, 720 / (y1 - y0), 980 / (x1 - x0))
    dx, dy = round(540 - k * (x0 + x1) / 2), round(705 - k * (y0 + y1) / 2)
    corte = f";-webkit-mask-image:linear-gradient(#000 {(y1 - 110) / 19.2:.1f}%,transparent {y1 / 19.2:.1f}%)" if ficha.get("corta") and not (e["kit"].get("datos") or {}).get("exito") else ""
    return f' data-marco="{dx},{dy},{k:.3f}" style="transform:translate({dx}px,{dy}px) scale({k:.3f});transform-origin:0 0{corte}"'


def html(direccion: dict) -> str:
    """El documento HyperFrames de la receta: el lienzo de los personajes y, encima, los componentes del KIT de cada escena."""
    es = direccion["escenas"]
    datos = json.dumps(direccion, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    fondo = "KIT.fondo(tl);" if any(e.get("kit") and not e.get("personajes") for e in es) else ""
    return ('<!doctype html><html lang="es"><head><style>body{margin:0;background:#0A0E27}#root{position:relative;width:1080px;height:1920px;font-family:Montserrat}'
            '#jdt-pelicula{position:absolute;left:0;top:0;width:1080px;height:1920px}'
            '</style></head><body>'
            '<div id="root" data-composition-id="main"><canvas id="jdt-pelicula" width="1080" height="1920"></canvas>'
            + "".join(f'<div data-escena="{i}"{_sitio(e)}></div>' for i, e in enumerate(es, 1)) +
            f'</div><script>const E=JDT.escenas;const dibuja=ESTUDIO.dirige({datos},E,JDT.volumen);const reloj={{t:0}};const tl=gsap.timeline({{paused:true}});{fondo}'
            'tl.to(reloj,{t:JDT.duracion,duration:JDT.duracion,ease:"none",onUpdate(){dibuja(reloj.t)}},0);'
            f'{lineas_kit(es)};dibuja(0);'
            'document.fonts.load("900 40px Montserrat").then(()=>dibuja(reloj.t));window.__timelines["main"]=tl;</script></body></html>')


def _pcm(audio: Path, hz: int):
    import numpy as np
    ff = shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()
    r = subprocess.run([ff, "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(hz), "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype("float32") / 32768


def volumen(voz: Path | None) -> list[float]:
    """Volumen de la voz a 30 por segundo (0 a 1): con eso abren y cierran la boca los personajes."""
    if not voz or not Path(voz).exists():
        return []
    import numpy as np
    x = _pcm(voz, 9000)
    c = x[: len(x) // 300 * 300].reshape(-1, 300)
    v = np.sqrt((c ** 2).mean(1))
    tope = float(np.percentile(v, 93)) or 1.0
    v = np.clip((v / tope - .12) / .88, 0, 1)
    v = np.convolve(v, [.2, .6, .2], "same")
    return [round(float(a), 2) for a in v]


def efectos(direccion: dict, durs: list[float], audio: Path, salida: Path) -> Path:
    """Mezcla sobre el audio los sonidos de lo que se ve: teléfono, globos, respuestas de la pantalla y cortes."""
    import numpy as np
    R = 44100
    o = np.zeros(int((sum(durs) + .1) * R), "float32")
    seg = lambda d: np.arange(int(d * R)) / R
    def pon(t, x, g):
        i = int(max(t, 0) * R)
        x = x[:max(0, len(o) - i)]
        o[i:i + len(x)] += (x * g).astype("float32")
    caida = lambda k, a, d: np.minimum(k / a, 1) * np.exp(-k / d)
    def timbre(d):
        k = seg(d)
        x = sum(a * np.sin(2 * np.pi * f * k) for f, a in ((1180, 1), (1590, .8), (2370, .45), (3150, .25)))
        am = np.convolve(.5 + .5 * np.sign(np.sin(2 * np.pi * 22 * k)), np.ones(300) / 300, "same")
        return x * am * np.minimum(1, np.minimum(k / .01, (d - k) / .06)) / 2.5
    def pop(f):
        k = seg(.12)
        return np.sin(2 * np.pi * (f * k + 1500 * k * k)) * caida(k, .002, .035)
    def nota(f, d=.5):
        k = seg(d * 2)
        return (np.sin(2 * np.pi * f * k) + .35 * np.sin(4 * np.pi * f * k)) * caida(k, .003, d * .4)
    def aire(d=.45):
        k = seg(d)
        return np.convolve(np.random.default_rng(3).normal(size=len(k)), np.ones(14) / 14, "same") * np.sin(np.pi * k / d) ** 2
    t0 = 0.0
    for i, (e, d) in enumerate(zip(direccion["escenas"], durs)):
        if i and e.get("corte"):
            pon(t0 - .24, aire(), .45)
        if any(isinstance(x, dict) and x.get("que") == "telefono" and x.get("suena") for x in e.get("objetos") or []):
            t = 0.0
            while t < d - .3:
                pon(t0 + t, timbre(min(1.15, d - t)), .14 if t == 0 else .07)
                t += 1.9
        gl = (e.get("globos") or [])[:6]
        for j in range(len(gl)):
            pon(t0 + .25 + j * (d - 1.1) / len(gl), pop(480 + j * 35), .24)
        if e.get("kit"):
            pon(t0 + .3, pop(560), .2)
        p = e.get("pantalla")
        if p:
            a = .45
            if p.get("pregunta"):
                pon(t0 + a, pop(700), .22)
                a += .5
            if p.get("respuesta"):
                a += .5 if p.get("pregunta") else 0
                pon(t0 + a, nota(880), .13)
                pon(t0 + a + .1, nota(1318), .13)
        t0 += d
    crudo = salida.with_suffix(".sfx.raw")
    (np.clip(o, -1, 1) * 32767).astype("<i2").tofile(crudo)
    ff = shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-v", "error", "-i", str(audio), "-f", "s16le", "-ar", str(R), "-ac", "1", "-i", str(crudo), "-filter_complex",
                    "[1]aformat=channel_layouts=stereo[s];[0]aformat=channel_layouts=stereo:sample_rates=44100[m];[m][s]amix=2:duration=first:normalize=0,alimiter=limit=0.95",
                    "-b:a", "192k", str(salida)], check=True)
    crudo.unlink(missing_ok=True)
    return salida
