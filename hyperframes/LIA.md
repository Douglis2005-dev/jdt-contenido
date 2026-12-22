# Motor 3 · HyperFrames + GSAP (lo que escribe Lia)

> Desde 2026-12-22 lo normal es la **receta de JDT Estudio** (`ESTUDIO.md`): sin código, con personajes, KIT o los dos.
> Lo de aquí abajo queda para piezas en HTML libre.

Lia manda en el guion de la propuesta, junto a `escenas`, un campo `"hyperframes"` con **un documento HTML completo**.
`hyperframes_render.py` lo revisa, le pone tiempos, audio, marca y cierre, y lo renderiza con HyperFrames.
Ejemplo completo y probado: `hyperframes/ejemplo-lia.html` (guion "cobros en cuaderno").

## Contrato
1. Documento completo: `<!doctype html><html lang="es"><head><style>…</style></head><body>…</body></html>`, máximo 32.000 caracteres (viaja dentro del aviso a GitHub).
2. Un elemento raíz `<div id="root" data-composition-id="main">` (1080 x 1920). Sin `data-start` ni `data-duration`.
3. Un contenedor por escena del guion **menos el cierre**, marcado `data-escena="1"`, `"2"`, …
   El sistema le pone `class="clip"`, `data-start` y `data-duration` con lo que dura cada frase de la voz.
4. Una línea de tiempo GSAP en pausa, registrada:
   `const tl = gsap.timeline({ paused: true }); … window.__timelines["main"] = tl;`
5. Tiempos: usa `JDT.escenas[i].inicio` y `JDT.escenas[i].duracion` (i desde 0), `JDT.cierre.inicio` y `JDT.duracion`.
   Ejemplo: `tl.from("#titulo", { y: 80, duration: .5 }, JDT.escenas[1].inicio + .2)`.
   Todo debe terminar antes de `inicio + duracion - .3` de su escena.

## Ya viene cargado (no lo cargues tú)
GSAP 3.15 y los plugins SplitText, DrawSVGPlugin, MorphSVGPlugin, MotionPathPlugin, Physics2DPlugin, TextPlugin,
ScrambleTextPlugin, CustomEase, CustomWiggle, CustomBounce y Flip (ya registrados); la fuente Montserrat (700–900 y 400);
`assets/logo.jpeg` (logo de JDT); la marca "JDT TECHNOLOGICS" arriba a la izquierda; la voz + música; y el **cierre fijo**
(logo, "Hablemos de tu proyecto", @technologicsjdt) en la última escena.

