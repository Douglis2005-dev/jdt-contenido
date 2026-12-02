"""normalizar() arregla lo mecánico del guion para que no cueste vueltas de GitHub (2026-12-02)."""
import unittest

import oficina_render


def prop(escenas):
    return {"guion": {"escenas": escenas}, "banner": {"titulo": "b"}}


class NormalizarTests(unittest.TestCase):
    def test_fx_texto_pasa_a_lista_y_quita_desconocidos(self):
        p = oficina_render.normalizar(prop([{"tipo": "palabras", "fx": "Glitch"}, {"tipo": "libre", "fx": ["pulso", "humo"]}, {"tipo": "cierre"}]))
        e = p["guion"]["escenas"]
        self.assertEqual(e[0]["fx"], ["glitch"])
        self.assertEqual(e[1]["fx"], ["pulso"])

    def test_look_donde_no_vale_se_quita(self):
        p = oficina_render.normalizar(prop([{"tipo": "titular", "look": "amarillo"}, {"tipo": "palabras", "look": "rojo"}, {"tipo": "cierre"}]))
        e = p["guion"]["escenas"]
        self.assertNotIn("look", e[0])
        self.assertNotEqual(e[1].get("look"), "rojo")

    def test_completa_la_variedad_con_transiciones(self):
        esc = [{"tipo": "palabras", "voz": "a"}, {"tipo": "palabras"}, {"tipo": "libre"}, {"tipo": "palabras"}, {"tipo": "palabras"}, {"tipo": "cierre"}]
        p = oficina_render.normalizar(prop(esc))
        e = p["guion"]["escenas"]
        nuevas = sum(1 for x in e if x.get("transicion") or x.get("look", "oscuro") != "oscuro" or x.get("fx"))
        self.assertGreaterEqual(nuevas, 4)
        self.assertNotIn("transicion", e[0])           # la primera escena (el gancho) no se toca
        self.assertTrue(any(x.get("look") == "amarillo" for x in e))

    def test_no_cambia_el_original(self):
        original = prop([{"tipo": "palabras", "fx": "glitch"}, {"tipo": "cierre"}])
        oficina_render.normalizar(original)
        self.assertEqual(original["guion"]["escenas"][0]["fx"], "glitch")

    def test_errores_mecanicos_desaparecen_de_la_revision(self):
        esc = [{"tipo": "palabras", "frases": ["Uno dos", "Tres cuatro"], "voz": "x" * 70, "fx": "glitch", "look": "azul"},
               {"tipo": "titular", "texto": "Hola", "voz": "x" * 70, "look": "azul"},
               {"tipo": "palabras", "frases": ["Cinco", "Seis"], "voz": "x" * 70},
               {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "x" * 60}]
        errores = oficina_render.revisar_propuesta({**prop(esc), "slug": "prueba-normalizar", "tema": {"titulo": "t"}})
        texto = " ".join(errores)
        self.assertNotIn("'fx' es una lista", texto)
        self.assertNotIn("'look' debe ser", texto)
        self.assertNotIn("se ve igual a los anteriores", texto)

    def test_error_de_voz_dice_cuanto_recortar(self):
        esc = [{"tipo": "titular", "texto": "Hola", "voz": "x" * 200}, {"tipo": "palabras", "frases": ["a b", "c d"], "voz": "y" * 200},
               {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "z"}]
        errores = oficina_render.revisar_propuesta({**prop(esc), "slug": "prueba-voz", "tema": {"titulo": "t"}})
        voz = next(e for e in errores if e.startswith("voz:"))
        self.assertIn("Quita unos", voz)
        self.assertIn("1: 200", voz)


if __name__ == "__main__":
    unittest.main()
