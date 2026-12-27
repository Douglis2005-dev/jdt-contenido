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
        tomas = iter([array("h", [1000] * 24000 * 9), array("h", [1000] * 24000 * 2), array("h", [1000] * 24000 * 9)])
        cb.generar = lambda texto: (next(tomas), 24000)
        original_preparar = voz_local.preparar
        voz_local.preparar = lambda texto, cruda, hz: (cruda, 0.0)
        self.addCleanup(setattr, voz_local, "preparar", original_preparar)
        muestras, _ = cb.decir("Hablemos de tu proyecto.")      # solo la 2.a toma tiene un largo normal
        self.assertEqual(len(muestras), 48000)
        cb.generar = lambda texto: (array("h", [1000] * 24000 * 9), 24000)
        with self.assertRaises(RuntimeError):
            cb.decir("Hablemos de tu proyecto.")


def frase_falsa(hz=24000, cola=1.5):
    """«mamá sopa» de mentira: vocales con tono, eses de ruido, y al final una respiración que no es del texto."""
    import numpy as np
    r = np.random.default_rng(3)
    t = lambda s: np.arange(int(s * hz)) / hz
    voz = lambda s, f1, f2: sum(np.sin(2 * np.pi * 150 * k * t(s)) * np.exp(-min(abs(150 * k - f1), abs(150 * k - f2)) / 250) for k in range(1, 25)) * .12
    silencio = lambda s: r.normal(0, 1e-4, int(s * hz))
    y = np.concatenate([silencio(.3), voz(.07, 250, 900) * .3, voz(.12, 750, 1300), voz(.07, 250, 900) * .3, voz(.14, 750, 1300),
                        r.normal(0, .03, int(.1 * hz)), voz(.12, 480, 900), silencio(.06), voz(.16, 750, 1300)])
    habla = len(y) / hz
    return np.concatenate([y, silencio(.35), r.normal(0, .012, int(cola * hz)) * np.hanning(int(cola * hz)), silencio(.2)]), habla


