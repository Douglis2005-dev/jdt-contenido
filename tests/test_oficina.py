"""Pruebas de la integración con la Oficina de agentes (2026-11-29)."""
import json
import unittest
from pathlib import Path

import oficina_render
import recolector

CARPETA = Path(__file__).resolve().parent.parent


class TemasSincronizadosTest(unittest.TestCase):
    def test_temas_jdt_json_igual_a_recolector(self):
        """oficina/temas_jdt.json (lo lee el worker) debe coincidir con recolector.TEMAS_JDT."""
        datos = json.loads((CARPETA / "oficina" / "temas_jdt.json").read_text(encoding="utf-8"))
        self.assertEqual([(d["slug"], d["titulo"], d["servicio"]) for d in datos], list(recolector.TEMAS_JDT),
                         "Regenera oficina/temas_jdt.json: python3 -c \"import json,recolector; ...\" (ver README)")


class ValidarPropuestaTest(unittest.TestCase):
    def base(self):
        return {"tema": {"titulo": "x"}, "banner": {"titulo": "Algo"},
                "guion": {"escenas": [{"tipo": "palabras", "voz": "a"}, {"tipo": "titular", "voz": "b"},
                                       {"tipo": "contador", "voz": "c"}, {"tipo": "cierre", "voz": "d"}]}}

    def test_valida(self):
        oficina_render.validar(self.base())

    def test_cierre_obligatorio(self):
        p = self.base(); p["guion"]["escenas"][-1]["tipo"] = "titular"
        with self.assertRaises(SystemExit):
            oficina_render.validar(p)

    def test_voz_obligatoria(self):
        p = self.base(); p["guion"]["escenas"][1]["voz"] = ""
        with self.assertRaises(SystemExit):
            oficina_render.validar(p)

    def test_slug(self):
        self.assertEqual(oficina_render.slug_limpio("Inventario en Libreta ¡ya!"), "inventario-en-libreta-ya")


if __name__ == "__main__":
    unittest.main()
