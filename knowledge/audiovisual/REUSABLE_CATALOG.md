# Catálogo Compacto de Reutilización Inteligente (Fábrica 13)

Consultá el índice (o `f13_tool.py catalog --kind resources|demos|libs|registry|components --query "<tema>"`) cuando necesites resolver una función audiovisual concreta. Reutilizá implementaciones que sirvan a la acción, la legibilidad o el ritmo de la escena. La [memoria creativa](CREATIVE_MEMORY.md) registra en qué contextos funcionaron y qué defectos se observaron. Elegí con total libertad qué herramientas cumplen mejor la narrativa y la calidad visual, sin cuotas mínimas ni máximos artificiales.

> **Regla de Solo Lectura para Hardlinks:** todos los archivos compartidos vinculados mediante hardlink NTFS (`f13_base.css`, `f13_cinema.js`, fuentes `.woff2`, `gsap.min.js`, assets de `flow_assets/`) deben tratarse estrictamente como **solo lectura**. Si un capítulo necesita modificar cualquiera de ellos, **eliminar el enlace y crear primero una copia independiente** dentro de ese capítulo.

| Si el beat necesita… | Punto de partida local |
| --- | --- |
| Hacer legible un gesto, una reacción o un contacto | Para agarrar, apoyar el pie o anticipar un salto, `F13Motion.twoBone(origen, objetivo, largo1, largo2, sentido)` devuelve articulación y extremo para SVG, Canvas o DOM. Para poses o actuación, consultá `remotion/src/components/motion/procedural/CharacterScenes.tsx` o las referencias de interpretación. El [estilo stick-explainer](lemo-opuscar/styles/stick-explainer/STYLE.md) sirve cuando la simplificación hace más clara la acción. |
| Dejar una estela o mostrar profundidad | `F13Motion.sampleTrail(t, retardos, estadoEn)` evalúa posiciones anteriores sin historial. Combiná pocas siluetas con opacidades decrecientes, o usá parallax por capas como en [flat-space-explainer](lemo-opuscar/styles/flat-space-explainer/DEMO.md). |
| Convertir un objeto en otro o continuar un gesto entre planos | GSAP `MorphSVGPlugin`, `Flip` y un ancla persistente con `F13Cinema.getWorldAnchor`. Para matte en React, `remotion/src/components/LumaMatteTransition.tsx`. |
| Destacar una palabra, sumar textura o simular un choque | `SplitText` o `remotion/src/motion-system/KineticTypography.tsx`, grano cacheado de F13Cinema o `TextureOverlayLayer.tsx`, y Matter.js con paso fijo y estados precalculados para seek. |
| Ilustrar un plano o transición y exportarlo localmente en CPU | [Ilustración raster y clips por fotograma](#ilustración-raster-y-clips-por-fotograma). Usa Pillow, NumPy y FFmpeg ya instalados. |

Para un scaffold continuo modular usá `scaffold-composition --episode <dir> --lib three --lib rough --gsap-plugin SplitText` (o `scaffold-chapter --all` para capítulos). Ambos enlazan por defecto `f13_cinema.js`, `f13_motion.js`, `f13_craft.js` y `plan_context.js` (más cualquier `--lib` pedido en `assets/libs/`). Consultá demos ejecutables con `f13_tool.py catalog --kind demos --query "<tema>"`, librerías con `--kind libs` y bloques locales/CLI de Registry con `--kind registry`.

[Implementaciones recuperadas de Lemo-Opuscar y HyperFrames Registry 0.9.104](IMPLEMENTACIONES_RECUPERADAS.md).

## 1. Kit Cinematográfico y Artesanal HyperFrames (`assets/f13_kit/`)
Se enlaza automáticamente en `< 1 s` mediante `scaffold-composition --episode <dir>` (composición continua modular en `compositions/main/scenes/*.js`) o `scaffold-chapter --episode <dir> --all` (capítulos):
- **`assets/f13_kit/f13_base.css`**: `@fontsource` offline (`Space Grotesk`, `Inter`, `JetBrains Mono`, `Playfair Display`), lienzo `1920×1080`, capas `#media-layer` / `#scene-canvas` / `#overlay-layer` y subtítulos `#sub-layer` / `#sub-box` (54 px, dark/daylight, contraste `>= 7:1`, karaoke por palabra).
- **`assets/f13_kit/f13_craft.js` (`window.F13Craft`)**: capa audiovisual artesanal determinista adaptada a 16:9:
  - **Dibujo orgánico, luz, sombras y materiales cacheados**: `drawCurve` (`Path2D`), `drawOrganicPoly`, `linearGrad`, `radialGrad`, `drawSoftGlow`, `drawVolumetricShaft`, `drawProjectedShadow`, `getMaterialPattern` (`paper`, `linen`, `wood`, `stone`, `concrete`, `halftone`, `chalk`), `drawSurfaceTexture`, `drawAtmosphereDust`.
  - **Personajes articulados y manos**: `drawCharacter` (respiración, postura, sombrero/capucha volumétrica, expresiones/mirada/parpadeo/boca, IK de dos huesos y retorno de anclas de agarre) y `drawHand` (mano orgánica Bezier con `grip` variable).
  - **Escenarios 2.5D y profundidad**: `createStage3D` (`project`, `drawWorldPoly`, `drawWorldBox` con iluminación por cara y texto español en perspectiva) y `drawBackdropStage` (`warm_room`, `dark_studio`, `editorial_paper`).
  - **Animación de capas Flow y parallax**: `drawFlowLayer` (máscara suave/elipse/redondeada, respiración, balanceo, sombra proyectada, *rim light* y tinte) y `drawParallaxScene` para evitar placas estáticas planas.
  - **Continuidad**: `monotoneTrack`, `dampSpring`, `envelope`, `resolveScene`.
- **`assets/f13_kit/f13_cinema.js` (`window.F13Cinema`)**: cámara virtual (`beginCamera`/`endCamera`/`shakeEnvelope`), `drawMediaShot` (solo para placas pictóricas intencionales), `drawSpotlightCone`, `drawGaussianSweep`, `drawContactShadow`, `drawVignette`, `drawFilmGrain`, `drawDepthTitle`, clips de transición (`beginWipeClip`/`beginIrisClip`), `getWorldAnchor`, `initSubtitles` y `mountMasterTimeline`.
- **`assets/f13_kit/f13_motion.js` (`window.F13Motion`)**: `twoBone` (IK 2 huesos) y `sampleTrail` (estelas).
- **Auto-exportación**: `scaffold-*` exporta `assets/subtitles_data.js` (desde `episode_words.json` en modo continuo o `chXX_words.json` en capítulos), `assets/plan_context.js` (`window.__F13_PLAN` desde `art_bible.json` + `storyboard.json`) y enlaza `flow_assets/` por hardlink NTFS (`0 B`, solo lectura).

## 2. Componentes Remotion por función (`remotion/src/`)
Considerá **Remotion** (`--crf=22 --concurrency=2`) cuando aporte composición React, integración de clips autorizados o componentes existentes.
- **Recursos según la tarea:**
  - `components/LumaMatteTransition.tsx` y `motion-system/Transitions.tsx` (transiciones orgánicas de escena).
  - `components/TextureOverlayLayer.tsx` y `components/DuotoneBrollLayer.tsx` (atmósfera, textura y tratamiento de planos Flow/B-roll).
  - `components/ImpactFxOverlay.tsx` y `components/CinematicCodeFx.tsx` (énfasis cinético e insertos técnicos).
  - `motion-system/KineticCaptionSystem.tsx` + `motion-system/captionEngine.ts` + `components/ReiniciaBoxSubtitles.tsx` (subtítulos por palabra).
  - `remotion/src/trio.ts` y `remotion/src/semantic-fidelity.ts` (identidad del trío y verificación de negaciones).
- Elegí plantillas, rigs y gráficos por la acción que deben comunicar y por la continuidad visual de la pieza.

## 3. Referencias Oficiales, SFX y Fuentes (Sin Releer Catálogos Completos)
- **Referencias 3D de personajes canónicos (`assets/references/index.json`):** preservá su identidad cuando aparezcan, con el motor elegido para el encargo.
  - `EL_HOY` (`#00F5D4` verde agua, protagonista habitual): `ref_03_20261116_025802_f8f968dc.webp`
  - `EL_AHORA` (`#FFD60A` amarillo, impulso): `ref_01_20261116_025802_e5aa3b64.webp`
  - `EL_MANANA` (`#9D4EDD` violeta, promesa futura): `ref_02_20261116_025802_5c6c24c0.webp`
- **SFX verificados (`remotion/public/sfx/`, 115 comerciales + 11 procedurales `procedural:*`):**
  - Usar `scripts/f13_tool.py catalog --kind sfx --verified-only --query "<palabra>"` solo con consultas acotadas (ej. `door`, `air`, `paper`, `tick`, `whoosh`) en vez de volcar los 115 archivos al contexto.
- **Fuentes locales (`node_modules/@fontsource/`):** `space-grotesk`, `inter`, `jetbrains-mono`, `playfair-display`, `anton`, `bebas-neue`, `poppins` (las 4 primeras se enlazan con `scaffold-chapter`; las demás se copian/enlazan desde `node_modules/@fontsource/<familia>/files/*.woff2` cuando el estilo lo pida).
- **Bloques HyperFrames Registry (`hyperframes-registry`):** ~450 bloques y componentes editables (`catalog --query "<en inglés>" --json` y `add <nombre>`), útiles para transiciones, cámaras, shaders, tipografía cinética, gráficos, UI y overlays sin rehacerlos desde cero.

## 4. Librerías Locales Ejecutables (`node_modules/`) y Recetas Probadas
Todas ya instaladas en la raíz (copiar o enlazar al `assets/` del capítulo; cero CDNs, cero instalaciones extra) y adaptables con reloj determinista `render(t)` (`mulberry32`, cero `Math.random()`/`rAF`):
- **GSAP 3.15.1 + plugins bonus (`node_modules/gsap/dist/`):** `gsap.min.js`, `SplitText.min.js` (tipografía cinética real y por carácter), `DrawSVGPlugin.min.js` (trazado vectorial y trazos luminosos), `MorphSVGPlugin.min.js` (metamorfosis de formas y letra↔símbolo), `MotionPathPlugin.min.js` (trayectorias curvas), `CustomEase.min.js`, `CustomBounce.min.js`, `CustomWiggle.min.js`, `ScrambleTextPlugin.min.js`, `Physics2DPlugin.min.js`, `Flip.min.js` (reordenamiento espacial continuo), combinables con `SVG <textPath>` y CSS 3D (`perspective` + `preserve-3d`).
- **3D / WebGL / Shaders (`node_modules/three/build/` + `node_modules/three/examples/jsm/`):** `three.module.js` + `three.core.js` (`preserveDrawingBuffer: true`, `dpr: 1`, `uniforms.uTime.value = t`, `renderer.render(scene, camera)`). Addons locales disponibles sin instalar nada: `geometries/RoundedBoxGeometry.js`, `geometries/TextGeometry.js`, `loaders/SVGLoader.js` (paths → `ExtrudeGeometry`), `loaders/FontLoader.js`, `lines/Line2.js`, `postprocessing/EffectComposer.js`, `RenderPass.js`, `BokehPass.js` (DoF), `UnrealBloomPass.js`, `OutputPass.js`. *(Sin `.typeface.json` en `examples/fonts`: para texto 3D offline usar `SVGLoader`+`ExtrudeGeometry`, `CanvasTexture` con `@fontsource/*` o capas CSS 3D).*
- **Física rígida 2D (`node_modules/matter-js/build/matter.min.js`):** simular con paso fijo `Matter.Engine.update(engine, 1000 / 30)` sin `Runner.run()`, pre-simulando estados clave si se requiere seek aleatorio.
- **Ilustración orgánica a mano (`node_modules/roughjs/bundled/rough.js`):** pasar siempre `{ seed: constante }` (o variar cada 3 frames para *boil* controlado).
- **Datos, curvas y mapas (`node_modules/d3/dist/d3.min.js`) y arte generativo (`node_modules/p5/lib/p5.min.js`):** usar escalas/paths puros en `t` (`D3`: `d3.line()`, `d3.arc()`) o `noLoop()` + `randomSeed`/`noiseSeed` + `redraw()` (`p5`).
- **Recetas y demos Lemo-Opuscar (`knowledge/audiovisual/lemo-opuscar/styles/<slug>/`):** 100 estilos con `STYLE.md` (materiales, color, cámara, pitfalls) y `DEMO.md`, más **3 demos ejecutables completos en `demo/index.html`** (`flat-space-explainer`, `microgame`, `precise-mechanism`) y `core/` (`lib.js`, `post/`, `three/`, `audio/`). Consultalos con `f13_tool.py catalog --kind demos` o `--kind styles` sin copiar historia ni créditos del demo.
- **Evolución incremental:** incorporar brevemente a este índice solo mecanismos ejecutables que demuestren funcionar en producciones reales, sin acumular teoría ni código redundante.

### Ilustración raster y clips por fotograma

[f13_raster.py](../../f13_raster.py) extrae recursos opcionales de los [tres experimentos](../../videos/experimentos_audiovisuales_20261208/arte.py). Usá `beat` y `lerp` para el movimiento, `cubic_path`, `ellipse_arc` y `place` para la geometría, y `plate`, `composite` y `light` para el fondo, las capas y los halos cacheados. Prepará fondos y geometría estática una vez por plano. Dibujá sobre copias de las placas que quieras conservar.

En un script del encargo, importá `f13_raster` con la raíz de Fábrica 13 en la ruta de módulos de Python. Pasá tu función `dibujar(fotograma, segundos)`, que devuelve una imagen Pillow completa del tamaño de trabajo. Elegí `size` por el detalle de la ilustración y, si hace falta, `output_size` por el formato final. Ambos tamaños conservan la misma relación de aspecto.

```python
from f13_raster import render_clip

render_clip(dibujar, salida_mp4, frames=fin - inicio, fps=fps,
            start_frame=inicio, size=tamano_de_dibujo, output_size=tamano_del_montaje)
```

- **Reloj.** `inicio` es inclusivo y `fin` exclusivo. `dibujar` recibe el fotograma global y su tiempo `fotograma / fps`. El MP4 empieza en tiempo cero y dura `(fin - inicio) / fps`. Ubicalo en `inicio / fps` en HyperFrames o en `inicio` con una `Sequence` de Remotion. En Three.js, si usás el clip como textura, sincronizá el tiempo local del video y esperá el seek antes de capturar.
- **Mezcla y entrega.** El MP4 es mudo. Colocá el Foley según ese mismo reloj y usá el `mix-audio` existente para generar `output/audio_master.wav`. Para ensamblar por capítulos, registrá el tramo en `episode_state.json` y guardalo como `chapters/<id>_video.mp4` o indicá `video_mp4` en ese capítulo. `assemble` admite capítulos de distintos motores con la misma resolución de entrega y FPS. Copia los streams de video si verifica su compatibilidad y recodifica cuando hace falta.
- **Dirección.** Elegí el lenguaje por la acción. Probá una revelación por escala, una forma que se ordena con el pulso o un gesto que conecta dos perspectivas. Estas decisiones se pueden adaptar a cualquier motor.

## 5. Mecanismos Ejecutables Complementarios (`R01`–`R10`, Opcionales, Adaptados a 16:9)
Repertorio destilado en [ampliacion_tecnica_avanzada.md §10](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/sources/ampliacion_tecnica_avanzada.md) (no son plantillas obligatorias ni formato vertical):
- **Actuación y continuidad espacial (`R05`).** Cuando el espectador deba seguir un gesto entre obstáculos, usá anclas (`C02` + `getWorldAnchor`), curvas con resortes o un rig articulado si ayuda con los contactos. La cámara (`world -> screen`), la geografía y los reflejos (`scale(1, -0.55)` con máscara alfa o PBR) pueden orientar el recorrido.
- **Revelar espacio y dirigir la mirada (`R09`).** Si el cambio de perspectiva revela información, considerá *push-through*, *dolly-arc*, *whip-pan* o galerías con `preserve-3d`/`Flip`. Para separar figura y fondo, probá DoF (`BokehPass` o desenfoque por capas). Si un objeto merece aislarse, un pedestal y luz focal (`glass-product`, `data-physical` o `drawContactShadow` + `drawSpotlightCone`) pueden ayudar. Usá tipografía extruida (CSS 3D o `SVGLoader` + `ExtrudeGeometry`), curva (`SVG <textPath>` o `CylinderGeometry`) o trazos luminosos (`TubeGeometry`, `Line2` o `DrawSVG` + glow) cuando su forma, profundidad o recorrido comuniquen algo.
- **Complementos narrativos (`R01–R04`, `R06–R08`, `R10`):** ilustración editorial con arco emocional y cromático coordinado (`R01`); redistribución luminosa/social progresiva de cargas y relaciones más allá del contraste binario (`R02`/`R06`); minimalismo arquitectónico con luz focal (`R03`); mutación semántica palabra↔símbolo (`R04`); 1–3 *motifs* evolutivos para continuidad intra-episodio (`R07`); visualización conceptual integrada en escenario solo cuando aporte valor (`R08`); y arcos físicos progresivos acumulación→deformación→ruptura→liberación (`R10`).
