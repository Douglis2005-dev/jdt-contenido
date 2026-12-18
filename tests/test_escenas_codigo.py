"""Escenas de codigo del animador: la caja restringida y su integracion con el render (sin plantillas)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import escenas_codigo as ec  # noqa: E402
import render_video as rv  # noqa: E402

BUENA = '''def esc_reloj_de_arena(capa, d, esc, t, dur):
    k = suave(t / 1.2)
    for i in range(5):
        y = 500 + i * 140
        d.rounded_rectangle([140, y, 140 + 800 * k * (1 - i * 0.1), y + 70], radius=30, fill=AMARILLO if i % 2 else AZUL)
    d.text((W / 2, 1500), "tiempo perdido", font=fuente(70), fill=BLANCO, anchor="mm")
'''


def guion(codigos=None, escenas=None):
    codigos = {"reloj_de_arena": BUENA} if codigos is None else codigos
    escenas = escenas or [
        {"tipo": "reloj_de_arena", "voz": "Cada hora copiando datos es una hora menos para vender."},
        {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "Hablemos."},
    ]
    return {"escenas": escenas, "escenas_codigo": codigos}


def test_escena_buena_pasa_y_dibuja():
    g = guion()
    assert ec.probar(g, rv) == []
    rv.validar(g)
    assert "reloj_de_arena" in rv.TIPOS_CODIGO


@pytest.mark.parametrize("codigo", [
    "import os\ndef esc_x(capa, d, esc, t, dur):\n    pass\n",
    "def esc_x(capa, d, esc, t, dur):\n    open('/etc/passwd').read()\n",
    "def esc_x(capa, d, esc, t, dur):\n    return ().__class__.__bases__\n",
    "def esc_x(capa, d, esc, t, dur):\n    return getattr(capa, 'save')\n",
    "def esc_x(capa, d, esc, t, dur):\n    capa.save('/tmp/a.png')\n",
    "def esc_x(capa, d, esc, t, dur):\n    return '{0.__class__}'.format(capa)\n",
    "def esc_x(capa, d, esc, t, dur):\n    while True:\n        pass\n",
    "def esc_x(capa, d, esc, t, dur):\n    exec('1')\n",
    "def esc_x(capa, d, esc, t, dur):\n    return math.__loader__\n",
    "print('suelto')\ndef esc_x(capa, d, esc, t, dur):\n    pass\n",
    "def esc_x(capa, d):\n    pass\n",
    "def esc_otro(capa, d, esc, t, dur):\n    pass\n",
    "def esc_x(capa, d, esc, t, dur)\n    pass\n",
])
def test_codigo_peligroso_o_mal_formado_se_rechaza(codigo):
    assert ec.revisar(codigo, "x"), codigo


def test_no_puede_pisar_una_plantilla_del_motor():
    g = guion({"cierre": BUENA.replace("reloj_de_arena", "cierre")}, [{"tipo": "cierre", "texto": "x", "voz": "x"}])
    with pytest.raises(SystemExit, match="ya existe"):
        ec.registrar(g, rv)


def test_error_de_ejecucion_llega_con_el_nombre_de_la_escena():
    malo = "def esc_roto(capa, d, esc, t, dur):\n    return 1 / 0\n"
    errores = ec.probar(guion({"roto": malo}, [{"tipo": "roto", "voz": "a"}, {"tipo": "cierre", "texto": "x", "voz": "b"}]), rv)
    assert errores and "roto" in errores[0] and "ZeroDivisionError" in errores[0]


def test_escena_que_no_dibuja_nada_se_avisa():
    vacio = "def esc_vacia(capa, d, esc, t, dur):\n    x = 1\n"
    errores = ec.probar(guion({"vacia": vacio}, [{"tipo": "vacia", "voz": "a"}, {"tipo": "cierre", "texto": "x", "voz": "b"}]), rv)
    assert errores and "no dibuja nada" in errores[0]


def test_imagen_enorme_se_rechaza():
    grande = "def esc_enorme(capa, d, esc, t, dur):\n    Image.new('RGBA', (90000, 90000))\n"
    errores = ec.probar(guion({"enorme": grande}, [{"tipo": "enorme", "voz": "a"}, {"tipo": "cierre", "texto": "x", "voz": "b"}]), rv)
    assert errores and "fuera de limite" in errores[0]


def test_ciclo_larguisimo_se_corta_por_tiempo(monkeypatch):
    monkeypatch.setattr(ec, "TOPE_SEGUNDOS", 1)
    lento = "def esc_lenta(capa, d, esc, t, dur):\n    for i in range(10**9):\n        x = i * 2\n"
    errores = ec.probar(guion({"lenta": lento}, [{"tipo": "lenta", "voz": "a"}, {"tipo": "cierre", "texto": "x", "voz": "b"}]), rv)
    assert errores and "tardo mas" in errores[0]


def test_cuadro_real_con_codigo(tmp_path):
    g = guion()
    rv.validar(g)
    rv.fijar_estilo(1)
    img = rv.cuadro(g, [3.0, 3.0], rv.crear_fondo(), 1.5)
    assert img.size == (rv.W, rv.H)


def test_color_fuera_de_la_paleta_se_rechaza():
    rojo = "def esc_x(capa, d, esc, t, dur):\n    d.rectangle([0, 0, 100, 100], fill=(255, 0, 0))\n"
    assert any("paleta" in e for e in ec.revisar(rojo, "x"))
    bien = "def esc_x(capa, d, esc, t, dur):\n    d.rectangle([0, 0, 100, 100], fill=con_alfa(AMARILLO, 0.5))\n"
    assert ec.revisar(bien, "x") == []


def test_limpiar_arregla_lo_mecanico_sin_tocar_lo_creativo():
    escenas = [{"tipo": "esc_alerta"}, {"tipo": "Pantalla-Final"}, {"tipo": "cubo"}, {"tipo": "cierre"}]
    codigos = {
        "esc_alerta": "def esc_alerta(capa, d, esc, t, dur):\n    pass\n",
        "Pantalla-Final": "def esc_otro_nombre(capa, d, esc, t, dur):\n    pass\n",
        "cubo": "import math\nfrom PIL import Image, ImageDraw\nimport numpy as np\ndef esc_cubo(capa, d, esc, t, dur):\n    pass\n",
    }
    nuevos = ec.limpiar(codigos, escenas)
    assert [e["tipo"] for e in escenas] == ["alerta", "pantalla_final", "cubo", "cierre"]
    assert ec.revisar(nuevos["alerta"], "alerta") == []
    assert ec.revisar(nuevos["pantalla_final"], "pantalla_final") == []
    assert "import math" not in nuevos["cubo"] and "from PIL" not in nuevos["cubo"]
    assert "numpy" in nuevos["cubo"] and ec.revisar(nuevos["cubo"], "cubo")      # un import de verdad sigue avisando


def test_logo_disponible_en_la_caja():
    codigo = "def esc_con_logo(capa, d, esc, t, dur):\n    pegar(capa, logo(240), W / 2, H / 2)\n"
    assert ec.revisar(codigo, "con_logo") == []
    assert ec.probar(guion({"con_logo": codigo}, [{"tipo": "con_logo", "voz": "a"}, {"tipo": "cierre", "texto": "x", "voz": "b"}]), rv) == []
