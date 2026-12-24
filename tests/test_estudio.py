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


VOCES = ["El teléfono suena todo el día.", "Conectamos tus pedidos con tu WhatsApp.", "Tu app muestra cada pedido.", "Y tú sigues vendiendo."]
CATALOGO = estudio.CATALOGO


def guion(fichas=None):
    fichas = copy.deepcopy(DIRECCION["escenas"] if fichas is None else fichas)
    return {"escenas": [{"tipo": "hyperframes", "texto": "Llamadas", "voz": VOCES[i % 4]} for i in range(len(fichas))] +
                       [{"tipo": "cierre", "texto": "Hablemos de tu proyecto", "subtexto": "@technologicsjdt", "voz": "Hablemos de tu proyecto"}],
            "estudio": {"escenas": fichas}}


def arregla(*fichas):
    g = guion(list(fichas))
    return estudio.normalizar(g["estudio"], g["escenas"])["escenas"]


class RecetaTest(unittest.TestCase):
    def errores(self, cambio=None):
        g = guion()
        if cambio:
            cambio(g["estudio"]["escenas"])
        g["estudio"] = estudio.normalizar(g["estudio"], g["escenas"])
        return " | ".join(hf.revisar_codigo(g))

    def test_el_ejemplo_de_la_guia_es_valido_y_usa_los_tres_modos(self):
        self.assertEqual(self.errores(), "")
        self.assertEqual([(bool(e.get("personajes")), bool(e.get("kit"))) for e in DIRECCION["escenas"]], [(True, False), (False, True), (True, True), (True, False)])
        self.assertEqual(estudio.modo(DIRECCION), "ambos")

    def test_los_ejemplos_del_catalogo_sirven_tal_cual(self):
        firmas = hf.firmas_kit()
        for nombre, ficha in CATALOGO.items():
            self.assertIn(nombre, firmas)
            for gente in ([], [{"quien": "leo"}]):
                g = guion([{"titulo": "Todo en *orden*", "personajes": gente, "kit": {"componente": nombre, "datos": ficha["datos"]}}])
                g["escenas"][0]["voz"] = "Pasa de 12 a 25 y a 41 en 24 horas."
                g["estudio"] = estudio.normalizar(g["estudio"], g["escenas"])
                self.assertEqual(hf.revisar_codigo(g), [], nombre)

    def test_nombres_mal_escritos_se_arreglan_solos(self):
        e = arregla({"lugar": "Almacén", "hora": "manana", "plano": "primer plano", "personajes": [{"quien": "Valé", "acciones": "Lleva caja, explica"}]})[0]
        self.assertEqual((e["lugar"], e["hora"], e["plano"], e["titulo"]), ("bodega", "mañana", "cerca", "Llamadas"))
        self.assertEqual(e["personajes"][0], {"quien": "vale", "acciones": ["lleva_caja", "habla"]})
        self.assertEqual(arregla({"kit": "KIT.Telefono"})[0]["kit"]["componente"], "telefono")
        self.assertEqual(arregla({"kit": {"chat": {"pregunta": "¿Hay?", "respuesta": ["Sí."]}}})[0]["kit"]["datos"]["pregunta"], "¿Hay?")
        self.assertEqual(arregla({"kit": {"componente": "chat", "datos": {"pregunta": "¿Hay?", "respuesta": "Sí."}}})[0]["kit"]["datos"]["respuesta"], ["Sí."])

    def test_puesta_en_escena_se_arregla_sola(self):
        a, b, c, d = arregla({"personajes": [{"quien": "leo", "acciones": ["entrega"]}, {"quien": "dani"}]},
                             {"personajes": [{"quien": "leo", "acciones": ["entrega"]}]},
                             {"lugar": "tienda", "personajes": [{"quien": "nico", "acciones": ["camina"]}]},
                             {"personajes": ["vale", "dani"], "pantalla": {"respuesta": "Va en camino."}, "globos": ["Hola"]})
        self.assertIn("recibe", a["personajes"][1]["acciones"])
        self.assertNotEqual(a["personajes"][0].get("donde", 0), a["personajes"][1].get("donde", 1))
        self.assertEqual(b["personajes"][0]["acciones"], ["lleva_caja"])
        self.assertEqual((c["lugar"], c["plano"]), ("calle", "entero"))
        self.assertEqual((len(d["personajes"]), d["globos"], d["pantalla"]["respuesta"]), (1, [], ["Va en camino."]))

    def test_chat_con_personaje_se_ve_en_un_celular(self):
        e = arregla({"personajes": ["dani"], "kit": {"componente": "chat", "datos": CATALOGO["chat"]["datos"]}})[0]
        self.assertNotIn("kit", e)
        self.assertEqual(e["pantalla"]["pregunta"], CATALOGO["chat"]["datos"]["pregunta"])

    def test_la_ficha_del_cierre_se_quita_y_las_que_faltan_se_piden(self):
        g = guion()
        sobra = {"escenas": g["estudio"]["escenas"] + [{"titulo": "Cierre"}]}
        self.assertEqual(len(estudio.normalizar(sobra, g["escenas"])["escenas"]), 4)
        self.assertIn("una ficha por cada una", self.errores(lambda e: e.pop()))

    def test_errores_de_contenido_traen_el_arreglo(self):
        self.assertIn("no existe; usa uno de", self.errores(lambda e: e[1].update(kit={"componente": "holograma"})))
        self.assertIn('Va así: {"componente": "flujo"', self.errores(lambda e: e[1]["kit"].update(datos={})))
        self.assertIn("«telefono» le falta filas", self.errores(lambda e: e[2].update(kit="telefono")))
        self.assertIn("cifras", self.errores(lambda e: e[1].update(kit={"componente": "contador", "datos": {"hasta": 80, "sufijo": " ventas"}})))
        self.assertIn("cifras", self.errores(lambda e: e[2]["kit"]["datos"].update(app="Pedido 35")))
        self.assertIn("escena 1", self.errores(lambda e: e[0].update(titulo="Tus ventas crecen hoy")))
        self.assertIn("una sola vez", self.errores(lambda e: e[1].update(kit=e[2]["kit"])))

    def test_numerar_filas_no_es_inventar_cifras(self):
        for t in ("Cliente 02", "Factura 03 cobrada", "Pedido #014", "Una sola app", "Cobro n.º 05"):
            self.assertEqual(estudio._cifras(t), set(), t)
        for t, v in (("Pedido 35", 35), ("Ahorra 05%", 5), ("Reunión 08:00", 8), ("Subió 0,5", .5), ("Dos horas", 2), ("Cobra $450.000", 450000)):
            self.assertIn(float(v), estudio._cifras(t), t)
        self.assertNotIn("cifras", self.errores(lambda e: e[2]["kit"]["datos"].update(app="Cliente 02")))

    def test_sin_montos_inventados(self):
        for nombre, dato in (("confirmado", '"monto":""'), ("terminal", '"pruebas":0'), ("documentos", '"Enviada"')):
            h = estudio.html({"escenas": arregla({"kit": {"componente": nombre, "datos": CATALOGO[nombre]["datos"]}})})
            self.assertIn(dato, h)

    def test_receta_mal_formada_no_se_cae(self):
        for mala in ({}, {"escenas": "x"}, {"escenas": []}, [], {"escenas": [None, 3, {"personajes": 4, "kit": 7}, {"objetos": [None]}]}):
            r = estudio.normalizar(mala, guion()["escenas"])
            estudio.revisar(r, guion(), 4)
            estudio.html(r)


