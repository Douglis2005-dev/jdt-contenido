"""Pruebas de la voz local: la 'i' acentuada suelta ("í a") se dice como "i a".

Se comprueba el comportamiento de normalizar() y de limpiar_acentos_voz() con entradas
reales, sin mirar la forma interna del codigo.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import voz_local


def test_normalizar_ia_no_deja_i_acentuada_suelta():
    assert voz_local.normalizar("IA local") == "i a local."


def test_normalizar_no_toca_palabras_con_acento():
    assert voz_local.normalizar("país y también") == "país y también."


def test_limpiar_acentos_voz_hace_lo_mismo_que_normalizar():
    sincronia = pytest.importorskip("sincronia")
    assert sincronia.limpiar_acentos_voz("í a ") == "i a "
    assert sincronia.limpiar_acentos_voz("país") == "país"
