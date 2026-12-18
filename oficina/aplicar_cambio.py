"""Aplica los cambios de código que propone el agente desarrollador de la Oficina.

Uso (en el flujo oficina-cambio): python oficina/aplicar_cambio.py cambio.json [lista_archivos.txt]
cambio.json trae {"id": "...", "cambios": [{"archivo", "buscar", "reemplazar"}]}.

Reglas (las mismas que revisa el worker antes de mandarlo):
- Solo se tocan los scripts de ARCHIVOS y pruebas tests/test_*.py. Nunca flujos de GitHub, secretos ni datos.
- "buscar" debe aparecer exactamente una vez en el archivo; "buscar" vacío crea una prueba nueva.
Si algo no cuadra no se escribe nada y sale con error explicando qué falló (eso le llega al desarrollador).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS = {
    "render_video.py", "render_banner_html.py", "render_banner.py", "estilos.py", "iconos.py", "caption.py",
    "sincronia.py", "oficina_render.py", "voz_local.py", "calidad.py", "mezcla.py", "musica.py",
}
PRUEBA = re.compile(r"^tests/test_[a-z0-9_]+\.py$")


def permitido(archivo: str) -> bool:
    return archivo in ARCHIVOS or bool(PRUEBA.match(archivo))


def aplicar(cambios: list[dict], raiz: Path = RAIZ) -> list[str]:
    """Aplica todo o nada. Devuelve los archivos tocados; si hay problemas lanza SystemExit con la lista."""
    textos: dict[str, str] = {}
    problemas: list[str] = []
    if not cambios:
        problemas.append("No llegó ningún cambio.")
    for i, c in enumerate(cambios, 1):
        archivo, buscar, reemplazar = str(c.get("archivo", "")), str(c.get("buscar") or ""), str(c.get("reemplazar") or "")
        nombre = f"Cambio {i} ({archivo or 'sin archivo'})"
        if not permitido(archivo):
            problemas.append(f"{nombre}: ese archivo no se puede tocar.")
            continue
        ruta = raiz / archivo
        if archivo not in textos:
            textos[archivo] = ruta.read_text(encoding="utf-8") if ruta.exists() else None
        actual = textos[archivo]
        if not buscar:
            if actual is not None or not archivo.startswith("tests/"):
                problemas.append(f"{nombre}: 'buscar' vacío solo sirve para crear una prueba nueva en tests/.")
                continue
            textos[archivo] = reemplazar
            continue
        if actual is None:
            problemas.append(f"{nombre}: el archivo no existe.")
            continue
        veces = actual.count(buscar)
        if veces != 1:
            problemas.append(f"{nombre}: el texto de 'buscar' aparece {veces} veces; debe aparecer exactamente una.")
            continue
        textos[archivo] = actual.replace(buscar, reemplazar, 1)
    if problemas:
        raise SystemExit("No se aplicó nada:\n" + "\n".join(problemas))
    for archivo, texto in textos.items():
        ruta = raiz / archivo
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
    return sorted(textos)


def main() -> None:
    datos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    tocados = aplicar(datos.get("cambios") or [])
    print("Archivos cambiados: " + ", ".join(tocados))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text("\n".join(tocados) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
