# jdt-contenido (privado)

Agente de contenido de JDT TECHNOLOGICS. Corre en la nube (rutinas de Claude Code) y deja un Reel (MP4 + caption) y un banner (PNG) por ejecución.

- Instrucciones del agente: `INSTRUCCIONES.md`
- Resultados: `videos/`, `banners/`, `borradores/`
- Motor: `render_video.py` (escenas prefabricadas, escena `libre` y `palabras`), `iconos.py` (54 iconos propios), `voz_local.py` (voz en off de respaldo, modelo en `recursos/voz`). Solo se usa la paleta de la marca y el script rechaza escenas libres repetidas.
- Google Drive: desde 2026-11-22 el agente ya no sube nada a Drive; los archivos quedan solo en el repositorio. Si alguna vez lo necesitas a mano desde el PC: `py sincronizar_drive.py`.
- Fuente: Montserrat (SIL Open Font License, ver `recursos/fuentes/OFL.txt`).
- Tendencias (2026-11-18): `tendencias.md` (catálogo de estilos vigentes), `estilos.py` (elige y rota la combinación del día: estilo de video principal y de apoyo, gancho, ritmo y estilo de banner), `tendencias_vivas.md` (hallazgos web de cada ejecución) y `render_banner_html.py` (banners con 9 estilos de moda en la paleta JDT; `render_banner.py` queda de respaldo).
- Notas del revisor y auto-mejora (2026-11-18): el revisor califica cada contenido de 1 a 10 en `calificaciones.md` (tabla `| ID | Nota | Comentario |`). `calidad.py` lee esas notas: lo que saque menos de 7 se rehace como `-v2`/`-v3`, las lecciones quedan en `lecciones.md`, `estilos.py` favorece los estilos mejor calificados y el agente se autocalifica (`calidad_estado.json`) antes de entregar. `python3 calidad.py --pendientes` lista lo que falta calificar.

- Dirección audiovisual y retención (2026-11-21): cada Reel incorpora storyboard de 6–12 beats visuales, hook inmediato, progresión narrativa y payoff. Las familias Motion Graphics, VFX/Tracking, Mixed Media/Collage y efectos con IA se eligen según el tema; no se fuerzan integraciones externas. `retencion.py` valida cobertura temporal, ritmo, hook, cierre y uso coherente de 2–3 familias; `render_html.py` bloquea el render final si el storyboard no pasa. Ejecutar `python3 retencion.py videos/ID.json`; pruebas: `python3 -m unittest discover -s tests`.

- Plan B y promoción (2026-11-22): `recolector.py` devuelve `temas_propios_jdt` (15 dolores del cliente ideal con su servicio JDT, sin fuente externa). Si ninguna noticia sirve o no se puede verificar, el agente usa uno de esos temas y nunca termina sin Reel y banner. Todo contenido debe nombrar el servicio JDT, llevar CTA y mencionar @technologicsjdt (punto 9 de INSTRUCCIONES.md).

- Crecimiento (2026-11-29): una ejecución al día. `mezcla.py` reparte los Reels en 70 % útiles (se guardan), 20 % detrás de cámaras y 10 % venta; el banner es un consejo guardable con un tema distinto al del Reel. `caption.py` valida 3–5 hashtags específicos y uno local (límite de Instagram). `metricas_utiles.py` solo toma como evidencia publicaciones maduras con alcance de 30 o más y sin posible pauta, y avisa si se publicó en tanda. Recomendación al dueño: publicar una pieza al día, programada, alternando Reel y banner.

- Oficina de agentes (2026-11-29): la oficina del admin web propone Reels y banners hechos por varios modelos; al aprobarlos, `.github/workflows/oficina-render.yml` corre `oficina_render.py` (voz ElevenLabs o local, motor Pillow, banner HTML) y sube el resultado a main. El worker lee `oficina/temas_jdt.json` (debe coincidir con `recolector.TEMAS_JDT`; lo comprueba `tests/test_oficina.py`).
