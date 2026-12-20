"""Motor 3 (HyperFrames + GSAP): revisión del HTML de Lia y armado del proyecto (sin renderizar)."""
import json
import re
import sys
from pathlib import Path

import pytest

CARPETA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARPETA))
import hyperframes_render as hf  # noqa: E402

EJEMPLO = (CARPETA / "hyperframes" / "ejemplo-lia.html").read_text(encoding="utf-8")
MINIMO = """<!doctype html><html><head></head><body>
<div id="root" data-composition-id="main"><div id="a" data-escena="1">Hola</div><div data-escena="2" class="caja">Chao</div></div>
<script>const tl = gsap.timeline({ paused: true }); function f(x) { return x; }
tl.to("#a", { x: 100, duration: 1 }, JDT.escenas[0].inicio); window.__timelines["main"] = tl;</script></body></html>"""


def test_el_ejemplo_pasa_la_revision():
    assert hf.revisar(EJEMPLO, 4) == []


def test_minimo_pasa_y_function_minuscula_no_es_eval():
    assert hf.revisar(MINIMO, 2) == []


@pytest.mark.parametrize("trozo, motivo", [
    ('<script src="https://cdn.x.com/gsap.js"></script>', "internet"),
    ("<script>fetch('/x')</script>", "fetch"),
    ("<iframe></iframe>", "iframe"),
    ("<script>Math.random()</script>", "Math.random"),
    ("<script>Date.now()</script>", "relojes"),
    ("<script>setTimeout(()=>1, 9)</script>", "temporizadores"),
    ('<link rel="stylesheet" href="x.css">', "link"),
    ("<audio src='assets/a.mp3'></audio>", "audio"),
    ('<div style="color:#ff0000"></div>', "colores"),
    ('<img src="../secretos.png">', "assets/"),
])
def test_lo_prohibido_se_rechaza(trozo, motivo):
    errores = hf.revisar(MINIMO.replace("</body>", trozo + "</body>"), 2)
    assert any(motivo.lower() in e.lower() for e in errores), errores


def test_escenas_faltantes_o_de_mas():
    errores = hf.revisar(MINIMO, 3)
    assert any("falta la escena 3" in e for e in errores)
    errores = hf.revisar(MINIMO, 1)
    assert any("sobran escenas 2" in e for e in errores)


def test_linea_de_tiempo_en_pausa_y_registrada():
    errores = hf.revisar(MINIMO.replace("{ paused: true }", "").replace('window.__timelines["main"] = tl;', ""), 2)
    assert any("pausa" in e for e in errores) and any("registrar" in e for e in errores)


def test_armar_pone_tiempos_cierre_audio_y_marca():
    html = hf.armar("<!-- comentario -->\n" + MINIMO, [2.0, 3.0, 3.2], {"texto": "JDT Technologics", "subtexto": "@otro"}, "assets/audio.mp3")
    assert html.lower().startswith("<!doctype html>")
    assert re.search(r'data-escena="1"[^>]*data-start="0\.0"[^>]*data-duration="2\.0"', html)
    assert re.search(r'data-escena="2"[^>]*data-start="2\.0"[^>]*data-duration="3\.0"', html)
    assert 'class="caja clip"' in html
    assert 'data-composition-src="compositions/cierre.html" data-start="5.0" data-duration="3.2"' in html
    assert '"texto": "Hablemos de tu *proyecto*"' in html and "@otro" not in html   # el cierre es siempre el mismo
    assert 'src="assets/jdt-kit.js"' in html and "KIT.ajustarTodo()" in html
    assert html.index('assets/jdt-kit.js"') < html.index('assets/jdt-kit-2.js"')
    assert '<audio id="jdt-audio" src="assets/audio.mp3"' in html
    assert "JDT TECHNOLOGICS" in html and "window.JDT = " in html
    jdt = json.loads(re.search(r"window\.JDT = (\{.*?\});", html).group(1))
    assert jdt["duracion"] == 8.2 and jdt["cierre"] == {"inicio": 5.0, "duracion": 3.2} and len(jdt["escenas"]) == 2


