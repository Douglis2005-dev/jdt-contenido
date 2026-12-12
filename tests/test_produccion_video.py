import render_video

def test_auto_escena_transiciones_validas():
    render_video.fijar_estilo(3)
    escena = {"tipo": "titular", "texto": "Prueba"}
    trans, fx = render_video._auto_escena(escena, 0, False)
    assert trans in render_video.TRANSICIONES
    assert isinstance(fx, list)
