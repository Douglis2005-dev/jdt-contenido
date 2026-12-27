#!/usr/bin/env bash
# Sonidos reales de la oficina (los usa sonidos_reales.py):
#   - earshot (github.com/Leonxlnx/earshot, MIT): crea el sonido que se le pide en palabras, sin claves ni modelos.
#   - real-sfx (github.com/clipwing/skills, código MIT, sonidos uisfx CC0): sonidos de interfaz y mezclador.
# Van en un entorno aparte (~/.sonidos) para no cambiarle numpy/torch a la voz local (Chatterbox).
# Versiones fijas: para actualizar, cambia el commit después de probarlo. Si algo falla, el Reel sale con los efectos de siempre.
set -euo pipefail
EARSHOT=613c86743cc912c1dbbbf7a8c54ac472184b5b05
CLIPWING=edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e
AQUI="$(cd "$(dirname "$0")" && pwd)"
VERSION="$(sha256sum "$0" "$AQUI/../musica.py" | cut -c1-64 | tr -d '\n')"      # al cambiar este archivo o los instrumentos se instala de nuevo
D="${SONIDOS_DIR:-$HOME/.sonidos}"
if [ "$(cat "$D/version" 2>/dev/null || true)" = "$VERSION" ] && "$D/venv/bin/earshot" make --sound whoosh/fast -o "$D/prueba.wav" > /dev/null 2>&1; then
  echo "Sonidos reales: ya instalados."; exit 0                                    # viene de la caché y todavía funciona
fi
rm -rf "$D"; mkdir -p "$D"
python3 -m venv "$D/venv"
"$D/venv/bin/pip" install --quiet "earshot @ git+https://github.com/Leonxlnx/earshot@$EARSHOT"
git init -q "$D/clipwing"
git -C "$D/clipwing" fetch -q --depth 1 https://github.com/clipwing/skills "$CLIPWING"
git -C "$D/clipwing" checkout -q FETCH_HEAD -- skills/real-sfx
"$D/venv/bin/earshot" make --sound whoosh/fast -o "$D/prueba.wav" > /dev/null     # deja compilado el motor
# Las notas de los instrumentos que usa musica.py, ya grabadas para que el render solo las mezcle
PYTHONPATH="" "$D/venv/bin/python" - "$D/notas" $(python3 "$AQUI/../musica.py" --instrumentos) <<'PY'
import pathlib, sys
from earshot import api
destino = pathlib.Path(sys.argv[1]); destino.mkdir(exist_ok=True)
for pedido in sys.argv[2:]:                      # "note/kalimba:60" o "kick/soft"
    sonido, _, nota = pedido.partition(":")
    m = int(nota or 0)
    extra = {"pitch": "C C# D D# E F F# G G# A A# B".split()[m % 12] + str(m // 12 - 1)} if nota else {}
    try:
        api.make(None, str(destino / (pedido.replace("/", "_").replace(":", "_") + ".wav")), sound=sonido, mono=True, sr=44100, bits=16, **extra)
    except ValueError as err:                    # esa nota no existe en ese instrumento: musica.py afina la más cercana
        print(f"{pedido}: {err}")
PY
echo "$VERSION" > "$D/version"
echo "Sonidos reales listos en $D"
