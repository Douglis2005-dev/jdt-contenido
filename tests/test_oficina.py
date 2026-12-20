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


class TodosLosErroresTest(unittest.TestCase):
    """2026-11-30: la validación devolvía un error por vez y el equipo agotaba las reparaciones."""

    def test_reporta_los_errores_de_todas_las_escenas(self):
        guion = {"escenas": [
            {"tipo": "palabras", "frases": ["Solo una"], "voz": "a"},
            {"tipo": "libre", "texto": "Titular", "elementos": [{"el": "icono", "nombre": "robot", "x": 50, "y": 20}], "voz": "b"},
            {"tipo": "dividida", "etiquetas": ["Antes", "Ahora", "Sobra"], "voz": "c"},
            {"tipo": "palabras", "frases": ["Una", "Esta frase es demasiado larga para la escena"], "voz": "d"},   # fx inválido ya lo arregla normalizar()
            {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "e"},
        ]}
        errores = [e for e in oficina_render.revisar_propuesta({"tema": {"titulo": "x"}, "guion": guion,
                                                                 "banner": {"titulo": "Algo", "puntos": ["a", "b"]}})
                   if e.startswith("guion: ")]
        for n in (1, 2, 3, 4):
            self.assertTrue(any(e.startswith(f"guion: Escena {n}") for e in errores), f"falta la escena {n}: {errores}")
        self.assertFalse(any(e.startswith("guion: Escena 5") for e in errores), errores)


class IconoBannerTest(unittest.TestCase):
    """2026-11-30: Juan pidió el icono 'factura' y la vista previa se cayó tres veces al dibujar el banner."""

    def test_icono_inexistente_es_error_del_banner(self):
        errores = oficina_render.revisar_propuesta({"tema": {"titulo": "x"}, "banner": {"titulo": "Algo", "puntos": ["a", "b"], "icono": "icono_inexistente_xyz"}})
        self.assertTrue(any(e.startswith("banner: el icono 'icono_inexistente_xyz' no existe") for e in errores), errores)

    def test_icono_valido_no_molesta(self):
        errores = oficina_render.revisar_propuesta({"tema": {"titulo": "x"}, "banner": {"titulo": "Algo", "puntos": ["a", "b"], "icono": "documento"}})
        self.assertFalse(any("icono" in e for e in errores), errores)

    def test_icono_factura_valido(self):
        """El icono 'factura' pedido por Juan debe ser válido para el banner."""
        errores = oficina_render.revisar_propuesta({"tema": {"titulo": "x"}, "banner": {"titulo": "Algo", "puntos": ["a", "b"], "icono": "factura"}})
        self.assertFalse(any("icono" in e for e in errores), errores)


def test_muestra_no_se_compara_con_los_videos_anteriores(tmp_path, monkeypatch):
    """Una muestra repite una pieza existente: antes la rechazaba la regla de 'secuencia igual a un video anterior'."""
    import json
    import oficina_render
    import render_video
    escenas = [{"tipo": t, "look": "amarillo"} for t in ("palabras", "notificaciones", "dividida", "palabras", "cierre")]
    for n in ("2026-01-01-0900-a", "2026-01-01-1000-b"):
        (tmp_path / f"{n}.json").write_text(json.dumps({"escenas": escenas}), encoding="utf-8")
    guion = {"escenas": escenas}
    ruta = tmp_path / "2026-01-01-1100-c.json"
    monkeypatch.delenv("JDT_MUESTRA", raising=False)
    try:
        render_video.revisar_repeticion(guion, ruta)
        seguia_validando = False
    except SystemExit:
        seguia_validando = True
    monkeypatch.setenv("JDT_MUESTRA", "1")
    render_video.revisar_repeticion(guion, ruta)      # con muestra no se detiene
    assert oficina_render.es_muestra({"id": "cambio-abc"}) and oficina_render.es_muestra({"slug": "muestra"})
    assert not oficina_render.es_muestra({"id": "xyz", "slug": "tema"})
    assert seguia_validando


def test_secuencia_repetida_se_detecta_en_los_10_videos_anteriores(tmp_path, monkeypatch):
    import json
    import render_video
    monkeypatch.delenv("JDT_MUESTRA", raising=False)
    iguales = [{"tipo": t, "look": "amarillo", "camara": "acerca"} for t in ("palabras", "notificaciones", "dividida", "palabras", "cierre")]
    otros = [{"tipo": t, "look": "azul", "camara": "aleja"} for t in ("terminal", "contador", "marquesina", "cierre")]
    (tmp_path / "2026-01-01-0100-viejo.json").write_text(json.dumps({"escenas": iguales}), encoding="utf-8")
    for i in range(2, 8):                                    # 6 videos distintos en medio: el igual queda a 7 de distancia
        (tmp_path / f"2026-01-01-{i:02d}00-otro{i}.json").write_text(json.dumps({"escenas": otros + [{"tipo": "libre"}]}), encoding="utf-8")
    ruta = tmp_path / "2026-01-02-0900-nuevo.json"
    try:
        render_video.revisar_repeticion({"escenas": iguales}, ruta)
    except SystemExit as e:
        assert "es la misma de 2026-01-01-0100-viejo.json" in str(e)
    else:
        raise AssertionError("no detectó la secuencia repetida a 7 videos de distancia")


class VozRespaldoSilenciosoTest(unittest.TestCase):
    """ElevenLabs que falla pasa a la voz local sin avisos; solo si fallan las dos hay error (2026-12-20)."""

    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(dir=CARPETA / "videos"))
        self.ruta = self.tmp / "prueba.json"
        self.orig = (oficina_render.voz_elevenlabs, oficina_render.correr)

    def tearDown(self):
        import shutil
        oficina_render.voz_elevenlabs, oficina_render.correr = self.orig
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _eleven_falla(self, *_):
        raise RuntimeError("HTTP Error 401: Unauthorized")

    def test_eleven_falla_en_silencio(self):
        import contextlib, io
        oficina_render.voz_elevenlabs = self._eleven_falla
        oficina_render.correr = lambda *a: None
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            r = oficina_render.poner_voz({"escenas": []}, self.ruta, True)
        self.assertEqual(r["motor"], "local")
        self.assertNotIn("ElevenLabs", err.getvalue())

    def test_fallan_las_dos(self):
        oficina_render.voz_elevenlabs = self._eleven_falla
        def local(*_):
            raise RuntimeError("piper roto")
        oficina_render.correr = local
        with self.assertRaises(RuntimeError) as c:
            oficina_render.poner_voz({"escenas": []}, self.ruta, True)
        self.assertIn("ElevenLabs falló", str(c.exception))
        self.assertIn("piper roto", str(c.exception))
