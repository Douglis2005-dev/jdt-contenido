"""Pruebas para iconos.py."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import iconos


class IconosTest(unittest.TestCase):
    def test_factura_existe_y_dibuja(self):
        """El icono 'factura' está registrado y se puede renderizar sin error."""
        self.assertIn("factura", iconos.ICONOS)
        self.assertIn("factura", iconos.NOMBRES)
        # Dibuja a 120px con color de marca
        img = iconos.icono("factura", 120, (250, 204, 21))
        self.assertEqual(img.size, (120, 120))
        self.assertEqual(img.mode, "RGBA")
        # Verifica que no está vacío (al menos un pixel no transparente)
        self.assertTrue(any(p[3] > 0 for p in img.getdata()))

    def test_todos_los_nombres_tienen_funcion(self):
        """Cada nombre en NOMBRES tiene su función en ICONOS."""
        for n in iconos.NOMBRES:
            self.assertIn(n, iconos.ICONOS, f"Falta función para {n}")


if __name__ == "__main__":
    unittest.main()
