"""El informe de inspeccion: mide lo que los agentes no pueden ver ni oir."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import inspeccion  # noqa: E402

SR = 16000


def voz_sintetica(f0_fn, seg=8.0, huecos=()):
    t = np.arange(0, seg, 1 / SR)
    f0 = f0_fn(t)
    y = 0.3 * np.sin(2 * np.pi * np.cumsum(f0) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t) ** 2)
    for a, b in huecos:
        y[int(a * SR):int(b * SR)] = 0
    return y.astype(np.float32)


class AudioTest(unittest.TestCase):
    def test_tono_plano_vs_natural(self):
        plano = inspeccion.metricas_audio(voz_sintetica(lambda t: 140 + 0 * t))
        natural = inspeccion.metricas_audio(voz_sintetica(lambda t: 140 + 30 * np.sin(2 * np.pi * 0.7 * t) + 12 * np.sin(2 * np.pi * 3 * t)))
        self.assertLess(plano["tono"]["variacion_st"], inspeccion.TONO_PLANO_ST)
        self.assertGreater(natural["tono"]["variacion_st"], 2.0)

    def test_pausa_larga_se_mide(self):
        m = inspeccion.metricas_audio(voz_sintetica(lambda t: 150 + 20 * np.sin(2 * np.pi * t), huecos=[(3.0, 5.0)]))
        self.assertGreater(m["pausa_mas_larga_s"], 1.8)
        self.assertEqual(m["pausas"], 1)

    def test_silencio_total(self):
        self.assertTrue(inspeccion.metricas_audio(np.zeros(SR * 3, dtype=np.float32))["silencio_total"])

    def test_se_descuenta_el_aire_inicial(self):
        m = inspeccion.metricas_audio(voz_sintetica(lambda t: 150 + 20 * np.sin(2 * np.pi * t), seg=6, huecos=[(0, 1.5)]))
        self.assertAlmostEqual(m["inicio_habla_s"], 1.5, delta=0.1)
        self.assertLess(m["habla_s"], 4.8)


class AlertasTest(unittest.TestCase):
    ESC = [{"n": 1, "tipo": "palabras", "palabras": 30, "dur_s": 4.0}, {"n": 2, "tipo": "cierre", "palabras": 4, "dur_s": 3.0}]

    def test_sin_alertas(self):
        g, a = inspeccion.alertas_de(self.ESC[1:], {"duracion_s": 10, "habla_s": 9, "palabras_por_min": 150, "tono": {"variacion_st": 3}}, 10.0, None)
        self.assertEqual((g, a), ([], []))

    def test_graves_son_solo_fallos_objetivos(self):
        self.assertTrue(inspeccion.alertas_de([], {"sin_pista": True}, 10, None)[0])
        self.assertTrue(inspeccion.alertas_de([], {"silencio_total": True}, 10, None)[0])
        g, _ = inspeccion.alertas_de([], {"duracion_s": 15, "habla_s": 14, "palabras_por_min": 150}, 10.0, None)
        self.assertIn("se corta", g[0])
        g, _ = inspeccion.alertas_de([], {"duracion_s": 10, "habla_s": 9}, 10.0, 0.2)
        self.assertIn("no esta diciendo", g[0])

    def test_avisos_de_ritmo_tono_y_escena(self):
        g, a = inspeccion.alertas_de(self.ESC, {"duracion_s": 10, "habla_s": 9, "palabras_por_min": 230, "tono": {"variacion_st": 0.8}, "pausa_mas_larga_s": 2.0}, 10.0, 0.5)
        txt = " | ".join(a)
        self.assertEqual(g, [])
        for esperado in ("muy rapida", "robotica", "silencio de 2.0", "escena 1", "50%"):
            self.assertIn(esperado, txt)

    def test_parecido_ignora_acentos_y_orden_de_mayusculas(self):
        self.assertEqual(inspeccion.parecido_palabras("La IA automatiza tu gestión", "la ia automatiza tu gestion"), 1.0)
        self.assertLess(inspeccion.parecido_palabras("uno dos tres cuatro", "otra cosa distinta"), 0.2)

    def test_textos_de_escena_recoge_listas_y_omite_formato(self):
        t = inspeccion._textos({"tipo": "palabras", "look": "amarillo", "voz": "x", "frases": ["Perdiendo dinero", "cada dia"], "extra": {"titulo": "Hola"}})
        self.assertEqual(t, ["Perdiendo dinero", "cada dia", "Hola"])

    def test_resumen_incluye_graves_y_avisos(self):
        inf = {"audio": {"duracion_s": 9, "palabras_por_min": 200, "pausas": 1, "pausa_mas_larga_s": 0.5, "tono": {"variacion_st": 1.0, "mediana_hz": 140}},
               "escenas": [{"n": 1, "tipo": "palabras", "look": "oscuro", "camara": "", "dur_s": 3, "textos": ["Hola"]}],
               "graves": ["algo grave"], "avisos": ["algo menor"]}
        r = inspeccion.resumen_texto(inf)
        self.assertIn("GRAVE: algo grave", r)
        self.assertIn("Aviso: algo menor", r)

    def test_inspeccionar_sin_mp4_no_rompe(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = Path(tmp)
            (c / "videos").mkdir()
            (c / "videos" / "x.json").write_text('{"escenas":[{"tipo":"palabras","voz":"hola mundo"}]}', encoding="utf-8")
            inf = inspeccion.inspeccionar("x", c, con_hoja=False)
            self.assertTrue(inf["graves"])
            self.assertIn("NO tiene audio", inf["resumen"])


class VozDeMasTest(unittest.TestCase):
    """2026-12-17: Chatterbox balbuceo 7 s tras «Hablemos de tu proyecto» y el informe dijo «sin alertas» (92 %)."""
    GUION = "Revisa los registros de actividad y detecta fallas antes de perder dinero. Hablemos de tu proyecto."
    OIDO = ("Beicha, el bucle de Beicha, revisa los registros de actividad y detecta fallas antes de perder dinero. "
            "Hablemos de tu proyecto. Himos campayeres. De capasso, Himos campayeres. Del acero, Himos campayeres. Alaminista, Himos.")

    def test_lo_que_sobra_cuenta(self):
        c = inspeccion.comparar_palabras(self.GUION, self.OIDO)
        self.assertEqual(c["recuerdo"], 1.0)              # antes solo se media esto: pasaba
        self.assertLess(c["precision"], 0.7)
        self.assertIn("campayeres", c["sobrantes"])
        self.assertFalse(inspeccion.voz_sana(self.GUION, self.OIDO)[0])

    def test_tolera_errores_menores_de_whisper(self):
        self.assertTrue(inspeccion.voz_sana("El bucle de reintentos frena tu operacion diaria",
                                            "el bucle de reintento frena tu operación diaria")[0])
        # lo que se le manda al TTS («jota de te») no cuenta como inventado
        self.assertTrue(inspeccion.voz_sana("Habla con JDT", "habla con jota de te", "Habla con jota de te")[0])

    def test_marca_la_escena_del_balbuceo(self):
        esc = [{"n": 1, "tipo": "pasos", "voz": "Revisa los registros de actividad y detecta fallas antes de perder dinero.", "dur_s": 5.0},
               {"n": 2, "tipo": "cierre", "voz": "Hablemos de tu proyecto.", "dur_s": 3.2}]
        oidas = [(w, 0.3 * i) for i, w in enumerate("revisa los registros de actividad y detecta fallas antes de perder dinero".split())]
        oidas += [(w, 5.2 + 0.4 * i) for i, w in enumerate("hablemos de tu proyecto himos campayeres de capasso himos campayeres del acero".split())]
        inspeccion.revisar_por_escena(esc, oidas)
        self.assertNotIn("fallo_voz", esc[0])
        self.assertIn("no estan en el texto", esc[1]["fallo_voz"])
        g, _ = inspeccion.alertas_de(esc, {"duracion_s": 10, "habla_s": 9, "palabras_por_min": 150}, 8.2, 1.0)
        self.assertIn("Escena 2", g[0])

    def test_aviso_si_no_respira_nunca(self):
        _, a = inspeccion.alertas_de([], {"duracion_s": 27, "habla_s": 26, "palabras_por_min": 150, "respiros": 0}, 27.6, None)
        self.assertTrue(any("sin ningun respiro" in x for x in a))

    def test_resumen_muestra_el_final_y_lo_incompleto(self):
        inf = {"audio": {"duracion_s": 9}, "escenas": [], "graves": [], "avisos": [],
               "transcripcion": "a " * 300 + "FINAL", "coincide_con_guion": 0.9, "sobra_en_la_voz": ["x"],
               "avisos_del_informe": ["No se pudo sacar la hoja de contacto: boom"]}
        r = inspeccion.resumen_texto(inf)
        self.assertIn("FINAL", r)
        self.assertIn("incompleto", r)
        self.assertNotIn("Sin alertas", r)


if __name__ == "__main__":
    unittest.main()
