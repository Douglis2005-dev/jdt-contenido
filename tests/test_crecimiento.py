"""Pruebas de caption.py, metricas_utiles.py y mezcla.py (cambios del 2026-11-29)."""
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import caption
import mezcla
import metricas_utiles

BUENO = (
    "¿Tu inventario vive en una libreta? 3 señales de que ya te quedó pequeña.\n"
    "Guárdalo para tu próxima revisión.\n"
    "En JDT hacemos software a medida. Hablemos de tu proyecto. @technologicsjdt\n"
    "#SoftwareAMedida #InventarioPyme #SoftwareBogota #JDTTechnologics"
)


class CaptionTest(unittest.TestCase):
    def test_caption_bueno(self):
        self.assertEqual(caption.validar(BUENO), [])

    def test_mas_de_cinco_hashtags(self):
        texto = BUENO + " #AppsMoviles #DesarrolloWeb"
        self.assertTrue(any("máximo 5" in p for p in caption.validar(texto)))

    def test_genericos_rechazados(self):
        texto = BUENO.replace("#InventarioPyme", "#TransformacionDigital")
        self.assertTrue(any("genéricos" in p for p in caption.validar(texto)))

    def test_falta_local_y_cuenta(self):
        texto = "Hola\n#SoftwareAMedida #InventarioPyme #AppsMoviles"
        problemas = " ".join(caption.validar(texto))
        self.assertIn("local", problemas)
        self.assertIn("@technologicsjdt", problemas)


def _pub(i, alcance, publicado, maduro=True, formato="Reel", gancho=None, **extra):
    return {"id": str(i), "alcance": alcance, "vistas": alcance, "publicado": publicado, "maduro": maduro,
            "formato": formato, "franja": "Mañana (6-12)", "gancho": gancho or f"gancho {i}",
            "guardados": 0, "compartidos": 0, **extra}


class MetricasUtilesTest(unittest.TestCase):
    def test_alcance_bajo_no_es_evidencia(self):
        datos = {"cuenta": {}, "publicaciones": [_pub(i, 3, f"2026-11-0{i} 10:00") for i in range(1, 6)]}
        r = metricas_utiles.analizar(datos)
        self.assertEqual(r["confiables"], 0)
        self.assertEqual(r["mejores"], [])
        self.assertTrue(any("no hay evidencia suficiente" in a for a in r["avisos"]))

    def test_separa_posible_pauta(self):
        pubs = [_pub(i, 40, f"2026-11-0{i} 10:00") for i in range(1, 6)] + [_pub(9, 400, "2026-11-09 10:00")]
        datos = {"cuenta": {"vistasPorFormato": [{"k": "AD", "pct": 50}]}, "publicaciones": pubs}
        r = metricas_utiles.analizar(datos)
        self.assertEqual([p["alcance"] for p in r["posible_pauta"]], [400])
        self.assertEqual(r["confiables"], 5)
        self.assertIn("Reel", r["grupos"]["formato"])

    def test_detecta_tandas_y_duplicados(self):
        pubs = [_pub(i, 5, "2026-11-28 17:32", gancho="mismo tema") for i in range(4)]
        r = metricas_utiles.analizar({"cuenta": {}, "publicaciones": pubs})
        self.assertEqual(r["tandas"], {"2026-11-28 17:32": 4})
        self.assertTrue(any("dos veces" in a for a in r["avisos"]))

    def test_corre_con_el_archivo_real(self):
        ruta = Path(metricas_utiles.METRICAS)
        if ruta.exists():
            r = metricas_utiles.analizar(json.loads(ruta.read_text(encoding="utf-8")))
            self.assertIn("avisos", r)


class MezclaTest(unittest.TestCase):
    def test_primero_util(self):
        self.assertEqual(mezcla.tipo_de_hoy([])["tipo"], "util")

    def test_proporcion_70_20_10(self):
        registros = []
        for _ in range(20):
            registros.append({"tipo": mezcla.tipo_de_hoy(registros)["tipo"]})
        conteo = Counter(r["tipo"] for r in registros[-10:])
        self.assertEqual(conteo["util"], 7)
        self.assertEqual(conteo["detras"], 2)
        self.assertEqual(conteo["venta"], 1)

    def test_marcar_y_ver_no_escribe(self):
        tmp = Path(tempfile.mkdtemp()) / "mezcla_estado.json"
        with mock.patch.object(mezcla, "ESTADO", tmp):
            mezcla.tipo_de_hoy()
            self.assertFalse(tmp.exists())
            mezcla.marcar("2026-11-30-0505-x", "util")
            mezcla.marcar("2026-11-30-0505-x", "detras")  # el mismo ID se reemplaza
            datos = json.loads(tmp.read_text(encoding="utf-8"))
        self.assertEqual([d["tipo"] for d in datos], ["detras"])

    def test_tipo_invalido(self):
        with self.assertRaises(SystemExit):
            mezcla.marcar("x", "meme")


if __name__ == "__main__":
    unittest.main()
