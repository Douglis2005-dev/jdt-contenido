"""Pruebas de la memoria de aprendizaje de la oficina (aprendizaje.py)."""
import json
import unittest

import aprendizaje

AUTO = ("Revisión automática (Gemini). Banner 8.5 (creatividad 8 · claridad 9 · marca 9 · impacto 8); Instagram: sí. "
        "Buena pieza. Mejorar: Aumentar el contraste del texto secundario. Añadir un icono menos genérico.. "
        "Video 8.6 (creatividad 8 · claridad 9 · marca 9 · impacto 8 · audio 9); Instagram: sí. Sólido. "
        "Mejorar: Transición más fluida al cierre. Subtítulos dinámicos con las palabras clave.")
SOLO_BANNER = ("Revisión automática (Gemini). Banner 8.8 (creatividad 8 · claridad 9 · marca 9 · impacto 9); Instagram: sí. "
               "Muy efectiva. Mejorar: Más contraste en el subtítulo.")
SIN_VOZ = ("Revisión automática (Gemini). Video 3.0 (creatividad 4 · claridad 2 · marca 5 · impacto 3 · audio 1); Instagram: no. "
           "Errores: Falta de voz en off Ausencia total de llamado a la acción. El video es una plantilla genérica. Mejorar: Incluir voz.")


def nota(i, n, c):
    return {"id": f"2026-11-{i:02d}-0700-tema-{i}", "nota": n, "comentario": c}


class PartesTests(unittest.TestCase):
    def test_separa_banner_y_video(self):
        p = aprendizaje.partes_comentario(AUTO)
        self.assertEqual(p["banner"]["nota"], 8.5)
        self.assertEqual(p["video"]["nota"], 8.6)
        self.assertIn("contraste", p["banner"]["mejorar"])
        self.assertIn("Transición", p["video"]["mejorar"])
        self.assertNotIn("Transición", p["banner"]["mejorar"])

    def test_comentario_a_mano_va_a_general(self):
        p = aprendizaje.partes_comentario("Me gustó el gancho, pero la voz va muy rápida")
        self.assertIn("general", p)

    def test_errores(self):
        p = aprendizaje.partes_comentario(SIN_VOZ)
        self.assertIn("voz en off", p["video"]["errores"])


class AnalisisTests(unittest.TestCase):
    def test_correcciones_frecuentes_por_pieza(self):
        notas = [nota(i, 8.5, AUTO) for i in range(1, 6)]
        video = {c["tema"]: c["veces"] for c in aprendizaje.correcciones_frecuentes(notas, "video")}
        banner = {c["tema"]: c["veces"] for c in aprendizaje.correcciones_frecuentes(notas, "banner")}
        self.assertEqual(video.get("transicion"), 5)
        self.assertEqual(video.get("subtitulos"), 5)
        self.assertEqual(banner.get("contraste"), 5)
        self.assertNotIn("transicion", banner)

    def test_una_sola_vez_no_es_patron(self):
        notas = [nota(1, 8.5, AUTO), nota(2, 9, "Revisión automática. Video 9 (x); Mejorar: nada.")]
        self.assertEqual(aprendizaje.correcciones_frecuentes(notas, "banner"), [])

    def test_pieza_faltante(self):
        self.assertEqual(aprendizaje.falta_pieza(nota(1, 2.6, SOLO_BANNER)), "video")
        self.assertEqual(aprendizaje.falta_pieza(nota(2, 8.6, AUTO)), "")
        bajas = aprendizaje.errores_bajas([nota(1, 2.6, SOLO_BANNER), nota(2, 2.1, SIN_VOZ)])
        causas = " ".join(b["por_que"] for b in bajas)
        self.assertIn("faltó el video", causas)
        self.assertIn("voz en off", causas)

    def test_pieza_faltante_no_entra_al_ranking_de_temas(self):
        notas = [nota(i, 8 + i / 10, AUTO) for i in range(1, 7)] + [nota(9, 2.6, SOLO_BANNER)]
        peores = [t["nota"] for t in aprendizaje.ranking_temas(notas)["peores"]]
        self.assertNotIn(2.6, peores)


class TextosTests(unittest.TestCase):
    def setUp(self):
        self.args = dict(
            m={"disponible": True, "confiables": 0, "maduras": 27, "alcance_minimo": 30, "guardados_total": 0,
               "compartidos_total": 0, "mejores": [], "flojas": [], "avisos": ["Aviso largo " * 40] * 3},
            cal={"promedio_total": 8.4, "promedio_ultimas_5": 7.9, "tendencia": "estable", "meta": 9.0,
                 "minima_reciente": 5.9, "maxima_reciente": 9.1, "sesgo_autoevaluacion": -1.0},
            temas={"mejores": [], "peores": []}, grupos={"formato": [], "tipo": []},
            corr_v=[{"tema": "transicion", "veces": 11, "de": 20, "instruccion": "transiciones más fluidas"}],
            corr_b=[{"tema": "contraste", "veces": 15, "de": 18, "instruccion": "más contraste"}],
            bajas=[])

    def test_cada_rol_recibe_lo_suyo_y_cabe(self):
        t = aprendizaje.textos_por_rol(**self.args)
        self.assertEqual(set(t), {"investigador", "jefe", "guionista", "disenador", "revisor"})
        for rol, txt in t.items():
            self.assertLessEqual(len(txt), aprendizaje.MAX_POR_ROL, rol)
            self.assertTrue(txt.startswith("APRENDIZAJE"), rol)
        self.assertIn("transiciones", t["guionista"])
        self.assertNotIn("contraste", t["guionista"])
        self.assertIn("más contraste", t["disenador"])
        self.assertIn("POR ENCIMA", t["revisor"])
        self.assertIn("Instagram", t["investigador"])

    def test_construir_con_el_repo_real(self):
        d = aprendizaje.construir()
        json.dumps(d, ensure_ascii=False)
        self.assertIn("por_rol", d)
        self.assertGreater(d["calificados"], 0)


if __name__ == "__main__":
    unittest.main()
