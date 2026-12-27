#!/usr/bin/env bash
# Sonidos reales de la oficina (los usa sonidos_reales.py):
#   - earshot (github.com/Leonxlnx/earshot, MIT): crea el sonido que se le pide en palabras, sin claves ni modelos.
#   - real-sfx (github.com/clipwing/skills, código MIT, sonidos uisfx CC0): sonidos de interfaz y mezclador.
# Van en un entorno aparte (~/.sonidos) para no cambiarle numpy/torch a la voz local (Chatterbox).
# Versiones fijas: para actualizar, cambia el commit después de probarlo. Si algo falla, el Reel sale con los efectos de siempre.
set -euo pipefail
EARSHOT=613c86743cc912c1dbbbf7a8c54ac472184b5b05
CLIPWING=edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e
D="${SONIDOS_DIR:-$HOME/.sonidos}"
if [ "$(cat "$D/version" 2>/dev/null || true)" = "$EARSHOT $CLIPWING" ] && "$D/venv/bin/earshot" make --sound whoosh/fast -o "$D/prueba.wav" > /dev/null 2>&1; then
  echo "Sonidos reales: ya instalados."; exit 0                                    # viene de la caché y todavía funciona
fi
rm -rf "$D"; mkdir -p "$D"
python3 -m venv "$D/venv"
"$D/venv/bin/pip" install --quiet "earshot @ git+https://github.com/Leonxlnx/earshot@$EARSHOT"
git init -q "$D/clipwing"
git -C "$D/clipwing" fetch -q --depth 1 https://github.com/clipwing/skills "$CLIPWING"
git -C "$D/clipwing" checkout -q FETCH_HEAD -- skills/real-sfx
"$D/venv/bin/earshot" make --sound whoosh/fast -o "$D/prueba.wav" > /dev/null     # deja compilado el motor
echo "$EARSHOT $CLIPWING" > "$D/version"
echo "Sonidos reales listos en $D"
