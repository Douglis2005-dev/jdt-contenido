import json
import pytest
from sincronia import por_palabras

def test_por_palabras_join_valido(tmp_path):
    archivo_json = tmp_path / "test.palabras.json"
    contenido = {
        "words": [
            {"type": "word", "text": "Hola", "start": 0.0, "end": 0.5},
            {"type": "word", "text": "mundo", "start": 0.6, "end": 1.0}
        ]
    }
    archivo_json.write_text(json.dumps(contenido), encoding="utf-8")
    resultado = por_palabras(["Hola mundo"], str(archivo_json))
    assert isinstance(resultado, list)
    assert len(resultado) == 1
