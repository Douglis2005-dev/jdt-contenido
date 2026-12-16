"""Escenas de un Reel escritas por el agente animador, ejecutadas SOLO para esa pieza.

Ya no hay plantillas: el animador lee el guion de Victoria y escribe, por cada escena, una funcion

    def esc_<nombre>(capa, d, esc, t, dur): ...

que dibuja el cuadro en el instante t (segundos desde que empieza la escena) sobre `capa` (RGBA 1080x1920,
transparente; el fondo y la marca los pone render_video.py) con `d` = ImageDraw de esa capa.

El codigo viaja dentro del guion de la propuesta ("escenas_codigo": {"<nombre>": "<codigo>"}) y se ejecuta aqui,
dentro de una caja restringida:
  - revision estatica (AST): sin import, sin atributos que empiecen por "_", sin open/exec/eval/getattr..., sin while,
    sin guardar ni leer archivos; solo funciones y constantes en el nivel superior;
  - globales de la caja: math, Image/ImageDraw/ImageFilter reducidos, la paleta y los ayudantes de dibujo de render_video;
  - cada llamada tiene un tope de tiempo (3 s) y de tamano de imagen.
No es una garantia criptografica, pero el codigo no puede importar nada, abrir archivos ni leer variables de entorno.
"""
from __future__ import annotations

import ast
import builtins
import math
import re
import signal
import types
from typing import Callable

MAX_CODIGO = 9000            # caracteres por escena
MAX_TOTAL = 45000            # caracteres de todas las escenas (el worker manda la propuesta en un cliente_payload de ~60 000)
TOPE_SEGUNDOS = 3
LADO_MAX, AREA_MAX = 2400, 6_000_000
NOMBRE = r"^[a-z][a-z0-9_]{1,40}$"

NOMBRES_PROHIBIDOS = {
    "open", "exec", "eval", "compile", "getattr", "setattr", "delattr", "hasattr", "globals", "locals", "vars", "dir",
    "input", "breakpoint", "type", "super", "object", "memoryview", "help", "exit", "quit", "print", "id", "callable",
    "classmethod", "staticmethod", "property", "bytearray", "bytes", "os", "sys", "subprocess", "importlib", "builtins",
}
ATRIBUTOS_PROHIBIDOS = {
    "open", "save", "load", "loads", "dump", "dumps", "read", "write", "readline", "readlines", "tofile", "fromarray",
    "frombytes", "frombuffer", "system", "popen", "remove", "unlink", "rmdir", "mkdir", "listdir", "environ", "getenv",
    "format", "format_map", "mro", "gi_frame", "gi_code", "cr_frame", "f_globals", "f_locals", "f_builtins", "tobytes",
}
BUILTINS_SEGUROS = {n: getattr(builtins, n) for n in (
    "abs", "min", "max", "range", "len", "int", "float", "str", "round", "sum", "enumerate", "zip", "list", "tuple",
    "dict", "set", "bool", "sorted", "reversed", "isinstance", "any", "all", "map", "filter", "pow", "divmod", "slice",
    "ValueError", "ZeroDivisionError", "IndexError", "KeyError", "TypeError", "Exception")}


