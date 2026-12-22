# JDT Estudio: películas 2D con personajes

El programa de animación de la Oficina. Lia no dibuja ni programa: escribe la **dirección** (dónde pasa, quién sale, qué hace y
cómo se mueve la cámara) y el Estudio dibuja la película cuadro por cuadro, con las bocas siguiendo la voz y los sonidos de lo
que se ve. El resto del Reel (voz, música, cierre de marca) no cambia.

La dirección va en `guion["estudio"]`, con **una entrada por cada escena antes del cierre**:

```json
{"escenas": [
  {"lugar": "tienda", "plano": "medio", "camara": "acerca", "hora": "tarde", "titulo": "*Llamadas* sin parar",
   "personajes": [{"quien": "vale", "donde": "centro", "acciones": ["empaca", "contesta", "contesta_agobio"]}],
   "objetos": [{"que": "telefono", "donde": "derecha", "suena": true}],
   "globos": ["¿En qué va mi pedido?", "¿Ya salió?"]},
  {"lugar": "calle", "plano": "medio", "hora": "dia", "corte": "barrido", "titulo": "Tu *portal* responde",
   "personajes": [{"quien": "nico", "acciones": ["celular", "celular_feliz"], "habla": false}],
   "pantalla": {"titulo": "Portal de clientes", "pregunta": "¿En qué va mi pedido?", "respuesta": ["Va en camino."],
                "pasos": ["Recibido", "Empacado", "En camino"]}}
]}
```

## Qué puede pedir

| Campo | Valores |
|---|---|
| `lugar` (obligatorio) | `tienda` y `oficina` (con mesa), `bodega`, `calle` |
| `plano` | `entero` (cuerpo completo), `medio`, `cerca` (la cara) |
| `camara` | `acerca`, `aleja`, `sigue`, `fija`, `tension` (tiembla) |
| `hora` | `mañana`, `dia`, `tarde`, `noche`; o `"pasa_el_dia": true` |
| `corte` | `barrido` (entra con un barrido amarillo) |
| `quien` | `leo` (buzo negro), `dani` (barba, camiseta negra), `vale` (moño y chaqueta crema), `nico` (buzo amarillo y gorra) |
| `donde` / `entra` | `izquierda`, `centro`, `derecha` / entra caminando por `izquierda` o `derecha` |
| `acciones` (1 a 4, en orden) | `quieto habla saluda contesta contesta_agobio celular celular_feliz agobio celebra señala teclea empaca lleva_caja entrega recibe piensa idea pulgar paz cruza cafe camina enojo sorpresa` |
| `objetos` (sobre la mesa) | `telefono` (con `"suena": true`), `portatil`, `taza`, `caja`, `planta` |
| `globos` | hasta 6 frases de máximo 28 letras |
| `pantalla` | celular grande: `titulo`, `pregunta`, `respuesta`, y `pasos` o `barras` |
| `titulo` | máximo 34 letras; lo que va entre `*asteriscos*` sale en amarillo |

## Reglas que revisa el sistema

- Un antes y un después: el protagonista no puede hacer lo mismo en todas las escenas, ni todas usar el mismo lugar y plano.
- `entrega` y `recibe` van juntas, una en cada personaje.
- `camina` solo con plano `entero` en `calle` o `bodega`.
- Con `pantalla`, un solo personaje y sin globos.
- Las cifras de la pantalla tienen que decirse en la voz, y no se prometen resultados.

Archivos: `estudio.py` (revisa, arma el HTML, boca y sonidos) y `plantilla/assets/jdt-estudio*.js` (caras, motor de dibujo y director).
Si se agrega un lugar, acción o personaje en el director, también va en las listas de `estudio.py` (lo comprueba `tests/test_estudio.py`).
