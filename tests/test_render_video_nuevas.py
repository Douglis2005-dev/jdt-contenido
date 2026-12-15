from __future__ import annotations
import render_video

class DummyCapa:
    def text(self, *args, **kwargs): return self
    def split_screen(self, *args, **kwargs): return self
    def add_label(self, *args, **kwargs): return self
    def add_icon(self, *args, **kwargs): return self
    def counter(self, *args, **kwargs): return self
    def voice(self, *args, **kwargs): return self
    def title(self, *args, **kwargs): return self
    def subtext(self, *args, **kwargs): return self
    def fondo(self, *args, **kwargs): return self
    def rect(self, *args, **kwargs): return self
    def texto(self, *args, **kwargs): return self
    def icono(self, *args, **kwargs): return self
    def linea(self, *args, **kwargs): return self
    def circulo(self, *args, **kwargs): return self

class DummyEsc:
    def camera_zoom(self, *args, **kwargs): return self
    def camera_pan(self, *args, **kwargs): return self
    def camera_move(self, *args, **kwargs): return self
    def camera_focus(self, *args, **kwargs): return self
    def fade_out(self, *args, **kwargs): return self

def test_escenas_nuevas():
    capa = DummyCapa()
    esc = DummyEsc()
    d = {}
    t = 1.0
    dur = 3.0
    assert render_video.esc_pregunta_pedido(capa, d, esc, t, dur) is capa
    assert render_video.esc_chat_caotico(capa, d, esc, t, dur) is capa
    assert render_video.esc_contador_alertas(capa, d, esc, t, dur) is capa
    assert render_video.esc_terminal_app(capa, d, esc, t, dur) is capa
    assert render_video.esc_servidor_fallo(capa, (1080, 1920), esc, t, dur) is None
    assert render_video.esc_procesos_dia(capa, (1080, 1920), esc, t, dur) is None
    assert render_video.esc_datos_limpios(capa, (1080, 1920), esc, t, dur) is None
    assert render_video.esc_cierre_proyecto(capa, (1080, 1920), esc, t, dur) is None
