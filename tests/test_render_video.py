import sys
from pathlib import Path

# Añadir el directorio padre al path para importar render_video
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import render_video


def test_verificar_elemento_dom_none():
    """Verifica que _verificar_elemento_dom devuelve False para None sin lanzar excepción."""
    assert render_video._verificar_elemento_dom(None) is False


def test_verificar_elemento_dom_string():
    """Verifica que _verificar_elemento_dom devuelve False para strings."""
    assert render_video._verificar_elemento_dom("div") is False


def test_verificar_elemento_dom_int():
    """Verifica que _verificar_elemento_dom devuelve False para enteros."""
    assert render_video._verificar_elemento_dom(42) is False


def test_verificar_elemento_dom_float():
    """Verifica que _verificar_elemento_dom devuelve False para floats."""
    assert render_video._verificar_elemento_dom(3.14) is False


def test_verificar_elemento_dom_dict_sin_offsetWidth():
    """Verifica que _verificar_elemento_dom devuelve False para objetos sin offsetWidth."""
    class FakeElement:
        pass
    assert render_video._verificar_elemento_dom(FakeElement()) is False


def test_verificar_elemento_dom_con_offsetWidth():
    """Verifica que _verificar_elemento_dom devuelve True para objetos con offsetWidth."""
    class FakeDOMElement:
        offsetWidth = 100
    assert render_video._verificar_elemento_dom(FakeDOMElement()) is True