class IntegracionTest(unittest.TestCase):
    def test_la_oficina_arma_el_html(self):
        p = oficina_render.normalizar({"tema": {"titulo": "x"}, "guion": guion()})
        h = p["guion"]["hyperframes"]
        for x in ("ESTUDIO.dirige", "KIT.flujo(tl,2,", "KIT.telefono(tl,3,", "KIT.toca", 'KIT.transicion(tl,E[1].inicio,"iris")'):
            self.assertIn(x, h)
        self.assertEqual(hf.revisar_codigo(p["guion"]), [])

    def test_solo_carga_las_caras_cuando_hay_estudio(self):
        cierre = guion()["escenas"][-1]
        con = hf.armar(estudio.html(DIRECCION), [3] * 5, cierre, None, guion()["escenas"][:4], [])
        self.assertTrue(all(a in con for a in estudio.ARCHIVOS))
        sin = hf.armar('<html><head></head><body><div id="root" data-composition-id="main"></div><script></script></body></html>', [3, 3, 3], cierre, None)
        self.assertNotIn("jdt-estudio", sin)
        self.assertIn("KIT.ajustarTodo", sin)

    def test_un_texto_no_puede_cerrar_el_script(self):
        d = copy.deepcopy(DIRECCION)
        d["escenas"][0]["titulo"] = "</script><b>"
        d["escenas"][1]["titulo"] = "</script><b>"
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
        for nombre in estudio.PERSONAJES + estudio.LUGARES + estudio.ACCIONES + estudio.OBJETOS + estudio.CORTES + list(CATALOGO):
            self.assertIn(nombre, GUIA)


