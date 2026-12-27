# Implementaciones audiovisuales recuperadas

## Lemo-Opuscar

| Demo | Código reutilizable |
| --- | --- |
| [Microgame Frenzy](lemo-opuscar/styles/microgame/demo/index.html) | `film.js` y `timeline.js` sincronizan acciones y cortes con el compás. `g_swiss.js` congela y reencuadra el impacto para repetirlo en cámara lenta. `glpass.js` y `g_*.js` alternan tratamientos Canvas 2D y WebGL. |
| [Scale Zoom Explainer](lemo-opuscar/styles/flat-space-explainer/demo/index.html) | `film.js` y `scenes.js` encadenan escalas en SVG. `flat.js` aporta máscaras y capas; `orbi.js` interpola poses. `filmEvents()` expone las marcas del montaje. |
| [Color-Coded Mechanism](lemo-opuscar/styles/precise-mechanism/demo/index.html) | `gears.js` genera geometría, `physics.js` resuelve el movimiento y `film.js` coordina la vista explotada, la cámara y las revelaciones de color. Usa el Three.js instalado en Fábrica 13. |

Para probarlos, serví la raíz de Fábrica 13 por HTTP local (`./.venv/Scripts/python.exe -B -m http.server 8787 --bind 127.0.0.1`) y abrí el `index.html` del demo bajo esa URL. En consola, esperá `window.READY` y usá `await window.render(t)` con segundos locales del beat. `window.DUR` es la duración y `window.EV` contiene las marcas para acciones, sonido y montaje. Pasá ese tiempo desde el reloj de la composición que uses.

[Core compartido](lemo-opuscar/core/) incluye interpolación y ruido con semilla (`lib.js`), composición CRT por capas, pases Three.js, síntesis de foley y cuerdas a 48 kHz y el sampler. Las mezclas originales están en los demos. El código de audio requiere SciPy y, para el sampler y las mezclas, SoundFile y soxr. La mezcla de Microgame también usa librosa. Las voces WAV no están publicadas en el árbol de código. Los bancos de instrumentos tienen licencias propias y quedan fuera de esta copia. Para consultar el sampler sin descargas, usá `LEMO_FETCH=0`.

Código MIT y créditos originales junto a cada demo. Se ajustaron los imports de Microgame para servirlos desde la raíz y se reutilizó Inter entre demos. Los dos demos con rótulos en chino usan la fuente de sistema Microsoft YaHei, ya que los binarios Noto de esos demos no están en el árbol. Las fuentes OFL recuperadas son Architects Daughter, Gochi Hand, Inter, Jost, IBM Plex Mono, Lilita One, Silkscreen, Titan One y VT323. [Fuente de Lemo-Opuscar fijada](https://github.com/lemomo-ai/lemo-opuscar/tree/439b98af08b04400f8fd8a8dd19cd773c0c96532) · [Licencia Lemo](lemo-opuscar/LICENSE) · [Google Fonts fijado](https://github.com/google/fonts/tree/1179807583d55291a13604e30b6affd988d08bb4/ofl)

## HyperFrames Registry 0.9.104

- [Beat Freeze Cut](hyperframes-registry/compositions/beat-freeze-cut.html) concentra congelado, impacto y corte en un beat. [Camera Dolly Zoom](hyperframes-registry/compositions/camera-dolly-zoom.html) preserva la escala del sujeto mientras cambia la perspectiva de los planos de fondo.
- [Icon Morph Beat](hyperframes-registry/compositions/components/icon-morph-beat.html) interpola trazados SVG compatibles y remata el cambio con un pulso. [Match Cut](hyperframes-registry/compositions/components/match-cut.html) corta entre dos composiciones que comparten un ancla visual. [Bottom Up Letters](hyperframes-registry/compositions/components/bottom-up-letters.html) divide texto y deja su entrada escalonada al timeline maestro.

Montá los cuatro archivos con timeline mediante `data-composition-src`, su `data-composition-id` y los tiempos del host. Para Bottom Up Letters, lo integrás como fragmento tras el texto y animás sus spans en el timeline del host según el comentario del componente. Los ejemplos apuntan al GSAP instalado en la raíz al servir la biblioteca. Si copiás un bloque a un capítulo con su propio directorio de servicio, apuntá al `gsap.min.js` del capítulo y, para Beat Freeze Cut, al Inter del capítulo. Se diferenciaron los IDs de dos componentes y se fijó en CSS la opacidad inicial de Match Cut. [Registry oficial fijado](https://github.com/heygen-com/hyperframes/tree/v0.9.104/registry) · [Apache-2.0](hyperframes-registry/LICENSE)