def revisar(codigo: str, nombre: str) -> list[str]:
    """Errores del codigo de una escena sin ejecutarlo (lista vacia = pasa la revision)."""
    errores: list[str] = []
    if not isinstance(codigo, str) or not codigo.strip():
        return ["no trae codigo"]
    if len(codigo) > MAX_CODIGO:
        return [f"el codigo mide {len(codigo)} caracteres; el maximo es {MAX_CODIGO}. Hazlo mas corto (menos elementos o ciclos)"]
    try:
        arbol = ast.parse(codigo)
    except SyntaxError as err:
        return [f"error de sintaxis en la linea {err.lineno}: {err.msg}"]
    principal = None
    for nodo in arbol.body:
        if isinstance(nodo, ast.FunctionDef):
            if nodo.name == f"esc_{nombre}":
                principal = nodo
        elif isinstance(nodo, ast.Assign) and all(isinstance(t, ast.Name) and not t.id.startswith("_") for t in nodo.targets):
            pass
        elif isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Constant):
            pass
        else:
            errores.append(f"linea {getattr(nodo, 'lineno', '?')}: en el nivel superior solo van funciones y constantes (nada de import, clases ni codigo suelto)")
    if principal is None:
        errores.append(f"no define esc_{nombre}(capa, d, esc, t, dur)")
    elif [a.arg for a in principal.args.args] != ["capa", "d", "esc", "t", "dur"] or principal.args.vararg or principal.args.kwarg:
        errores.append(f"esc_{nombre} debe recibir exactamente (capa, d, esc, t, dur)")
    for nodo in ast.walk(arbol):
        linea = getattr(nodo, "lineno", "?")
        if isinstance(nodo, (ast.Import, ast.ImportFrom)):
            errores.append(f"linea {linea}: no se puede importar nada (ya tienes math, Image, ImageDraw, ImageFilter y los ayudantes)")
        elif isinstance(nodo, (ast.While, ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith, ast.Await, ast.ClassDef, ast.Global, ast.Nonlocal, ast.With, ast.Yield, ast.YieldFrom)):
            errores.append(f"linea {linea}: {type(nodo).__name__} no esta permitido (usa for sobre range y funciones simples)")
        elif isinstance(nodo, ast.Attribute) and (nodo.attr.startswith("_") or nodo.attr in ATRIBUTOS_PROHIBIDOS):
            errores.append(f"linea {linea}: el atributo «{nodo.attr}» no esta permitido")
        elif isinstance(nodo, ast.Name) and (nodo.id in NOMBRES_PROHIBIDOS or nodo.id.startswith("__")):
            errores.append(f"linea {linea}: el nombre «{nodo.id}» no esta permitido")
    errores += _colores_fuera_de_paleta(arbol)
    return sorted(set(errores))[:8]


# Colores de la marca (render_video.PALETA). Un color suelto (r, g, b) que no sea uno de estos rompe la identidad visual.
_COLORES_MARCA = {(250, 204, 21), (255, 255, 255), (148, 163, 184), (100, 116, 139), (234, 179, 8), (84, 102, 180), (42, 52, 96),
                  (19, 26, 58), (10, 14, 39), (13, 18, 48), (28, 37, 80), (36, 46, 96), (62, 78, 150)}


def _colores_fuera_de_paleta(arbol) -> list[str]:
    malos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Tuple) and len(nodo.elts) == 3 and all(isinstance(e, ast.Constant) and isinstance(e.value, int) and not isinstance(e.value, bool) and 0 <= e.value <= 255 for e in nodo.elts):
            rgb = tuple(e.value for e in nodo.elts)
            if rgb not in _COLORES_MARCA and max(rgb) > 40:   # (0, 0, 0) y similares se toleran como "casi negro"
                malos.append(f"linea {nodo.lineno}: el color {rgb} no es de la paleta JDT; usa AMARILLO, DORADO, BLANCO, GRIS, AZUL, SUPERFICIE, BORDE, FONDO (o con_alfa(COLOR, 0.5))")
    return malos


class _Tope(Exception):
    pass


def _ejecutar_con_tope(fn: Callable, *args):
    """Corta la escena si tarda mas de TOPE_SEGUNDOS (solo donde existe SIGALRM: Linux/macOS, hilo principal)."""
    if not hasattr(signal, "SIGALRM"):
        return fn(*args)

    def alarma(_n, _f):
        raise _Tope(f"la escena tardo mas de {TOPE_SEGUNDOS} s en dibujar un cuadro (ciclos muy largos o imagenes enormes)")
    previo = signal.signal(signal.SIGALRM, alarma)
    signal.setitimer(signal.ITIMER_REAL, TOPE_SEGUNDOS)
    try:
        return fn(*args)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previo)


def _globales(rv) -> dict:
    """Lo unico que ve el codigo de una escena."""
    Image, ImageDraw, ImageFilter = rv.Image, rv.ImageDraw, rv.ImageFilter

    def nueva(modo, tam, color=0):
        w, h = int(tam[0]), int(tam[1])
        if w < 1 or h < 1 or w > LADO_MAX or h > LADO_MAX or w * h > AREA_MAX:
            raise ValueError(f"Image.new: tamano {w}x{h} fuera de limite (maximo {LADO_MAX} por lado y {AREA_MAX} pixeles)")
        return Image.new(modo, (w, h), color)

    g = {
        "__builtins__": dict(BUILTINS_SEGUROS),
        "math": math,
        "Image": types.SimpleNamespace(new=nueva, BILINEAR=Image.BILINEAR, LANCZOS=Image.LANCZOS, BICUBIC=Image.BICUBIC,
                                       NEAREST=Image.NEAREST, AFFINE=Image.AFFINE),
        "ImageDraw": types.SimpleNamespace(Draw=ImageDraw.Draw),
        "ImageFilter": types.SimpleNamespace(GaussianBlur=ImageFilter.GaussianBlur, BoxBlur=ImageFilter.BoxBlur),
        "icono": rv._ic,
    }
    for n in ("W", "H", "FPS", "PALETA", "AMARILLO", "BLANCO", "GRIS", "GRIS_OSC", "DORADO", "AZUL", "BORDE", "FONDO", "SUPERFICIE",
              "suave", "rebote", "fuente", "ajustar", "sprite_texto", "pegar", "partir", "componer", "dibujar_titular", "texto_en_caja",
              "tarjeta", "equis", "palomita", "con_alfa", "color_de", "apoyo"):
        g[n] = getattr(rv, n)
    return g


