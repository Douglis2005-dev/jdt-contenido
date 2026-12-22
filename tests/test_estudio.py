"""Pruebas de JDT Estudio (películas 2D con personajes, 2026-12-22)."""
import copy
import json
import re
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import estudio
import hyperframes_render as hf
import oficina_render

CARPETA = Path(__file__).resolve().parent.parent
GUIA = (CARPETA / "hyperframes" / "ESTUDIO.md").read_text(encoding="utf-8")
DIRECCION = json.loads(re.search(r"```json\n(.*?)```", GUIA, re.S).group(1))


def guion():
    return {"escenas": [{"tipo": "hyperframes", "texto": "Llamadas", "voz": "El teléfono suena todo el día."},
                        {"tipo": "hyperframes", "texto": "Portal", "voz": "Un portal responde por ti."},
                        {"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "Hablemos de tu proyecto"}],
            "estudio": copy.deepcopy(DIRECCION)}


class DireccionTest(unittest.TestCase):
    def errores(self, cambio=None):
        g = guion()
        if cambio:
            cambio(g["estudio"]["escenas"])
        return " | ".join(estudio.revisar(estudio.normalizar(g["estudio"], g["escenas"]), g, 2))

    def test_el_ejemplo_de_la_guia_es_valido(self):
        self.assertEqual(self.errores(), "")

    def test_nombres_que_no_existen(self):
        self.assertIn("lugar «playa»", self.errores(lambda e: e[0].update(lugar="playa")))
        self.assertIn("personaje «marta»", self.errores(lambda e: e[0]["personajes"][0].update(quien="marta")))
        self.assertIn("acción «vuela»", self.errores(lambda e: e[0]["personajes"][0].update(acciones=["vuela"])))

    def test_reglas_de_la_puesta_en_escena(self):
        self.assertIn("van juntas", self.errores(lambda e: e[0]["personajes"][0].update(acciones=["entrega"])))
        self.assertIn("camina", self.errores(lambda e: e[1]["personajes"][0].update(acciones=["camina"])))
        self.assertIn("sin globos", self.errores(lambda e: e[1].update(globos=["Hola"])))
        self.assertIn("deben ser las mismas", self.errores(lambda e: e.pop()))

    def test_cifras_y_promesas(self):
        self.assertIn("cifras", self.errores(lambda e: e[1]["pantalla"].update(respuesta=["Llega en 35 minutos"])))
        self.assertIn("escena 1", self.errores(lambda e: e[0].update(titulo="Tus ventas crecen hoy")))

    def test_direccion_mal_formada_no_se_cae(self):
        for mala in ({}, {"escenas": "x"}, {"escenas": []}):
            self.assertTrue(estudio.revisar(mala, guion(), 2))

    def test_normalizar_arregla_lo_mecanico(self):
        d = {"escenas": [{"lugar": "Tienda", "hora": "manana", "personajes": [{"quien": "Vale", "acciones": "Lleva caja"}]}]}
        e = estudio.normalizar(d, [{"texto": "Llamadas"}])["escenas"][0]
        self.assertEqual((e["lugar"], e["hora"], e["titulo"]), ("tienda", "mañana", "Llamadas"))
        self.assertEqual(e["personajes"][0], {"quien": "vale", "acciones": ["lleva_caja"]})


class IntegracionTest(unittest.TestCase):
    def test_la_oficina_arma_el_html(self):
        p = oficina_render.normalizar({"tema": {"titulo": "x"}, "guion": guion()})
        self.assertIn("ESTUDIO.dirige", p["guion"]["hyperframes"])
        self.assertEqual(hf.revisar_codigo(p["guion"]), [])

    def test_solo_carga_las_caras_cuando_hay_estudio(self):
        cierre = guion()["escenas"][-1]
        con = hf.armar(estudio.html(DIRECCION), [3, 3, 3], cierre, None, guion()["escenas"][:2], [])
        self.assertTrue(all(a in con for a in estudio.ARCHIVOS))
        self.assertNotIn("KIT.ajustarTodo", con)
        sin = hf.armar('<html><head></head><body><div id="root" data-composition-id="main"></div><script></script></body></html>', [3, 3, 3], cierre, None)
        self.assertNotIn("jdt-estudio", sin)
        self.assertIn("KIT.ajustarTodo", sin)

    def test_un_texto_no_puede_cerrar_el_script(self):
        d = copy.deepcopy(DIRECCION)
        d["escenas"][0]["titulo"] = "</script><b>"
        self.assertEqual(estudio.html(d).count("</script>"), 1)

    @unittest.skipUnless(shutil.which("node"), "sin Node")
    def test_listas_iguales_a_las_del_director(self):
        a = CARPETA / "hyperframes" / "plantilla" / "assets"
        js = r"""const fs=require('fs');const P=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>0:P,set:()=>true,apply:()=>P,construct:()=>P});
globalThis.window=globalThis;globalThis.document=P;globalThis.Path2D=P;globalThis.OffscreenCanvas=P;
for(const f of process.argv.slice(1))(0,eval)(fs.readFileSync(f,'utf8'));
console.log(JSON.stringify([ESTUDIO.PERSONAJES,ESTUDIO.LUGARES,ESTUDIO.PLANOS,ESTUDIO.ACCIONES].map(x=>[...x].sort())))"""
        r = subprocess.run(["node", "-e", js, *[str(a / f) for f in estudio.ARCHIVOS]], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        self.assertEqual(json.loads(r.stdout), [sorted(x) for x in (estudio.PERSONAJES, estudio.LUGARES, estudio.PLANOS, estudio.ACCIONES)])
        for nombre in estudio.PERSONAJES + estudio.LUGARES + estudio.ACCIONES + estudio.OBJETOS:
            self.assertIn(nombre, GUIA)


class SonidoTest(unittest.TestCase):
    def test_boca_y_efectos(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            voz = Path(tmp) / "voz.wav"
            t = np.arange(44100 * 4) / 44100
            x = np.where(t < 2, .4 * np.sin(2 * np.pi * 220 * t), 0)      # dos segundos de "voz" y dos de silencio
            with wave.open(str(voz), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
                w.writeframes((x * 32767).astype("<i2").tobytes())
            v = estudio.volumen(voz)
            self.assertAlmostEqual(len(v), 120, delta=2)
            self.assertGreater(v[30], .5)
            self.assertLess(v[90], .05)
            mezcla = estudio.efectos(DIRECCION, [2, 2, 1], voz, Path(tmp) / "m.mp3")
            y = estudio._pcm(mezcla, 9000)
            self.assertGreater(float(np.abs(y[int(2.3 * 9000):int(3.8 * 9000)]).max()), .02)   # en el silencio suenan los avisos del portal


if __name__ == "__main__":
    unittest.main()
