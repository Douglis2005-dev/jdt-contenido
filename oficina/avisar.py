"""Avisa a la Oficina de agentes (worker "jdt" en Cloudflare) el resultado de un flujo de GitHub Actions.

Uso (en el flujo): python oficina/avisar.py /api/oficina/RUTA cuerpo.json
Lee OFICINA_URL y OFICINA_SECRETO del entorno. Sale con error si la oficina no acepta el aviso,
mostrando su respuesta para saber por qué (secreto distinto, bloqueo de Cloudflare...).
"""
import json
import os
import sys
import urllib.error
import urllib.request

ruta, archivo = sys.argv[1], sys.argv[2]
cuerpo = json.load(open(archivo, encoding="utf-8"))
url = os.environ.get("OFICINA_URL", "https://jdt.technologicsjdt.workers.dev").rstrip("/") + ruta
peticion = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), method="POST", headers={
    "Content-Type": "application/json",
    "User-Agent": "jdt-oficina-github/1.0",
    "X-Oficina-Secreto": os.environ["OFICINA_SECRETO"],
})
try:
    print(urllib.request.urlopen(peticion, timeout=180).read().decode())
except urllib.error.HTTPError as err:
    print(f"La oficina respondió {err.code}: {err.read().decode(errors='replace')[:800]}")
    raise SystemExit(1)
