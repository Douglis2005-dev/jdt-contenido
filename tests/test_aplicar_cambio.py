"""El script que aplica los cambios del agente desarrollador: todo o nada y solo en archivos permitidos."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "oficina"))
import aplicar_cambio  # noqa: E402


class AplicarCambioTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.raiz = Path(self.dir.name)
        (self.raiz / "iconos.py").write_text("A = 1\nB = 2\n", encoding="utf-8")

    def tearDown(self):
        self.dir.cleanup()

    def test_reemplaza_y_crea_prueba(self):
        tocados = aplicar_cambio.aplicar([
            {"archivo": "iconos.py", "buscar": "B = 2", "reemplazar": "B = 3"},
            {"archivo": "tests/test_nuevo.py", "buscar": "", "reemplazar": "def test_x():\n    assert True\n"},
        ], self.raiz)
        self.assertEqual(tocados, ["iconos.py", "tests/test_nuevo.py"])
        self.assertIn("B = 3", (self.raiz / "iconos.py").read_text())
        self.assertTrue((self.raiz / "tests/test_nuevo.py").exists())

    def test_todo_o_nada(self):
        with self.assertRaises(SystemExit) as err:
            aplicar_cambio.aplicar([
                {"archivo": "iconos.py", "buscar": "A = 1", "reemplazar": "A = 9"},
                {"archivo": "iconos.py", "buscar": "no existe", "reemplazar": "x"},
            ], self.raiz)
        self.assertIn("aparece 0 veces", str(err.exception))
        self.assertIn("A = 1", (self.raiz / "iconos.py").read_text())   # no se escribió nada

    def test_archivos_prohibidos(self):
        for archivo in (".github/workflows/oficina-render.yml", "oficina/avisar.py", "historial.json", "tests/../iconos.py"):
            with self.assertRaises(SystemExit):
                aplicar_cambio.aplicar([{"archivo": archivo, "buscar": "", "reemplazar": "x"}], self.raiz)

    def test_no_crea_scripts_nuevos_fuera_de_tests(self):
        with self.assertRaises(SystemExit):
            aplicar_cambio.aplicar([{"archivo": "render_video.py", "buscar": "", "reemplazar": "x"}], self.raiz)


if __name__ == "__main__":
    unittest.main()