class ProduccionDetenidaTest(unittest.TestCase):
    """Lo que detuvo dos piezas la noche del 2026-12-23: el orden de los pasos contaba como cifra inventada, y un globo y un punto largos."""
    def test_el_orden_de_los_pasos_no_es_una_cifra(self):
        for t in ("Paso dos: *desarrollamos* a la medida", "Fase 3", "Paso *tres*: entregamos", "2. Diseñamos tu sistema", "Error 2: anotar a mano"):
            self.assertEqual(estudio._cifras(t), set(), t)

    def test_un_dato_de_verdad_se_sigue_revisando(self):
        for t, n in (("Ahorra 30 horas", 30), ("Ahorra dos pasos", 2), ("Paso 2: 40 % menos", 40), ("Punto 3 mil", 3), ("50 clientes", 50), ("Fase 2.5", 2.5)):
            self.assertIn(n, estudio._cifras(t), t)

    def test_si_el_titulo_inventa_una_cifra_manda_el_texto_del_guion(self):
        fichas = copy.deepcopy(DIRECCION["escenas"][:1]); fichas[0]["titulo"] = "Ahorra 45 horas"
        e = estudio.normalizar({"escenas": fichas}, guion(fichas)["escenas"])["escenas"][0]
        self.assertEqual(e["titulo"], "Llamadas")

    def test_un_globo_que_no_cabe_se_quita(self):
        ficha = {"personajes": [{"quien": "leo", "acciones": ["habla"]}], "globos": ["¿Cómo organizar estas notas confusas?", "¿Y ahora?"]}
        self.assertEqual(estudio.normalizar({"escenas": [ficha]}, [])["escenas"][0]["globos"], ["¿Y ahora?"])

    def test_punto_del_banner_se_acorta_sin_dejar_una_preposicion(self):
        c = oficina_render.acortar_punto
        self.assertEqual(c("Configura notificaciones automáticas"), "Configura notificaciones")
        self.assertEqual(c("Recibe todos tus pagos sin demoras"), "Recibe todos tus pagos")
        self.assertEqual(c("Registra cada pago"), "Registra cada pago")
        largo = "Un punto larguísimo que de ninguna manera cabe en el banner"
        self.assertEqual(c(largo), largo)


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
            receta = {"escenas": arregla({"personajes": ["vale"]}, {"personajes": ["nico"], "corte": "iris", "pantalla": {"pregunta": "¿Va?", "respuesta": ["Va en camino."]}})}
            mezcla = estudio.efectos(receta, [2, 2, 1], voz, Path(tmp) / "m.mp3")
            y = estudio._pcm(mezcla, 9000)
            self.assertGreater(float(np.abs(y[int(2.3 * 9000):int(3.8 * 9000)]).max()), .02)   # en el silencio suenan los avisos del portal


if __name__ == "__main__":
    unittest.main()
