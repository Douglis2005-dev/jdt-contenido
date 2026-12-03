"""La voz local no debe caerse por los nombres de parámetros de Piper (falló el 2 de diciembre)."""
import unittest

import voz_local


class ConfigFalsa:
    def __init__(self, length_scale=None, noise_scale=None, noise_w_scale=None):
        self.kw = {"length_scale": length_scale, "noise_scale": noise_scale, "noise_w_scale": noise_w_scale}


class ConfiguracionTests(unittest.TestCase):
    def test_usa_el_nombre_de_la_version_vieja(self):
        c = voz_local.configuracion(ConfigFalsa, 1.08)
        # noise_w del modelo (0.8 en es_MX-claude-high); con 0.7 la voz salía más plana.
        self.assertAlmostEqual(c.kw["noise_w_scale"], voz_local.inferencia_modelo()["noise_w"])
        self.assertAlmostEqual(c.kw["noise_scale"], voz_local.inferencia_modelo()["noise_scale"])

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


class NaturalidadTests(unittest.TestCase):
    def test_valores_del_modelo(self):
        m = voz_local.inferencia_modelo()
        self.assertAlmostEqual(m["noise_scale"], 0.667)
        self.assertAlmostEqual(m["noise_w"], 0.8)

    def test_toda_frase_termina_en_signo(self):
        self.assertEqual(voz_local.normalizar("Hablemos de tu proyecto"), "Hablemos de tu proyecto.")
        self.assertEqual(voz_local.normalizar("Listo."), "Listo.")

    def test_preguntas_y_exclamaciones_con_signo_de_apertura(self):
        self.assertEqual(voz_local.puntuar("Tu IA gasta sin control?"), "¿Tu IA gasta sin control?")
        self.assertEqual(voz_local.puntuar("¿Ya lo viste?"), "¿Ya lo viste?")
        self.assertEqual(voz_local.puntuar("Hazlo hoy!"), "¡Hazlo hoy!")

    def test_una_pregunta_respira_mas_que_un_punto(self):
        self.assertGreater(voz_local.pausa_tras("¿Lo ves?"), voz_local.pausa_tras("Lo ves."))
        self.assertEqual(voz_local.pausa_tras("Lo ves."), voz_local.PAUSA)

    def test_la_cadena_de_audio_sigue_normalizando(self):
        self.assertIn("loudnorm", voz_local.FILTROS_VOZ)


if __name__ == "__main__":
    unittest.main()
