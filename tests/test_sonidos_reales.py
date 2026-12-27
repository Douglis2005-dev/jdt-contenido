"""Sonidos reales (earshot, real-sfx y Openverse): qué suena, qué se acepta y que un fallo nunca tumbe el Reel."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import estudio
import oficina_render
import sonidos_reales as s

GUION = {"escenas": [{"voz": "Suena y suena."}, {"voz": "Ya no."}, {"tipo": "cierre", "voz": "Hablemos."}],
         "estudio": {"escenas": [{"objetos": [{"que": "telefono", "suena": True}], "globos": ["Hola", "¿Ya?"], "sonido": "cash register"},
                                 {"corte": "iris", "kit": {"componente": "chat", "datos": {}}}]}}


def test_lista_en_orden_y_con_cierre():
    cues = s.lista(GUION, [3.0, 3.0, 3.0])
    assert [c["t"] for c in cues] == sorted(c["t"] for c in cues)
    que = [c["label"] for c in cues]
    assert que.count("teléfono") == 2 and que.count("globo") == 2 and "corte iris" in que and "pedido: cash register" in que
    assert next(c for c in cues if c["label"] == "logo")["t"] == 6.45
    assert all(0 <= c["t"] < 9 for c in cues)


def test_guion_sin_estudio_lleva_cortes_y_logo():
    que = [c["label"] for c in s.lista({"escenas": GUION["escenas"]}, [2, 2, 2])]
    assert que.count("corte") == 2 and "logo" in que


@pytest.mark.parametrize("v,esperado", [
    ("Cash register!", {"que": "cash register", "cuando": "inicio"}),
    ({"que": "page turning", "cuando": "medio"}, {"que": "page turning", "cuando": "medio"}),
    ({"que": "page", "cuando": "ayer"}, {"que": "page", "cuando": "inicio"}),
    ("--spec /etc/passwd", {"que": "spec etc passwd", "cuando": "inicio"}),
    ("", None), (7, None), (["x"], None), ("a b c d e f g h", None)])
def test_pedido_de_lia(v, esperado):
    assert s.limpiar_pedido(v) == esperado


def test_la_receta_conserva_solo_un_sonido_valido():
    escenas = [{"voz": "Uno."}, {"voz": "Dos."}]
    r = estudio.normalizar({"escenas": [{"titulo": "A", "personajes": ["leo"], "sonido": "coins"}, {"titulo": "B", "personajes": ["dani"], "sonido": 5}]}, escenas)
    assert r["escenas"][0]["sonido"]["que"] == "coins" and "sonido" not in r["escenas"][1]


def test_openverse_solo_acepta_libres_cortos_y_del_tema():
    ok = {"url": "https://cdn.freesound.org/previews/1.mp3", "license": "cc0", "duration": 1500, "title": "Fire alarm bell", "tags": []}
    malos = [{**ok, "license": "by"}, {**ok, "duration": 90_000}, {**ok, "title": "Dog"}, {**ok, "url": "http://cdn.freesound.org/1.mp3"},
             {**ok, "url": "https://freesound.org.malo.com/1.mp3"}, {**ok, "url": "https://malofreesound.org/1.mp3"}, {**ok, "url": None}]
    assert s.elegir_openverse([*malos, ok], "fire alarm") == [ok]
    assert s.elegir_openverse(None, "fire alarm") == []


def test_lo_que_earshot_no_tiene_se_busca_en_openverse(tmp_path, monkeypatch):
    monkeypatch.setattr(s, "_earshot", lambda *a: "also (the pick is a guess: earshot makes no fire alarm)")
    cue = {"t": 1, "label": "pedido: fire alarm", "role": "foley", "palabras": "fire alarm"}
    monkeypatch.setattr(s, "_openverse", lambda *a: {"titulo": "Alarm", "licencia": "cc0"})
    assert s.conseguir(cue, tmp_path, 0, 1)["fuente"] == "openverse"
    def sin_red(*a):
        raise OSError("sin red")
    monkeypatch.setattr(s, "_openverse", sin_red)
    assert s.conseguir(cue, tmp_path, 0, 1) is None


def test_si_falla_se_usan_los_efectos_de_siempre(tmp_path, monkeypatch):
    monkeypatch.setattr(s, "disponible", lambda: False)
    args = ["musica.py", "--voz", "v.mp3", "--salida", "m.mp3"]
    assert oficina_render.poner_sonidos_reales(GUION, [3, 3, 3], args, tmp_path / "v.mp3", tmp_path / "m.mp3") is None
    monkeypatch.setattr(s, "disponible", lambda: True)
    monkeypatch.setattr(oficina_render, "correr", lambda *a, **k: None)
    def rompe(*a):
        raise RuntimeError("no")
    monkeypatch.setattr(s, "mezclar", rompe)
    assert oficina_render.poner_sonidos_reales(GUION, [3, 3, 3], args, tmp_path / "v.mp3", tmp_path / "m.mp3") is None


def test_con_sonidos_reales_el_estudio_no_repite_los_suyos(tmp_path, monkeypatch):
    import hyperframes_render as h
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"x")
    llamadas = []
    monkeypatch.setattr(estudio, "efectos", lambda *a: llamadas.append(1) or audio)
    monkeypatch.setattr(estudio, "volumen", lambda *a: [])
    monkeypatch.setattr(h, "duraciones", lambda *a: [2.0, 2.0, 2.0])
    r = estudio.normalizar(GUION["estudio"], GUION["escenas"])
    for i, extra in enumerate(({}, {"efectos": {"motor": "reales"}})):
        h.proyecto({**GUION, "estudio": r, "hyperframes": estudio.html(r), **extra}, tmp_path / f"p{i}", audio)
    assert llamadas == [1]


# ---------- La música cambia de un Reel a otro ----------
import musica
import numpy as np


def test_no_repite_ninguna_de_las_ultimas_seis():
    usados = []
    for semilla in range(200):
        nuevo = musica.elegir(semilla * 7919, usados)
        assert nuevo not in usados[-6:]
        usados.append(nuevo)
    assert set(usados) == set(musica.ESTILOS)


@pytest.mark.parametrize("grabadas", [True, False])
def test_todos_los_estilos_suenan_y_al_mismo_volumen(grabadas, monkeypatch, tmp_path):
    if not grabadas:
        monkeypatch.setattr(musica, "NOTAS", tmp_path)       # sin earshot instalado también hay música, y distinta
    musica._muestra.cache_clear()
    for estilo in musica.ESTILOS:
        y = musica.componer(estilo, 5, 14.0, [3.0, 11.0], 11.5)
        assert len(y) == 14 * musica.SR and np.isfinite(y).all() and np.abs(y).max() < 1.12
        assert .09 < np.sqrt(np.mean(y[: 11 * musica.SR] ** 2)) < .14
    musica._muestra.cache_clear()


def test_la_semilla_cambia_la_musica_y_es_repetible():
    uno, igual, otro = (musica.componer("lofi-calmado", s_, 12.0) for s_ in (1, 1, 2))
    assert np.array_equal(uno, igual) and not np.allclose(uno, otro)


def test_patrones_de_16_pasos():
    for e in musica.ESTILOS.values():
        assert all(len(p) == 16 for p in [*e["dibujos"], *e["bateria"].values()]) and all(len(a) == 4 for a in e["acordes"])


def test_lee_la_musica_de_los_reels_anteriores(tmp_path, monkeypatch):
    (tmp_path / "videos").mkdir()
    for i, m in enumerate(["lofi-calmado", None, "tecno-limpio"]):
        (tmp_path / "videos" / f"2026-12-0{i + 1}-x.json").write_text(json.dumps({"musica": m} if m else {}))
    monkeypatch.setattr(oficina_render, "CARPETA", tmp_path)
    assert oficina_render.musica_reciente(tmp_path / "videos" / "nuevo.json") == ["lofi-calmado", "tecno-limpio"]
