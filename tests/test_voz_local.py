"""La voz local no debe caerse por los nombres de parámetros de Piper (falló el 2 de diciembre)."""
import unittest

import voz_local


class ConfigFalsa:
    def __init__(self, length_scale=None, noise_scale=None, noise_w_scale=None):
        self.kw = {"length_scale": length_scale, "noise_scale": noise_scale, "noise_w_scale": noise_w_scale}


class ConfiguracionTests(unittest.TestCase):
    def test_usa_el_nombre_de_la_version_vieja(self):
        c = voz_local.configuracion(ConfigFalsa, 1.08)
        self.assertEqual(c.kw["noise_w_scale"], 0.7)

    def test_con_la_version_instalada_de_piper(self):
        try:
            from piper import SynthesisConfig
        except ImportError:
            self.skipTest("piper-tts no está instalado")
        c = voz_local.configuracion(SynthesisConfig, 1.08)   # antes: TypeError por noise_w / noise_scale_w
        self.assertAlmostEqual(c.length_scale, 1.1 / 1.08)

    def test_velocidad_fuera_de_rango_se_limita(self):
        c = voz_local.configuracion(ConfigFalsa, 5)
        self.assertAlmostEqual(c.kw["length_scale"], 1.1 / 1.3)


if __name__ == "__main__":
    unittest.main()
