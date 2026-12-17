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


class CadenaDeAudioTests(unittest.TestCase):
    def test_ffmpeg_acepta_los_filtros(self):
        """Con 'level=true' en acompressor el MP3 fallaba y la voz salía en WAV crudo, sin filtros (2026-12-17)."""
        try:
            import imageio_ffmpeg
        except ImportError:
            self.skipTest("imageio-ffmpeg no está instalado")
        import subprocess
        r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "lavfi", "-i",
                            "sine=frequency=220:duration=1", "-af", voz_local.FILTROS_VOZ, "-f", "null", "-"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])


class MotoresTests(unittest.TestCase):
    def test_sin_chatterbox_devuelve_none_para_usar_piper(self):
        import builtins
        original = builtins.__import__

        def sin_torch(nombre, *a, **k):
            if nombre.split(".")[0] in ("torch", "chatterbox"):
                raise ImportError("no instalado")
            return original(nombre, *a, **k)
        builtins.__import__ = sin_torch
        try:
            self.assertIsNone(voz_local.motor_chatterbox())
        finally:
            builtins.__import__ = original

    def test_recortar_quita_silencio_de_las_puntas(self):
        from array import array
        datos = array("h", [0] * 2000 + [5000] * 1000 + [0] * 2000)
        r = voz_local.recortar(datos, 22050)
        self.assertLess(len(r), len(datos))
        self.assertGreaterEqual(len(r), 1000)


class RevisionDeFrasesTests(unittest.TestCase):
    def test_frase_corta_que_dura_de_mas_se_rechaza(self):
        from array import array
        ok, motivo = voz_local.revisar_frase("Hablemos de tu proyecto.", "Hablemos de tu proyecto.", array("h", [1000] * 24000 * 8), 24000)
        self.assertFalse(ok)
        self.assertIn("de más", motivo)

    def test_chatterbox_reintenta_y_al_final_falla_para_usar_piper(self):
        from array import array
        import inspeccion
        original = inspeccion.transcribir
        inspeccion.transcribir = lambda y: ("hablemos de tu proyecto", "")   # Whisper simulado: la frase se oye bien
        self.addCleanup(setattr, inspeccion, "transcribir", original)
        cb = voz_local.Chatterbox.__new__(voz_local.Chatterbox)
        tomas = iter([array("h", [1000] * 24000 * 9), array("h", [1000] * 24000 * 2)])
        cb.generar = lambda texto: (next(tomas), 24000)
        muestras, _ = cb.decir("Hablemos de tu proyecto.")      # la 2.a toma tiene un largo normal
        self.assertEqual(len(muestras), 48000)
        cb.generar = lambda texto: (array("h", [1000] * 24000 * 9), 24000)
        with self.assertRaises(RuntimeError):
            cb.decir("Hablemos de tu proyecto.")


if __name__ == "__main__":
    unittest.main()
