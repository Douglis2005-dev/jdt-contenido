"""Controles nacidos de fallos reales de diciembre de 2026: componentes que no aparecen, escenas vacías, textos encimados,
cifras inventadas, banners fuera de tema, promesas y hashtags que no vienen al caso."""
import json
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

CARPETA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARPETA))
import hyperframes_render as hf  # noqa: E402
import reglas_contenido as rc  # noqa: E402

con_node = pytest.mark.skipif(not shutil.which("node"), reason="necesita Node")


def html(js: str) -> str:
    return f"<html><body><script>const tl=gsap.timeline({{paused:true}});const E=JDT.escenas;{js}</script></body></html>"


@con_node
@pytest.mark.parametrize("js, nombre", [
    ('KIT.terminal(tl,2,"crea la app",["a","b"],{pruebas:12});', "terminal"),                  # 20 y 21 de diciembre
    ('KIT.pildora(tl,2,"Software *JDT*",E[1].inicio+1.1,{top:1360});', "pildora"),             # 18 de diciembre
    ("KIT.anillo(tl,2);", "anillo"),
    ("KIT.anillo(tl,2,{etiqueta:'x'});", "anillo"),
])
def test_componente_sin_segundo_de_entrada_se_rechaza(js, nombre):
    errores = hf.ensayo(html(js), 3)
    assert len(errores) == 1 and f"KIT.{nombre} no trae su segundo" in errores[0]


@con_node
def test_segundos_calculados_y_orden_tolerado_pasan():
    js = """const f=KIT.telefono(tl,1,E[0].inicio,{filas:[["A","B"]]});const toque=KIT.toca(tl,f.filas[0],E[0].inicio+1);
    KIT.estado(tl,f.filas[0],toque+.2,"Pagado");KIT.exito(tl,f.pantalla,toque+.6,"Listo");
    KIT.carrusel(tl,2,E[1].inicio,[["Pagos","moneda"]]);KIT.notas(tl,3,["a"],E[2].inicio,2);KIT.transicion(tl,E[1].inicio,"iris");"""
    assert hf.ensayo(html(js), 3) == []


@con_node
def test_undefined_en_pantalla():
    """21 de diciembre: el dueño rechazó dos Reels porque decían «undefined» (E[2].texto no existía)."""
    guion = {"escenas": [{"voz": "Hola", "texto": "Tus *facturas*"}, {"voz": "Sin texto en pantalla"}, {"tipo": "cierre", "voz": "Hablemos"}]}
    assert hf.ensayo(html("KIT.titular(tl,1,E[0].texto,E[0].inicio);"), 2, guion) == []
    for js in ("KIT.titular(tl,2,E[1].texto,E[1].inicio);", "KIT.titular(tl,1,E[0].titulo,E[0].inicio);",
               "KIT.titular(tl,1,`Hoy ${E[0].nada}`,E[0].inicio);", "KIT.telefono(tl,1,0,{app:E[0].app});", "KIT.frase(tl,1,E[0].inicio+.2);"):
        assert "dato que no existe" in " ".join(hf.ensayo(html(js), 2, guion)), js
    armado = hf.armar(html("") .replace("<body>", '<body><div data-composition-id="main"></div>'), [2.0, 2.0, 3.2], {}, None,
                      [{"texto": "A</script>B", "voz": "x"}, {}])
    assert '"texto": "A<\\/script>B"' in armado


@con_node
def test_segundo_pegado_como_texto():
    assert "no trae su segundo" in hf.ensayo(html('KIT.anillo(tl,1,E[0].inicio+".3",{});'), 2)[0]


@con_node
def test_gancho_que_entra_tarde():
    assert "gancho llega tarde" in hf.ensayo(html('KIT.titular(tl,1,"Hola",0);KIT.anillo(tl,1,E[0].inicio+1.5,{});'), 2)[0]
    assert hf.ensayo(html('KIT.anillo(tl,1,E[0].inicio+.2,{});'), 2) == []


@con_node
def test_cifras_que_el_guion_no_dice():
    js = 'KIT.contador(tl,1,E[0].inicio,10000,{sufijo:"$"});'
    guion = lambda voz: {"escenas": [{"voz": voz}, {"tipo": "cierre", "voz": "Hablemos"}]}
    assert "cifras que el guion no dice" in hf.ensayo(html(js), 1, guion("La factura explota"))[0]
    for voz in ("Son 10.000 pesos", "Son diez mil pesos", "Son 10000 pesos"):
        assert hf.ensayo(html(js), 1, guion(voz)) == []