def test_proyecto_trae_gsap_local_y_cierre(tmp_path):
    guion = {"escenas": [{"voz": "Uno dos tres cuatro cinco"}, {"voz": "seis siete"}, {"tipo": "cierre", "texto": "Hablemos", "voz": "x"}],
             "hyperframes": MINIMO}
    carpeta, durs = hf.proyecto(guion, tmp_path / "p", None)
    assert len(durs) == 3 and durs[-1] >= 3.2
    for f in ("gsap.min.js", "SplitText.min.js", "MorphSVGPlugin.min.js", "logo.jpeg", "Montserrat-Bold.ttf"):
        assert (carpeta / "assets" / f).exists(), f
    assert (carpeta / "compositions" / "cierre.html").exists()
    assert "https://" not in (carpeta / "index.html").read_text(encoding="utf-8")


@pytest.mark.skipif(not (hf.PLANTILLA / "node_modules" / ".bin" / "hyperframes").exists(), reason="sin npm ci en hyperframes/plantilla")
def test_lint_de_hyperframes_acepta_el_ejemplo(tmp_path):
    guion = {"escenas": [{"voz": "a" * 40}] * 4 + [{"tipo": "cierre", "texto": "Hablemos de tu proyecto", "voz": "b" * 20}], "hyperframes": EJEMPLO}
    carpeta, _ = hf.proyecto(guion, tmp_path / "p", None)
    assert hf.lint(carpeta) == []


def test_ids_con_letras_hex_no_son_colores():
    html = MINIMO.replace('<div id="a" data-escena="1">', '<div id="d2a" data-escena="1"><style>#d2a { opacity: 1 } #cafe-x{top:0}</style>') \
                 .replace("tl.to(\"#a\"", "tl.to(\"#d2a\"").replace("</script>", "document.querySelector('#bad').x=1; gsap.set(\"#d2c\", {x:1});</script>")
    assert hf.colores_fuera(html) == []
    assert hf.colores_fuera('<div style="color:#ff0000"></div>') == ["#ff0000"]
    assert hf.colores_fuera("gsap.to(el, {color: '#00ff00'})") == ["#00ff00"]


def test_raiz_que_no_va_primero_se_envuelve():
    html = MINIMO.replace('<div id="root" data-composition-id="main">', '<canvas id="fondo"></canvas><div id="root" data-composition-id="main">')
    armado = hf.armar(html, [2.0, 3.0, 3.2], {"texto": "Hablemos"}, None)
    cuerpo = armado.split("<body>", 1)[1].lstrip()
    assert cuerpo.startswith('<div id="jdt-raiz" data-composition-id="main"')
    assert armado.count('data-composition-id="main"') == 1 and 'data-jdt-raiz-de-lia="1"' in armado
    assert hf.armar(MINIMO, [2.0, 3.0, 3.2], {}, None).count("jdt-raiz") == 0          # si ya va primero, no se toca


KIT = (CARPETA / "hyperframes" / "ejemplo-kit.html").read_text(encoding="utf-8")


def test_ejemplo_con_kit_pasa_y_gsap_suelto_no():
    assert hf.revisar(KIT, 4) == []
    errores = hf.revisar(MINIMO.replace("tl.to(\"#a\"", "gsap.to(\"#a\""), 2)
    assert any("fuera de la línea de tiempo" in e for e in errores)
    assert (hf.PLANTILLA / "assets" / "jdt-kit.js").exists()


def test_kits_en_orden():
    assert hf.KITS[:5] == ["jdt-kit.js", "jdt-kit-2.js", "jdt-kit-3.js", "jdt-kit-4.js", "jdt-kit-5.js"]
    for k in hf.KITS:
        assert (hf.PLANTILLA / "assets" / k).exists()


