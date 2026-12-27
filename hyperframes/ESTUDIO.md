# JDT Estudio: la receta de Lia

Lia no dibuja ni programa: llena **una ficha por escena** y el Estudio arma la película, mueve las bocas con la voz, pone los
sonidos, la marca y el cierre. En cada escena usa lo que haga falta:

| Quiero mostrar… | La ficha lleva | Se ve |
|---|---|---|
| a una persona: el problema, el alivio, una entrega | `personajes` | Leo, Dani, Vale o Nico actuando en un lugar |
| el sistema trabajando | `kit` | un componente grande con su título |
| a alguien enseñando el sistema | `personajes` + `kit` | el componente arriba y el personaje abajo, señalándolo |

La receta va en `guion["estudio"]`, con una ficha por cada escena antes del cierre:

```json
{"escenas": [
  {"titulo": "*Llamadas* sin parar", "lugar": "tienda", "plano": "medio", "camara": "acerca", "hora": "tarde",
   "personajes": [{"quien": "vale", "acciones": ["empaca", "contesta", "contesta_agobio"]}],
   "objetos": [{"que": "telefono", "donde": "derecha", "suena": true}],
   "globos": ["¿En qué va mi pedido?", "¿Ya salió?"]},
  {"titulo": "Todo *conectado*", "corte": "iris",
   "kit": {"componente": "flujo", "datos": {"nodos": [["Pedido", "carrito"], ["IA", "engranaje"], ["WhatsApp", "chat"]], "cubo": "JDT"}}},
  {"titulo": "Tu *app* lo muestra", "corte": "barrido",
   "personajes": [{"quien": "nico", "acciones": ["presenta", "habla"]}],
   "kit": {"componente": "telefono", "datos": {"app": "Pedidos", "filas": [["Pedido de Ana", "Pendiente"], ["Pedido de Luis", "ok:Entregado"]], "toca": 1, "queda": "Entregado"}}},
  {"titulo": "Tú sigues *vendiendo*", "lugar": "tienda", "hora": "dia", "camara": "aleja",
   "personajes": [{"quien": "vale", "donde": "izquierda", "acciones": ["entrega", "saluda"]},
                  {"quien": "nico", "donde": "derecha", "entra": "derecha", "acciones": ["recibe", "lleva_caja"]}]}
]}
```

## La ficha

Solo hace falta `titulo` y `personajes`, `kit` o los dos. Lo demás es opcional.

| Campo | Valores |
|---|---|
| `titulo` | 2 a 5 palabras (máximo 40 letras); lo que va entre `*asteriscos*` sale en amarillo |
| `corte` | cómo entra la escena: `iris`, `barrido`, `persiana`, `boton` |
| `personajes` | 1 a 3 (con `kit`, 1 o 2). `quien`: `leo` (buzo negro), `dani` (barba, camisa negra), `vale` (moño y chaqueta crema), `nico` (buzo amarillo y gorra) |
| `acciones` | 1 a 4 por personaje, en orden: `quieto habla saluda presenta contesta contesta_agobio celular celular_feliz agobio celebra señala teclea empaca lleva_caja entrega recibe piensa idea pulgar paz cruza cafe camina enojo sorpresa` |
| `donde` / `entra` | `izquierda`, `centro`, `derecha` / entra caminando por `izquierda` o `derecha` |
| `habla` | `false` si ese personaje no mueve la boca con la voz |
| `lugar` | `tienda` y `oficina` (con mesa), `bodega`, `calle` |
| `plano` | `entero` (cuerpo completo), `medio`, `cerca` (la cara) |
| `camara` | `acerca`, `aleja`, `sigue`, `fija`, `tension` (tiembla) |
| `hora` | `mañana`, `dia`, `tarde`, `noche`; o `"pasa_el_dia": true` |
| `objetos` | sobre la mesa: `telefono` (con `"suena": true`), `portatil`, `taza`, `caja`, `planta` |
| `globos` | hasta 6 frases de máximo 28 letras |
| `pantalla` | un personaje junto a un celular grande: `titulo`, `pregunta`, `respuesta`, y `pasos` o `barras` |
| `kit` | `{"componente": "...", "datos": {...}}` con uno de la tabla de abajo |
| `sonido` | opcional: un sonido real de lo que se ve, en inglés y en 1 a 4 palabras (`"cash register"`, `"page turning"`), o `{"que": "packing tape", "cuando": "medio"}` con `inicio`, `medio` o `final`. Si no existe, la escena sale sin él. Cortes, globos, avisos, teléfono, teclado y logo ya suenan solos |
| `aviso` | solo en escenas de `kit` sin personajes: `{"titulo": "...", "texto": "..."}`, un aviso que llega al celular |