class LimpiezaTests(unittest.TestCase):
    def setUp(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy no está instalado")

    def test_quita_la_respiracion_del_final_sin_comerse_la_ultima_vocal(self):
        import voz_limpia
        y, habla = frase_falsa()
        limpia, partes = voz_limpia.limpiar("Mamá sopa.", y, 24000)
        self.assertTrue(partes)
        self.assertLess(len(limpia) / 24000, habla - .3 + .45)
        self.assertGreater(len(limpia) / 24000, habla - .3 - .05)

    def test_si_no_hay_voz_devuelve_el_audio_sin_tocar(self):
        import numpy as np
        import voz_limpia
        y = np.zeros(2400)
        limpia, partes = voz_limpia.limpiar("Hola.", y, 24000)
        self.assertEqual((len(limpia), partes), (2400, []))

    def test_todas_las_frases_quedan_al_mismo_volumen(self):
        import numpy as np
        from array import array
        y, _ = frase_falsa()
        fuerza = []
        for g in (.25, 1.0):
            cruda = array("h", (y * g * 32767).clip(-32767, 32767).astype(np.int16).tobytes())
            m, _ = voz_local.preparar("Mamá sopa.", cruda, 24000)
            z = np.frombuffer(m.tobytes(), dtype=np.int16) / 32768
            fuerza.append(np.sqrt((z[np.abs(z) > .01] ** 2).mean()))
        self.assertAlmostEqual(fuerza[0], fuerza[1], delta=.02)


class TomasTests(unittest.TestCase):
    def test_dos_oraciones_se_dicen_por_separado(self):
        self.assertEqual(voz_local.oraciones("¿Pierdes ventas? Tu web responde sola."), ["¿Pierdes ventas?", "Tu web responde sola."])
        self.assertEqual(voz_local.oraciones("Hablemos de tu proyecto."), ["Hablemos de tu proyecto."])
        self.assertEqual(voz_local.oraciones("Ahorra 3.5 horas al día."), ["Ahorra 3.5 horas al día."])

    def test_se_queda_con_la_mejor_toma(self):
        from array import array
        cb = voz_local.Chatterbox.__new__(voz_local.Chatterbox)
        notas = iter([(1, -1.0), (2, 0.8), (3, 0.1)])
        cb.generar = lambda texto: (array("h", [0]), 24000)
        def preparar(texto, cruda, hz):
            k, nota = next(notas)
            return array("h", [k] * 24000), nota
        for nombre, falso in (("preparar", preparar), ("revisar_frase", lambda *a: (True, ""))):
            self.addCleanup(setattr, voz_local, nombre, getattr(voz_local, nombre))
            setattr(voz_local, nombre, falso)
        muestras, _ = cb.decir("Hablemos de tu proyecto.")
        self.assertEqual(muestras[0], 2)

    def test_una_toma_mal_pronunciada_pierde_aunque_tenga_buen_ritmo(self):
        from array import array
        import inspeccion
        self.addCleanup(setattr, inspeccion, "transcribir", inspeccion.transcribir)
        self.addCleanup(setattr, voz_local, "preparar", voz_local.preparar)
        dichas = iter(["tu hoja en plaza un sistema muy estable", "reemplaza tu hoja por un sistema estable", "reemplaza tu hoja por un sistema estable"])
        inspeccion.transcribir = lambda y: (next(dichas), "")
        notas = iter([(1, 0.6), (2, 0.4), (3, 0.1)])
        def preparar(texto, cruda, hz):
            k, nota = next(notas)
            return array("h", [k] * 48000), nota
        voz_local.preparar = preparar
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            self.skipTest("sin faster-whisper no se revisa la pronunciación")
        cb = voz_local.Chatterbox.__new__(voz_local.Chatterbox)
        cb.generar = lambda texto: (array("h", [0]), 24000)
        self.assertEqual(cb.decir("Reemplaza tu hoja por un sistema estable.")[0][0], 2)

    def test_se_compara_letra_por_letra(self):
        p = voz_local.parecido_letras
        self.assertEqual(p("¡Trece años! JDT te ayuda.", "13 años, jota de te te ayuda"), 1.0)
        self.assertLess(p("el estado de cada pedido", "el estado de cara período"), 0.95)

    def test_si_ninguna_toma_es_nitida_pide_mas(self):
        from array import array
        cb = voz_local.Chatterbox.__new__(voz_local.Chatterbox)
        claras = iter([-2.0, -1.5, -1.0, -0.1, 0.0])
        veces = []
        cb.generar = lambda texto: (veces.append(texto), (array("h", [len(veces)]), 24000))[1]
        def revisar(*a):
            voz_local.REVISADA["nota"] = next(claras)
            return True, ""
        for nombre, falso in (("preparar", lambda t, c, hz: (c, 0.0)), ("revisar_frase", revisar)):
            self.addCleanup(setattr, voz_local, nombre, getattr(voz_local, nombre))
            setattr(voz_local, nombre, falso)
        self.addCleanup(voz_local.REVISADA.clear)
        self.assertEqual(cb.decir("JDT te ayuda.".replace("JDT", "jota de te"))[0][0], 4)

    def test_jdt_no_se_pega_a_la_palabra_siguiente(self):
        from array import array
        cb = voz_local.Chatterbox.__new__(voz_local.Chatterbox)
        dicho = []
        cb.decir_oracion = lambda texto, original="": (dicho.append(texto), (array("h", [0]), 24000))[1]
        cb.decir(voz_local.normalizar("JDT reemplaza tu hoja."), "JDT reemplaza tu hoja.")
        cb.decir(voz_local.normalizar("Somos JDT TECHNOLOGICS."))
        cb.decir(voz_local.normalizar("Habla con JDT."))
        self.assertEqual(dicho, ["Jota de té, reemplaza tu hoja.", "Somos Jota de té tecnolóyics.", "Habla con Jota de té."])

    def test_la_nota_prefiere_ritmo_de_locutor_y_final_que_cierra(self):
        bien = {"silabas_s": 6.6, "melodia": 10.0, "hz": voz_local.HZ_VOZ, "cierre": -2.0}
        for cambio in ({"silabas_s": 9.5}, {"melodia": 2.0}, {"hz": 230.0}, {"cierre": 4.0}):
            self.assertGreater(voz_local.calificar(bien, "Listo."), voz_local.calificar({**bien, **cambio}, "Listo."))


if __name__ == "__main__":
    unittest.main()