def test_componente_del_kit_inventado_se_rechaza():
    validos = hf.componentes_kit()
    assert {"fondo", "titular", "telefono", "rejilla", "terminal", "celular"} <= validos
    malo = KIT.replace("KIT.fondo(tl)", "KIT.fondo(tl);KIT.panelWeb(tl,1,0)", 1)
    errores = hf.revisar(malo, 4)
    assert any("KIT.panelWeb no existe" in e for e in errores)
    assert not any("KIT.fondo" in e for e in errores)


def test_kit_tolera_lista_y_segundo_invertidos_en_carrusel_y_notas():
    """Lia escribió KIT.carrusel(tl, n, t, lista) como el resto del KIT y tumbó el video con «items.map is not a function»."""
    kit = (hf.PLANTILLA / "assets" / "jdt-kit.js").read_text(encoding="utf-8")
    for nombre, arg in (("carrusel", "items"), ("notas", "palabras")):
        cuerpo = kit[kit.index(f"function {nombre}("):][:700]
        assert f"!Array.isArray({arg}) && Array.isArray(t)" in cuerpo
        assert f"!Array.isArray({arg})) throw new Error" in cuerpo


def test_ejemplo_tanda4_pasa_y_usa_componentes_existentes():
    html = (CARPETA / "hyperframes" / "ejemplo-tanda4.html").read_text(encoding="utf-8")
    assert hf.revisar(html, 7) == []
    for k in ("claro", "subtitulo", "etiqueta", "cubo", "kanban", "confirmado", "flujo", "documentos", "pantallas"):
        assert k in hf.componentes_kit()


# ---- Ensayo en seco del JavaScript de Lia (2026-12-19): errores que en el render tumban la composición entera
CAIDO = """<!doctype html><html><head></head><body><div id="root" data-composition-id="main"><div data-escena="1" id="e1"></div></div>
<script>const tl=gsap.timeline({paused:true});const E=JDT.escenas;
KIT.icono("reloj",100,"#FACC15").style.top="50%".style.left="50%".style.transform="translate(-50%,-50%)";
window.__timelines["main"]=tl;</script></body></html>"""


@pytest.mark.skipif(not hf.shutil.which("node"), reason="sin Node")
def test_ensayo_atrapa_el_codigo_que_se_cae_y_dice_la_linea():
    errores = hf.ensayo(CAIDO, 1)
    assert len(errores) == 1 and "TypeError" in errores[0] and "línea 2" in errores[0] and ".style.left" in errores[0]


@pytest.mark.skipif(not hf.shutil.which("node"), reason="sin Node")
@pytest.mark.parametrize("codigo, pista", [
    ("const x = JDT.escenas[5].inicio;", "inicio"),
    ("const a = ;", "SyntaxError"),
    ("while (true) {}", "ciclo infinito"),
])
def test_ensayo_otros_fallos(codigo, pista):
    html = f'<div data-composition-id="main"><div data-escena="1"></div></div><script>{codigo}</script>'
    assert pista in " ".join(hf.ensayo(html, 2))


@pytest.mark.skipif(not hf.shutil.which("node"), reason="sin Node")
def test_ensayo_no_molesta_a_los_ejemplos_buenos():
    for ruta in sorted((CARPETA / "hyperframes").glob("ejemplo*.html")):
        h = ruta.read_text(encoding="utf-8")
        n = len(set(re.findall(r'data-escena="(\d+)"', h)))
        assert hf.ensayo(h, n) == [], ruta.name


@pytest.mark.skipif(not hf.shutil.which("node"), reason="sin Node")
def test_orbitas_tolera_lista_plana():
    kit = (hf.PLANTILLA / "assets" / "jdt-kit-3.js").read_text(encoding="utf-8")
    assert "Array.isArray(anillos)" in kit
    assert "pal.join" in kit   # sigue armando el texto de cada anillo, ahora siempre con un arreglo