## Componentes del KIT

Copia los datos de ejemplo y cambia los textos por los de la pieza. Cada componente, una sola vez por video.

| Componente | Para qué | Datos |
|---|---|---|
| `telefono` | celular con una lista; una fila se toca y cambia de estado | `{"app": "Pedidos", "filas": [["Pedido de Ana", "Pendiente"], ["Pedido de Luis", "Pendiente"], ["Pedido de Sara", "ok:Entregado"]], "toca": 1, "queda": "Entregado"}` |
| `chat` | alguien pregunta y el sistema contesta | `{"pregunta": "¿En qué va mi pedido?", "respuesta": ["Va en camino.", "Llega hoy en la tarde."]}` |
| `buscador` | se escribe una búsqueda y sale el resultado | `{"consulta": "¿Quién me debe?", "resultado": "Clientes *pendientes*"}` |
| `notificacion` | aviso que llega al celular | `{"titulo": "Pago recibido", "texto": "Ana ya pagó su pedido"}` |
| `tareas` | se pide algo y el sistema arma el plan y lo va marcando | `{"pedido": "Organiza mis entregas", "titulo": "Entregas de *hoy*", "items": ["Revisar pedidos", "Asignar ruta", "Avisar al cliente"]}` |
| `progreso` | barra que avanza y tacha tareas | `{"titulo": "Manos a la *obra*", "items": ["Pedidos al día", "Facturas listas", "Clientes avisados"]}` |
| `segmentos` | pasos de un proceso que se encienden | `{"pasos": ["Pedido", "En camino", "Entregado"]}` |
| `flujo` | sistemas conectados que se pasan información | `{"nodos": [["Formulario", "documento"], ["IA", "engranaje"], ["WhatsApp", "chat"]], "cubo": "JDT"}` |
| `kanban` | tablero de ventas: una tarjeta avanza de columna | `{"cubo": "CRM", "columnas": [["Nuevos", [["Café Norte", ""], ["Ana Paredes", ""]]], ["En charla", [["Grupo Andes", ""]]], ["Vendido", [["Lucía Méndez", ""]]]]}` |
| `documentos` | facturas, inventario y registros unidos en un ERP | `{"cubo": "ERP"}` |
| `pantallas` | la app y la página web, juntas | `{"app": "Tu app", "web": "Tu página"}` |
| `confirmado` | tarjeta de un cliente con su check | `{"nombre": "Ana Paredes", "texto": "Venta confirmada"}` |
| `cubo` | un sistema (CRM, ERP, APP) como cubo 3D | `{"texto": "APP", "tono": "oro", "entrada": "gira"}` |
| `anillo` | panel con un anillo que se llena, barras y check | `{"etiqueta": "Todo al día"}` |
| `carrusel` | funciones que pasan una por una | `{"items": [["Pagos", "moneda"], ["Reportes", "documento"], ["Clientes", "usuario"]]}` |
| `menu3d` | menú de opciones en 3D | `{"items": [["Pedidos", "carrito"], ["Reportes", "grafica"], ["Clientes", "usuario"]], "titulo": "Tu *app*"}` |
| `terminal` | el sistema trabajando solo (procesos) | `{"comando": "ordenar pedidos", "logs": ["Leyendo mensajes", "Creando pedidos", "Avisando al cliente"]}` |
| `teclado` | alguien escribe un mensaje | `{"texto": "Pedido listo"}` |
| `descarga` | algo se instala o se carga y queda listo | `{"etiqueta": "Instalando", "listo": "¡Lista!", "boton": "Abrir"}` |
| `despiece` | las capas de un sistema que se separan | `{"capas": [["Datos", "datos"], ["Lógica", "engranaje"], ["Tu *app*", "telefono"]]}` |
| `planos` | algo que se diseña a la medida (planos con cotas) | `{"texto": "Tu *app*", "ic": "telefono"}` |
| `notas` | desorden: papeles y notas volando | `{"palabras": ["Debe", "¿Pagó?", "Fiado", "Llamar", "Pendiente"]}` |
| `caen` | cosas que caen y quedan guardadas en un solo lugar | `{"items": ["documento", "moneda", "chat"], "etiqueta": "Pedido"}` |
| `mapa` | ruta hasta el cliente en una ciudad | `{"destino": "Tu *cliente*", "detalle": "En camino"}` |
| `repartidor` | domicilio en moto | `{"texto": "A *domicilio*"}` |
| `pines` | varias sedes o locales en el mapa | `{"lugares": [["Sede Norte", ""], ["Sede Sur", ""]]}` |
| `globo` | conexión con cualquier lugar | `{}` |
| `radial` | todo lo que hace el sistema, alrededor de un centro | `{"palabras": ["vende", "cobra", "agenda", "avisa"]}` |
| `orbitas` | verbos que giran alrededor del logo | `{"anillos": [["imagina", "diseña"], ["construye", "prueba"]]}` |
| `bombilla` | nace una idea | `{"texto": "De la *idea* a la realidad"}` |
| `boton` | un botón que alguien presiona | `{"texto": "Pídela ya"}` |
| `diana` | un toque y listo | `{"palabra": "TOCA", "despues": "LISTO", "ic": "telefono"}` |
| `edificios` | barras que crecen (solo cifras que diga la voz) | `{"valores": [12, 25, 41], "etiquetas": ["Ene", "Feb", "Mar"]}` |
| `contador` | un número grande que sube (solo si lo dice la voz) | `{"hasta": 24, "sufijo": " horas"}` |
| `frase` | una frase grande como único elemento | `{"texto": "¿Y si pudieras *imaginarlo*?"}` |
| `gigante` | una palabra gigante y otra encima | `{"fondoTexto": "Imagínalo", "encima": "nosotros lo *construimos*"}` |
| `heroe` | palabras gigantes con un celular en medio | `{"palabras": ["TU", "APP", "A", "MEDIDA"]}` |
| `revelado` | el logo aparece con luz | `{"texto": "JDT *TECHNOLOGICS*"}` |

Iconos: moneda grafica campana documento check alerta candado usuario chat rayo nube engranaje escudo reloj carrito calendario
lupa tabla telefono datos correo.

## Lo que se arregla solo

Nombres mal escritos o parecidos («explica» → `habla`), campos que faltan, personajes en el mismo sitio, `entrega` sin quien
reciba, `camina` en un lugar con mesa, objetos que no caben, la ficha de más para el cierre, el título que pisa un componente,
el tamaño del componente cuando hay un personaje y los textos de muestra con cifras. Un `chat` con personaje se vuelve `pantalla`.

## Lo que se le devuelve a Lia

- Un componente que no existe o sin sus datos (el error trae el ejemplo para copiar).
- Cifras que la voz no dice, promesas de resultado, títulos o globos largos.
- Todas las escenas iguales, el protagonista haciendo siempre lo mismo o un componente repetido.

Archivos: `estudio.py` (arregla, revisa, arma el HTML, boca y sonidos), `catalogo.json` (componentes: para qué, ejemplo y espacio
que ocupan) y `plantilla/assets/jdt-estudio*.js` (caras, motor de dibujo y director). Si se agrega un lugar, acción o personaje en
el director, también va en las listas de `estudio.py`; lo comprueba `tests/test_estudio.py`.