def _envolver(nombre: str, fn: Callable) -> Callable:
    def escena(capa, d, esc, t, dur):
        try:
            return _ejecutar_con_tope(fn, capa, d, esc, t, dur)
        except _Tope as err:
            raise SystemExit(f"Escena de codigo «{nombre}»: {err}") from None
        except SystemExit:
            raise
        except Exception as err:       # noqa: BLE001 - se devuelve al animador con el motivo
            raise SystemExit(f"Escena de codigo «{nombre}» (t={t:.2f}): {type(err).__name__}: {err}") from None
    escena.__nombre_codigo__ = nombre
    return escena


def registrar(guion: dict, rv) -> list[str]:
    """Compila las escenas de codigo del guion y las deja en rv.ESCENAS / rv.TIPOS (idempotente).
    Se detiene (SystemExit) con un mensaje claro si alguna no pasa la revision. Devuelve los nombres registrados."""
    codigos = guion.get("escenas_codigo") or {}
    if not isinstance(codigos, dict):
        raise SystemExit("«escenas_codigo» debe ser un objeto {nombre: codigo}.")
    if sum(len(str(c)) for c in codigos.values()) > MAX_TOTAL:
        raise SystemExit(f"Las escenas de codigo suman mas de {MAX_TOTAL} caracteres; hazlas mas cortas.")
    ya = rv.CODIGOS_REGISTRADOS
    for nombre, codigo in codigos.items():
        if not re.match(NOMBRE, str(nombre)):
            raise SystemExit(f"Escena de codigo: el nombre «{nombre}» no es valido (snake_case de 2 a 41 letras, numeros o _).")
        if ya.get(nombre) == codigo:
            continue
        if nombre in rv.ESCENAS and nombre not in ya:
            raise SystemExit(f"Escena de codigo: el nombre «{nombre}» ya existe como escena del motor; usa un nombre propio de esta pieza.")
        errores = revisar(codigo, nombre)
        if errores:
            raise SystemExit(f"Escena de codigo «{nombre}»: " + " | ".join(errores))
        g = _globales(rv)
        try:
            exec(compile(codigo, f"<escena {nombre}>", "exec"), g)    # noqa: S102 - ya pasó la revisión estática; ver docstring
        except Exception as err:   # noqa: BLE001
            raise SystemExit(f"Escena de codigo «{nombre}»: no se pudo cargar ({type(err).__name__}: {err})") from None
        rv.ESCENAS[nombre] = _envolver(nombre, g[f"esc_{nombre}"])
        rv.TIPOS.add(nombre)
        rv.TIPOS_CODIGO.add(nombre)
        ya[nombre] = codigo
    return list(codigos)


def probar(guion: dict, rv) -> list[str]:
    """Dibuja cada escena de codigo en 3 instantes sobre una capa vacia: atrapa errores de ejecucion antes del render."""
    errores = []
    try:
        registrar(guion, rv)
    except SystemExit as err:
        return [str(err)]
    escenas = guion.get("escenas") or []
    for nombre in (guion.get("escenas_codigo") or {}):
        esc = next((e for e in escenas if e.get("tipo") == nombre), {"tipo": nombre})
        for t in (0.0, 1.4, 2.9):
            capa = rv.Image.new("RGBA", (rv.W, rv.H), (0, 0, 0, 0))
            try:
                rv.ESCENAS[nombre](capa, rv.ImageDraw.Draw(capa), dict(esc), t, 3.0)
            except SystemExit as err:
                errores.append(str(err))
                break
        else:
            if not capa.getbbox():
                errores.append(f"Escena de codigo «{nombre}»: no dibuja nada en pantalla (la capa queda vacia).")
    return errores