## Prohibido (la revisión lo rechaza)
- Textos que no se leen: blanco o amarillo sobre fondo claro (en escenas con `KIT.claro` tus textos van en #0A0E27; los componentes del KIT ya se adaptan solos).
- Textos tapados o encimados: cada texto y cada componente con su propia zona (otro `top` o una escena aparte). `hyperframes check` mide contraste y textos tapados en dos cuadros de cada escena (al 55 % y al 85 %).
- Marcar tus elementos con `data-layout-*` para saltarte esa revisión.
- Red: `http://`, `https://`, `//…`, `fetch`, `XMLHttpRequest`, `WebSocket`, `<iframe>`, `<link>`, `<script src>`, `import()`.
- Azar y relojes: `Math.random`, `Date`, `performance.now`, `setTimeout`, `setInterval`, `requestAnimationFrame`, `repeat: -1`.
  Para "aleatorio" usa una semilla: `const rnd = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };`
- `<audio>` / `<video>`, `eval`, `localStorage`, imágenes fuera de `assets/`.
- Colores fuera de la marca: solo azul marino (#0A0E27, #0D1230, #131A3A, #2A3460), amarillo/dorado (#FACC15, #EAB308),
  blanco y grises azulados (#94A3B8). Se revisa en el código y en el video ya renderizado.

## Trucos que funcionan
- Canvas de fondo animado: un tween "reloj" `tl.to({t:0}, { t: JDT.duracion, duration: JDT.duracion, ease: "none", onUpdate })`
  que redibuja el canvas con el tiempo; HyperFrames lo respeta al buscar cada cuadro.
- `SplitText.create(el, { type: "lines,chars", mask: "lines" })` para revelar titulares; `drawSVG` para trazos y checks;
  `morphSVG` para transformar una forma en otra entre escenas (un elemento fuera de los `data-escena`, controlado con autoAlpha);
  `motionPath` para cursores; `physics2D` con valores por función `(i) => …` (nunca `"random(...)"`).
- Elementos persistentes (fondos, puentes entre escenas): déjalos fuera de los `data-escena` y anímalos con `autoAlpha`.
- `immediateRender: false` en un `fromTo` que empieza tarde y toca algo ya visible (si no, se aplica desde el segundo 0).

## KIT de componentes (assets/jdt-kit.js, ya cargado como `KIT`)
Cada función arma el DOM y agrega sus animaciones a `tl` en el segundo `t`. `n` = número de escena (1, 2, …).
- `KIT.fondo(tl)` fondo vivo (llámalo primero) · `KIT.titular(tl, n, "texto *clave*", t, {top, tam, sale})` titular que se ajusta solo
- `KIT.telefono(tl, n, t, {app, filas: [["Cliente 01","Pendiente"], ["Cliente 02","ok:Pagado"]], top})` → `{el, pantalla, filas}`
- `KIT.toca(tl, elemento, t, {llegada})` cursor que llega y presiona → segundo del toque · `KIT.estado(tl, fila, t, "Pagado")`
- `KIT.exito(tl, contenedor, t, "¡Listo!")` · `KIT.notificacion(tl, n, t, {titulo, texto})` · `KIT.buscador(tl, n, t, "consulta", {resultado})`
- `KIT.notas(tl, n, ["Debe","¿Pagó?"], t, dur)` · `KIT.anillo(tl, n, t, {lleno, etiqueta})` → `{fin}` · `KIT.carrusel(tl, n, [["Pagos","moneda"]], t, {paso, top})`
- `KIT.contador(tl, n, t, hasta, {sufijo})` (solo cifras de la voz) · `KIT.profundidad(tl, n, t)` · `KIT.sacudir(tl, el, t)` · `KIT.destello(tl, t)` · `KIT.chispas(tl, x, y, t)`
- `KIT.icono(nombre, tam, color)` → `<svg>`: moneda, grafica, campana, documento, check, alerta, candado, usuario, chat, rayo, nube, engranaje, escudo, reloj, carrito, calendario, lupa, tabla, telefono, datos, correo.
### Tanda 1 (assets/jdt-kit-2.js): Neuralink + Google Maps
Opciones comunes: `entrada` ("sube" "zoom" "mascara" "glitch" "giro" "cae" "desenfoque"; si no la das, rota sola), `estilo` ("vidrio" "solido" "contorno" "oro"), `top`.
- `KIT.planos(tl, n, t, {texto, ic, objetivo, medidas})` líneas de construcción con cotas · `KIT.despiece(tl, n, t, [["Datos","datos"],["Tu *app*","telefono"]])` capas isométricas que se separan
- `KIT.rejilla(tl, n, t, {dur, figura:"check"|"corazon"|"flecha"})` celdas que se encienden al paso de un cursor y forman una figura · `KIT.teclado(tl, n, t, "texto", {campo, top})` → `{fin}`
- `KIT.bezier(tl, n, t, {etiqueta})` curva con nodos y manijas · `KIT.seleccion(tl, n, t, "texto *clave*", {top, tam})` caja de selección con medidas
- `KIT.globo(tl, n, t, {pines, dur})` globo de puntos con pines y arcos · `KIT.mapa(tl, n, t, {destino, detalle, dur})` ciudad isométrica, ruta y pin → `{fin}`
- `KIT.edificios(tl, n, t, [12,25,41], {etiquetas, sufijo})` barras isométricas · `KIT.segmentos(tl, n, t, ["Pedido","En camino","Entregado"], {dur})`
- `KIT.eta(tl, n, t, {quien, titulo, desde, hasta})` minutos que bajan · `KIT.pines(tl, n, t, [["Sede Norte","4,9"]])` pines con tarjeta y estrellas · `KIT.descarga(tl, n, t, {etiqueta, listo, boton})` 0→100 % y check
- `KIT.entrada(tl, el, t, "glitch")` hace entrar cualquier elemento tuyo con una variante.

### Tanda 2 (assets/jdt-kit-3.js): McDonald's pop-art + Claude dark-tech
- `KIT.rayos(tl, n, t, {tono:"oro"|"oscuro"})` rayos que giran detrás · `KIT.diana(tl, n, t, {palabra:"TOCA", despues:"LISTO", ic})` aros que cambian al toque de la mano
- `KIT.tunel(tl, n, t, "A DOMICILIO", {ic})` túnel tipográfico · `KIT.caen(tl, n, t, ["documento","moneda"], {etiqueta})` íconos que caen en la bolsa con el logo
- `KIT.repartidor(tl, n, t, {texto})` moto con la caja de JDT por la carretera · `KIT.boton(tl, n, t, "DESCÁRGALA", {ic})` botón pop que la mano presiona · `KIT.mano(tl, elemento, t)` mano de caricatura que toca
- `KIT.vortice(tl, n, t, {dur})` remolino de luz que colapsa · `KIT.eco(tl, n, t, "Construye.")` palabra repetida en contorno · `KIT.pildora(tl, n, t, "a cualquier *escala*")` píldora que se deshace en partículas
- `KIT.tareas(tl, n, t, "pedido", "Título", ["tarea 1","tarea 2"])` chat + plan que se marca · `KIT.progreso(tl, n, t, "Título", ["tarea"])` barra que tacha tareas
- `KIT.terminal(tl, n, t, "comando", ["log 1","log 2"], {pruebas:32})` · `KIT.orbitas(tl, n, t, [["imagina","diseña"],["construye","prueba"]])` verbos girando alrededor del logo · `KIT.bombilla(tl, n, t, {texto})` bombilla con el logo de filamento

### Tanda 3 (assets/jdt-kit-4.js): Red Bull, ChatGPT y más
- `KIT.revelado(tl, n, t, {texto, boton, cuenta})` sol de luz + logo que estalla con marcas · `KIT.heroe(tl, n, t, ["TU","APP","A","MEDIDA"], {etiqueta, centro:"telefono"|"logo"})` palabras gigantes con el objeto en medio · `KIT.hielos(tl, n, t, {cuantos, zona})`
- `KIT.transicion(tl, E[i].inicio, "iris"|"barrido"|"persiana"|"boton", {x, y})` tapa el corte entre escenas
- `KIT.arcos(tl, n, t)` arcos de neón · `KIT.frase(tl, n, t, "¿Y si pudieras *imaginarlo*?")` la palabra clave entra grande con desenfoque · `KIT.gigante(tl, n, t, "Imagínalo", "nosotros lo *construimos*")`
- `KIT.menu3d(tl, n, t, [["Pedidos","carrito"]], {titulo, elegir})` · `KIT.chat(tl, n, t, "pregunta", ["línea 1","línea 2"], {saludo})`
- `KIT.radial(tl, n, t, ["vende","cobra"])` · `KIT.galaxia(tl, n, t)` · `KIT.celular(tl, n, t, {valores, minutos})`

### Tanda 4 (assets/jdt-kit-5.js): isométrico claro (cubos, tableros y tarjetas en perspectiva)
Escena clara: llama primero `KIT.claro(tl, n, t, {cubitos})` (piso crema con baldosas, cubitos flotando; la marca se pone azul sola). En estas escenas el titular va con `KIT.subtitulo`.
- `KIT.subtitulo(tl, n, t, "tus *oportunidades* comerciales.", {top, tam, resalte:"seleccion"|"oro"})` píldora blanca, palabras que se encienden y la *clave* en caja de selección · `KIT.etiqueta(tl, n, t, "CRM", {tono:"azul"|"oro"|"marino"})`
- `KIT.cubo(tl, n, t, "CRM", {x, y, tam, tono, entrada:"cuelga"|"cae"|"sube"|"gira"})` cubo 3D con rótulo → `{arriba, abajo}`
- `KIT.kanban(tl, n, t, {columnas:[["Prospectos",[["Lucía Méndez","$4.200"]]]], cubo:"CRM", mover})` tablero isométrico, el cubo se conecta a las tarjetas y una avanza de columna
- `KIT.confirmado(tl, n, t, {nombre, texto, monto})` acercamiento a una tarjeta con check · `KIT.flujo(tl, n, t, [["Formulario","documento"],["IA","engranaje"],["WhatsApp","chat"]], {cubo:"n8n"})` nodos tipo n8n que un paquete recorre
- `KIT.documentos(tl, n, t, {cubo:"ERP", factura:["F-2087","$18.500"], registros:["REG-1076","REG-1042 · Grupo Andes"]})` centro ERP con factura, inventario, registros y sello
- `KIT.pantallas(tl, n, t, {app, web, cubo, filas})` celular y ventana web en perspectiva conectados a un cubo
Ejemplo: `hyperframes/ejemplo-tanda4.html`. Mezcla escenas claras con las oscuras del resto del KIT; no las uses todas en un mismo video.

Cada escena usa al menos un componente grande y un titular; encima van tus propios elementos. No repitas los mismos componentes del video anterior: combina y cambia entradas y estilos.
Ejemplo completo: `hyperframes/ejemplo-kit.html`. Los textos que no caben se achican solos; si una escena queda casi vacía o un texto se sale, la validación lo devuelve.