@pytest.mark.parametrize("base, vacias", [
    ("2026-12-21-0639-controla-costos-software", {4}), ("2026-12-20-1914-bloquear-trafico-ia", {1}),
    ("2026-12-20-1130-software-generico-ia-pyme", {1}), ("2026-12-19-0028-seo-para-paginas", set()),
])
def test_detector_de_escenas_vacias_con_videos_reales(base, vacias, tmp_path):
    import subprocess
    mp4, guion = CARPETA / "videos" / f"{base}.mp4", CARPETA / "videos" / f"{base}.json"
    if not mp4.exists():
        pytest.skip("sin el video")
    t, halladas = 0.0, set()
    for i, e in enumerate(json.loads(guion.read_text(encoding="utf-8"))["escenas"][:-1], 1):
        lleno = 0.0
        for q in hf.MOMENTOS_ESCENA:
            png = tmp_path / "c.png"
            subprocess.run([hf._ffmpeg(), "-v", "error", "-y", "-ss", f"{t + e['duracion'] * q:.2f}", "-i", str(mp4), "-frames:v", "1", str(png)], check=True)
            lleno = max(lleno, hf.contenido_bajo_titular(Image.open(png)))
        t += e["duracion"]
        if lleno < hf.CONTENIDO_MINIMO:
            halladas.add(i)
    assert vacias <= halladas if vacias else not halladas


def test_un_fondo_claro_vacio_no_cuenta_como_contenido():
    im = Image.new("RGB", (1080, 1920), "#FACC15")
    assert hf.contenido_bajo_titular(im) == 0
    d = ImageDraw.Draw(im)
    for k in range(6):
        d.rounded_rectangle([120, 700 + k * 150, 960, 810 + k * 150], 20, fill="#0A0E27")
    assert hf.contenido_bajo_titular(im) > hf.CONTENIDO_MINIMO


def test_banner_fuera_de_tema():
    tema = {"titulo": "El inventario vive en una libreta, no en la nube"}
    malo = {"titulo": "Controla tus *costos* y llamadas de API", "puntos": ["Monitorea el consumo diario"]}
    bueno = {"titulo": "Controla tu *inventario* sin depender de la memoria", "puntos": ["Registra entradas"]}
    assert "otro tema" in rc.tema_del_banner(malo, "Reduce costos", tema)[0]
    assert rc.tema_del_banner(bueno, "", tema) == [] and rc.tema_del_banner(malo, "", {}) == []
    assert rc.tema_del_banner({"titulo": "Facturación sin líos", "puntos": []}, "", {"titulo": "Facturas que alguien transcribe"}) == []


def test_promesas():
    for t in ("Operación sin *errores* desde hoy", "Cero errores", "Totalmente libre de errores", "Soberanía garantizada", "100% escalable"):
        assert rc.promesas(t), t
    for t in ("Te avisa cuando hay un error", "¿Tus errores se repiten?", "Sin copiar y pegar"):
        assert rc.promesas(t) == [], t


def test_hashtags_de_nicho_solo_si_vienen_al_caso():
    c = "Protege tus datos. @technologicsjdt #SoftwareAMedida #AppsParaRestaurantes #InventarioPyme #SoftwareBogota"
    r = rc.ajustar_hashtags(c, "Bloqueo de plataformas")
    assert "Restaurantes" not in r and "Inventario" not in r and r.count("#") == 3
    assert "#InventarioPyme" in rc.ajustar_hashtags("Tu bodega al día #InventarioPyme #Bogota #SoftwareAMedida")
    assert rc.ajustar_hashtags(r, "") == r


@pytest.mark.skipif(not Path("/usr/bin/google-chrome").exists(), reason="necesita Chrome")
def test_banner_con_textos_encimados_se_rechaza_y_el_estilo_quedo_arreglado(tmp_path, monkeypatch):
    pytest.importorskip("playwright")
    import render_banner_html as rb
    b = {"titulo": "Controla tus *costos* y llamadas de API", "subtitulo": "Optimiza tu consumo", "estilo": "cromo-dorado", "cta": "Hablemos de tu proyecto",
         "puntos": ["Monitorea el consumo diario", "Configura alertas de límite", "Elimina llamadas innecesarias"], "icono": "moneda"}
    rb.renderizar(b, tmp_path / "bien.png")
    original = rb.pagina
    monkeypatch.setattr(rb, "pagina", lambda x: original(x).replace("top:900px; display:flex", "top:985px; display:flex"))
    with pytest.raises(SystemExit, match="Textos encimados"):
        rb.renderizar(b, tmp_path / "mal.png")
