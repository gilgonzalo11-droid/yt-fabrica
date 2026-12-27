# AMPLIACIÓN TÉCNICA AVANZADA: CAPACIDADES PRÁCTICAS DE PRODUCCIÓN AUDIOVISUAL DIRECTA PARA GOOGLE ANTIGRAVITY

> **Propósito de este documento:** Complementar la investigación forense anterior (sin repetir el análisis descriptivo de los 22 videos) con investigación verificada sobre los repositorios reales descubiertos, la especificación oficial de **Google Antigravity Skills**, librerías externas adaptables a render determinista, principios creativos adaptativos y una estrategia de integración mínima sin reinventar motores existentes.

---

## 1. AUDITORÍA PROFUNDA DE REPOSITORIOS OFICIALES VERIFICADOS

El hallazgo más importante de esta ampliación es que **no hace falta construir un motor audiovisual propio (Playwright + FFmpeg desde cero)**: el ecosistema actual ya cuenta con frameworks y *Agent Skills* maduros, gratuitos y de código abierto que resuelven el render determinista, la previsualización, la sincronización y el control de calidad cuadro por cuadro.

| Repositorio / Recurso | Estado y Licencia | Qué resuelve sin reinventarlo | Compatibilidad con Google Antigravity |
| :--- | :--- | :--- | :--- |
| **HyperFrames** (`github.com/heygen-com/hyperframes`) | Open-source, **Apache 2.0** (95.7k ★, v0.10.x). Por HeyGen. | Motor HTML/CSS/JS/SVG/Canvas + GSAP -> MP4 determinista, CLI (`init`, `preview`, `render`), transcripción local (`Parakeet`), skills modulares y MCP (`com.heygen/hyperframes`). | **Confirmada oficialmente** en `hyperframes.heygen.com/guides/skills`. Instala directo en `.agents/skills` con `npx skills add heygen-com/hyperframes`. |
| **Lemo-Opuscar** (`github.com/lemomo-ai/lemo-opuscar` / `lemomo-ai.github.io/lemo-opuscar/`) | Open-source (25.3k ★, v2.0.0). Por Lemomo. | Biblioteca de **99 estilos cinematográficos en 15 estaciones**, guías de dirección (`DIRECTOR.md`), técnica (`TECHNIQUE.md`), creación de estilos propios (`MY-STYLES.md`) y scripts de voz/música. | **Probable con adaptación.** Incluye `AGENTS.md` y permite copiar `plugin/skills/lemo-opuscar/` a `.agents/skills`, pero advierte explícitamente que fue diseñado/auditado para Claude y requiere **Git Bash** en Windows. |
| **Remotion + Remotion Skills** (`github.com/remotion-dev/remotion` / `github.com/remotion-dev/skills`) | Fuente disponible (Gratis para individuos y empresas ≤3 personas). | Motor React/TypeScript para composiciones complejas, video incrustado, mapas 3D (`CesiumJS`/`MapLibre`), captions y componentes reutilizables (`Elements`). | **Confirmada / Alta compatibilidad.** Se instala mediante `npx skills add remotion-dev/skills` (estándar abierto `SKILL.md`). |
| **GSAP** (`github.com/greensock/GSAP`) | **100% Gratuito** (licencia estándar libre tras adquisición por Webflow, incluyendo plugins bonus). | Timelines deterministas, easing avanzado, `SplitText`, `MorphSVG`, `DrawSVG`, `MotionPath`, `Flip`. | **Confirmada.** Corre como librería JS dentro de HyperFrames o Remotion sin dependencias de plataforma. |
| **Google Antigravity Skills** (`antigravity.google/docs/skills`) | Documentación oficial vigente. | Estándar abierto de carpetas `SKILL.md` con carga progresiva, límites estrictos de tokens y soporte nativo en App, CLI e IDE. | **Nativa.** Usa `.agents/skills` (proyecto) y `~/.gemini/config/skills` (global). |

---

## 2. INVESTIGACIÓN ESPECÍFICA DE LEMO-OPUSCAR

### Organización de la biblioteca (15 estaciones · 99 estilos)
Lemo-Opuscar no es un generador de plantillas rígidas, sino una **taxonomía de direcciones artísticas ejecutables en código**, organizada por *cómo se ve la imagen* en 15 estaciones:

1. **Edit & Documentary (8):** noticias con subtítulos, *newsreels* de 1920, investigación visual, telestrator deportivo, montaje constructivista.
2. **Painting & Illustration (5):** óleo impasto, acuarela trazo a trazo, crayón, *pen & wash*, lápiz de color científico.
3. **Sketch & Board (7):** pizarra, tiza, marcador, *sketchnote*, dibujo de una sola línea, *stick-figure explainer*.
4. **Traditional Crafts (7):** tinta china (*ink wash*), teatro de sombras, cajas de luz de papel recortado, *ukiyo-e*, vitrales, iluminación dorada.
5. **Print & Printmaking (8):** xilografía, risografía, serigrafía, grabado en cobre, *halftone*, *scratchboard*, *pop art*, collage.
6. **Graphic & Type (8):** *Swiss Motion Graphics*, Art Déco, Bauhaus, títulos de espías de los 60, pictogramas, *scale zoom*, *text flash cuts*, siluetas.
7. **Line Diagrams (8):** *pen plotter*, planos (*blueprints*), infografía isométrica, vistas explotadas, cortes técnicos (*cutaways*), manuales.
8. **Cartoons (6):** anime cel de los 80, *rubber hose* de los 30, sitcom sci-fi, *mid-century*, cómic histórico, paneles manga.
9. **Games (4):** RPG 16-bit, microjuegos, *rhythm game show*, pixel art 2.5D.
10. **Film & Tape (5):** película rayada, cine mudo 1920, doble exposición, VHS *found footage*, terminal CRT ASCII.
11. **Screens & Interfaces (6):** *1-bit dither*, screencast con mascota, keynote oscura, HUD holográfico, apps sobre mesa, película en hoja de cálculo.
12. **Light & Lines (5):** osciloscopio matemático, placa de circuito, líneas de flujo de viento, puntillismo de luciérnagas, tubos de neón.
13. **3D & Miniature (8):** isla isométrica *low-poly*, libro pop-up, diorama Memphis, *tilt-shift*, bloques tipo Lego, render de vidrio.
14. **Instruments & Evidence (8):** rayos X de seguridad, cámara térmica, microscopio, escaneo LiDAR, radar, mesa de luz de archivo, briefing satelital.
15. **Data & Maps (6):** mapa de tránsito, fisicalización de datos, *projection mapping*, *data storytelling*, mapa 3D, simulación de *blobs*.

### Arquitectura técnica y principios extraídos (lo más valioso)
* **Separación estricta de responsabilidades en 3 guías:**
  * `DIRECTOR.md`: narrativa, sonido, ritmo, cámara, actuación y auto-chequeos.
  * `TECHNIQUE.md`: renderizado cuadro por cuadro (Canvas/WebGL/Blender Python), voz (`requirements-voice.txt`), música original desde librerías de samples gratuitos (`requirements-music.txt`) y mezcla con FFmpeg.
  * `styles/<estilo>/STYLE.md`: únicamente la estética y el sonido propios de ese estilo; la historia pertenece al usuario.
* **Protocolo de creación de estilos propios (`MY-STYLES.md`):** introduce una clasificación brillante en 3 niveles para modificar cualquier estilo sin romperlo:
  1. *Seguro de cambiar:* paleta, tipografía, ritmo, sonido, movimientos firma.
  2. *Cambia su carácter:* materiales/renderizado, lógica cromática, gramática de cámara.
  3. *Intocable:* la esencia que define al estilo.
  * Flujo en 5 pasos: planificar (máx. 5 cambios por ronda) -> resumen -> **1 fotograma real lado a lado (original vs. nuevo)** -> demo de 15–30s con auto-revisión -> guardar en `~/lemo-my-styles/`.
* **Organización por producciones independientes:** el repositorio/skill se instala en `~/lemo-opuscar` (compartido), pero **cada película vive de forma independiente en la carpeta desde donde la pediste**.

### Compatibilidad real con Antigravity, Windows y limitaciones
* **Específico de Claude Code:** la instalación por `claude plugin marketplace add` y los comandos `/effort high`. El README advierte explícitamente que fue auditado con Claude y que otros modelos pueden variar en fidelidad estilística.
* **Utilizable en Antigravity:** copiando `plugin/skills/lemo-opuscar/` a `.agents/skills/` (o tomando prestada su arquitectura `DIRECTOR.md` + `TECHNIQUE.md` + `STYLE.md`).
* **Adaptación obligatoria en Windows:** requiere **Git Bash** (para ejecutar `scripts/setup.sh`), **Node 20+**, **FFmpeg 7+** (ojo: versiones 6.x fallan) y **Python 3.11+ / `uv`**.
* **Limitaciones verificadas:** (a) tarda 30–60 minutos por película y consume alto volumen de tokens; (b) 3 estilos (`Manga Panels`, `Text Flash Cuts`, `Comic History Cartoon`) **no funcionan sin generador de imágenes externo**.

---

## 3. INVESTIGACIÓN ESPECÍFICA DE HYPERFRAMES

HyperFrames (`github.com/heygen-com/hyperframes`, Apache 2.0) es actualmente la pieza de ingeniería más directa y madura para que **Google Antigravity** produzca videos sin construir un motor propio.

### Arquitectura y capacidades verificadas
* **Sin React obligatorio:** convierte directamente **HTML, CSS, JavaScript, SVG, Canvas, WebGL y medios** con animaciones *seekables* (especialmente **GSAP**) en MP4 determinista cuadro por cuadro mediante Chromium headless (`chrome-headless-shell`) y FFmpeg.
* **CLI completo para agentes:**
  * `npx hyperframes init` (estructura mínima de proyecto).
  * `npx hyperframes preview` (previsualización local interactiva).
  * `npx hyperframes render` (exportación determinista a MP4 o GIF).
  * `npx hyperframes skills check` / `npx hyperframes skills update`.
* **Transcripción y utilidades multimedia integradas:** incluye APIs de transcripción local (soporte para **Parakeet** en macOS, Linux y Windows) y utilidades de recorte de fondo (`removeBackground`) y análisis de medios.
* **Ecosistema oficial de Skills (`.agents/skills`):**
  * `/hyperframes` *(Core, Gratis)*: contrato de render, ciclo de trabajo, dirección de formato, motion, look, subtítulos, sonido y revisión.
  * `/hyperframes-cli` *(Core, Gratis)*: andamiaje, inspección de frames, edición de timelines y recuperación ante errores.
  * `/remotion-to-hyperframes` *(Gratis)*: porta proyectos de Remotion, Motion Canvas, Lottie, Three.js, p5.js, Manim o Blender a HyperFrames verificando cuadro por cuadro.
  * `/reverse-any-video` *(Marcada **HyperFrames Pro** en la guía de HeyGen; código de la skill bajo Apache 2.0)*: reconstruye cualquier video de referencia (motion graphics, talking head, live action o IA) como proyecto editable verificado frame a frame contra el original.
  * `/style-sampling` *(Marcada **HyperFrames Pro**)*: genera variantes en 5 estilos probados.
  * `/figma` y `/slideshow` *(Gratis)*: importa tokens/frames de Figma como estados animados o crea presentaciones navegables.
  * **Skills comunitarias (`hyperframes-community-skills`):** `camera-3d-captions`, `vox-explainer`, `p5-paint-animation`, `prod-by-claude`, `duo`.

### Compatibilidad real con Google Antigravity
**Confirmada al 100% por HeyGen.** El instalador oficial (`npx skills add heygen-com/hyperframes`) incluye **Antigravity** en su selector interactivo e instala las *Core Skills* directamente en `.agents/skills` del proyecto (también soporta `~/.gemini/config/skills`). Además, el repositorio incluye `gemini-extension.json` y el servidor MCP `com.heygen/hyperframes`.
* **Requisitos verificados:** **Node.js 22+** (más estricto que Opuscar) y **FFmpeg** actual en el `PATH` de Windows.

---

## 4. DESCUBRIMIENTO DE COMPONENTES Y LIBRERÍAS EXTERNAS (ADAPTACIÓN DETERMINISTA)

Más allá de los 18 componentes básicos de la primera investigación, el agente puede incorporar librerías del ecosistema web, *creative coding*, videojuegos y visualización científica.

### Regla de oro para renderizado determinista en video
Cualquier librería interactiva diseñada para web usa `requestAnimationFrame`, `Date.now()` o `Math.random()`. Para que funcione sin parpadeos ni desincronización en **HyperFrames** o **Remotion**, Antigravity debe aplicar 3 reglas de adaptación:
1. **Reloj inyectado:** desactivar el loop automático de la librería y avanzar la simulación manualmente en función de `t = frame / fps` (pasos fijos `dt = 1 / fps` en motores físicos).
2. **Aleatoriedad con semilla fija (PRNG):** reemplazar `Math.random()` por un generador determinista (ej. `mulberry32(seed)`) para que el frame `N` sea idéntico en cualquier render.
3. **Carga sincrónica de recursos:** esperar `document.fonts.ready` e imágenes/SVG decodificados antes de capturar el frame `0`.

### Catálogo ampliado de librerías verificadas (todas gratuitas / open-source)

| Categoría audiovisual | Librería / Recurso | Licencia | Uso práctico en video | Cómo adaptarla a render determinista |
| :--- | :--- | :--- | :--- | :--- |
| **Motion Graphics & SVG** | **GSAP 3** (`gsap.com`, incluye `SplitText`, `MorphSVG`, `DrawSVG`, `MotionPath`, `Flip`) | Gratis (Webflow) | Timelines complejos, morfología SVG, texto por carácter/palabra, trazados. | `gsap.timeline({ paused: true })` + `tl.seek(t, false)`. Nativo en HyperFrames. |
| **Ilustración estilo mano / pizarra** | **Rough.js** (`roughjs.com`) | MIT | Gráficos, cajas, flechas y diagramas con trazo orgánico dibujado a mano (estilo `V04`, `V15`, Opuscar Sketch). | Pasar siempre `{ seed: constante }` en cada forma para evitar temblor aleatorio (o cambiar `seed` cada 3 frames para efecto *boil* de animación tradicional). |
| **Física 2D rígida y colisiones** | **Matter.js** (`brm.io/matter-js`) | MIT | Bloques que caen, balanzas reales, destrucción de obstáculos (`V21`), gravedad de likes (`V01`). | No usar `Runner.run()`. Ejecutar `Matter.Engine.update(engine, 1000 / fps)` exactamente una vez por frame desde el frame 0. |
| **3D, Partículas y Shaders** | **Three.js** (`threejs.org`) / **OGL** (`github.com/oframe/ogl`) | MIT | Nubes de partículas 3D (`V09`), dioramas, cámaras orbitales, *post-processing* (bloom, aberración cromática). | Actualizar `uniforms.uTime.value = t` y llamar `renderer.render(scene, camera)` por frame. Usar `preserveDrawingBuffer: true`. |
| **Visualización de datos y mapas** | **D3.js** (`d3js.org`) / **MapLibre GL JS** (`maplibre.org`) | ISC / BSD-3 | Gráficos estadísticos precisos, *bar chart races*, rutas geográficas y mapas vectoriales (estilo Opuscar Station 15 / Remotion Maps). | Usar escalas y generadores de path de D3 (`d3.line()`, `d3.arc()`) como funciones puras del tiempo `t`. |
| **Diagramas y arquitectura** | **Mermaid.js** / **Dagre** / **Elkjs** | MIT / EPL | Organigramas, flujos técnicos, redes de nodos animados automáticamente desde texto. | Pre-calcular layout una sola vez en init y animar nodos/aristas con GSAP `DrawSVG`/opacidad. |
| **Animación vectorial y personajes** | **Lottie-web** (`airbnb.io/lottie`) / **Rive** (`rive.app`) | MIT | Personajes articulados, micro-interacciones y ciclos de caminata vectoriales complejos. | En Lottie: `anim.goToAndStop(frame, true)` sincronizado al frame exacto. |
| **Creative Coding y Arte Generativo** | **p5.js** (`p5js.org`) / **Canvas-Sketch** | LGPL / MIT | Pintura procedural, campos de flujo (*flow fields*), patrones Truchet (`V09`), acuarela. | Usar `noLoop()`, fijar `randomSeed(42)` y `noiseSeed(42)`, y llamar `redraw()` al avanzar `t`. |
| **Tipografía experimental y morfing** | **OpenType.js** (`opentype.js.org`) / **Flubber** (`github.com/veltman/flubber`) | MIT | Convertir texto en paths SVG editables, deformar letras en íconos y viceversa. | Interpolar paths pre-calculados con `flubber.interpolate(pathA, pathB)(progress)`. |
| **Sonido procedural en navegador/Node** | **Tone.js** (`tonejs.github.io`) / **Python `numpy`+`scipy`** | MIT / BSD | Síntesis de *whooshes*, *pops*, *risers*, acordes minimalistas y pulsos sincronizados al BPM sin copyright. | En Tone.js usar `Tone.Offline(() => { ... }, duration)` para exportar WAV determinista antes de mezclar con FFmpeg. |

---

## 5. BRECHAS IDENTIFICADAS Y CAPACIDADES FALTANTES

Al revisar la investigación anterior frente a lo descubierto en **Lemo-Opuscar** y **HyperFrames**, se detectan 5 capacidades que faltaban y que elevan el techo de calidad de Antigravity:

1. **Pre-verificación de 1 Style Frame antes de animar todo:** en lugar de programar 60 segundos a ciegas y descubrir errores al final, Antigravity debe poder renderizar **1 solo fotograma representativo** (patrón de `MY-STYLES.md` en Opuscar) para validar paleta, tipografía y composición antes de invertir tiempo en renderizar toda la secuencia.
2. **Búsqueda y adaptación dinámica de componentes:** no limitar al agente a una lista cerrada de 18 componentes. Si un tema pide un mapa topográfico, una simulación física de dominós o un osciloscopio, el agente debe saber elegir e instalar la librería especializada (`Matter.js`, `D3.js`, `Rough.js`, `Three.js`) solo dentro de la carpeta temporal de ese video.
3. **Inspección temporal de movimiento (no solo fotogramas estáticos):** una hoja de contacto (*contact sheet*) valida composición y texto, pero no detecta saltos de velocidad (*seam jumps*). Como hace HyperFrames en sus skills recientes (*seam-gate*), el agente debe verificar también **secuencias de 3–5 frames consecutivos** en transiciones clave cuando haya dudas de fluidez.
4. **Limpieza y normalización de audio (LUFS):** más allá de mezclar con `amix`, aplicar `loudnorm` en FFmpeg (`I=-14:TP=-1.5:LRA=11`) garantiza volumen competitivo en Shorts, Reels y TikTok.
5. **Reutilización de `reverse-any-video` conceptual:** cuando el usuario entregue un video de referencia, descomponerlo en timestamps, paleta, tipografía y curvas antes de crear una versión original adaptada al nuevo tema.

---

## 6. CORRECCIÓN DE RESTRICCIONES CREATIVAS: DE REGLAS RÍGIDAS A PRINCIPIOS ADAPTATIVOS

Las reglas estrictas del primer informe funcionaban bien para *explainers* virales tipo TikTok, pero **asfixian otros géneros audiovisuales**. A partir de ahora, Antigravity debe operar con **principios adaptativos basados en el propósito del encargo**:

| Dimensión | Regla rígida anterior (obsoleta) | Principio adaptativo correcto para Antigravity |
| :--- | :--- | :--- |
| **Narración (Voz)** | Obligatoria (*Audio-First* siempre). | **Según género:** obligatoria en *explainers* y ensayos; **omitirla** en storytelling visual mudo (`V08`), *showreels* cinéticos (`V09`) o piezas puramente musicales/tipográficas, donde el reloj lo gobierna el **BPM de la música**. |
| **Subtítulos** | Siempre activos en bloques de 2–4 palabras. | **Solo si hay voz** (o para reforzar lectura sin sonido en redes). En piezas de tipografía cinética pura (`V09`, `Swiss Motion`), el texto *es* la escena: duplicarlo con subtítulos arruina el diseño. |
| **Movimiento de cámara** | Movimiento constante cada ≤1.5s. | **Contraste dinámico:** la cámara activa da energía en ritmo rápido (`V13`), pero la **quietud deliberada** en plano fijo (`V08`, `V21` en pausa dramática) genera tensión, autoridad y descanso visual. |
| **Curvas de animación** | Prohibido `linear`, preferir rebotes/elásticos. | **Personalidad física acorde al tema:** `back.out` / `spring` para tono ágil o lúdico; `expo.out` / `power3.out` para precisión técnica o minimalismo sobrio; `linear` **sí es correcto** en cintas continuas, relojes, lluvias, escaneos de radar y rotaciones constantes. |
| **Densidad de texto** | Máximo 4 palabras por escena. | **Guía, no ley absoluta:** excelente para *hooks* y metáforas visuales (`V17`), pero inaplicable en simulaciones de chat (`V11`), código fuente (`V07`), fichas científicas (`V05`) o documentos periodísticos (Opuscar Station 01). |
| **Personajes y estilo** | Replicar siluetas/stickmen de las referencias. | **Originalidad por defecto:** usar personajes solo si hay conflicto humano o identificación; preferir geometría pura, datos, interfaces, física o tipografía cuando comuniquen mejor el concepto. |

---

## 7. ESTRATEGIA DE TRANSFERENCIA OPERATIVA A GOOGLE ANTIGRAVITY

### Límites oficiales verificados de Antigravity Skills (`antigravity.google/docs/skills`)
Para que las skills funcionen sin ser truncadas ni expulsadas de memoria, el diseño debe respetar los límites reales del runtime de Antigravity:
* **Ubicación:** `.agents/skills/<nombre-skill>/` (proyecto, estándar por defecto; `.agent/skills` se mantiene por retrocompatibilidad) o `~/.gemini/config/skills/` (global).
* **Techo por lectura de archivo:** **800 líneas o 45 KiB**.
* **Techo de cuerpo precargado:** **24 KB** (lo que exceda se trunca desde abajo).
* **Presupuesto global de personalización:** **20,000 tokens** compartidos entre todas las skills activas, subagentes, workflows y herramientas MCP (evita instalar decenas de skills innecesarias; mantén `description` concisa y ≤1,024 caracteres).
* **Buenas prácticas oficiales:** mantener `SKILL.md` debajo de **500 líneas**, mover detalles profundos a `references/` (un solo nivel de profundidad), usar **disparadores negativos** (`Don't use for...`) en el YAML y empaquetar lógica repetible en `scripts/` ejecutados como caja negra (`--help`).

### Estrategia de integración mínima (sin duplicar funcionalidades)
En lugar de crear un monstruo de 13 archivos redundantes, la arquitectura óptima en Antigravity combina **1 motor instalado + 1 skill propia liviana de dirección creativa**:

1. **Usar directamente (sin modificar):**
   * **HyperFrames Core Skills** (`npx skills add heygen-com/hyperframes` -> elegir *Core Skills* + *Antigravity*). Te da gratis el motor HTML/CSS/SVG/Canvas/GSAP -> MP4, CLI, previsualización y validación de frames.
   * *(Opcional, solo si necesitás React/mapas 3D)* **Remotion Skills** (`npx skills add remotion-dev/skills`).
2. **NO instalar entero por defecto (solo consultar o extraer ideas):**
   * **Lemo-Opuscar:** ocupa muchos tokens si se carga completo y está optimizado para Claude + Git Bash. Conviene tenerlo clonado aparte como **biblioteca de consulta visual** o copiar únicamente los 2–3 `STYLE.md` que realmente te gusten.
3. **Crear 1 sola Skill propia complementaria (`.agents/skills/creative-video-director/`):**
   Aporta exactamente lo que HyperFrames *no* trae de fábrica: tu criterio editorial, principios adaptativos de los 22 videos, selección de librerías externas (`Rough.js`, `Matter.js`, `Three.js`, `D3.js`), pipeline de voz gratuita (`edge-tts` + `faster-whisper`) y mezcla de audio profesional (`loudnorm` + SFX procedurales).

```text
.agents/skills/
├── hyperframes/                      # Instalada oficial (npx skills add heygen-com/hyperframes)
├── hyperframes-cli/                  # Instalada oficial
└── creative-video-director/          # Tu skill propia liviana (<200 líneas en SKILL.md)
    ├── SKILL.md                      # Enrutador + flujo autónomo + disparadores negativos
    └── references/
        ├── ADAPTIVE_DIRECTION.md     # Principios adaptativos (voz/mudo, cámara, densidad, ritmo)
        ├── MOTION_AND_LIBS.md        # Física de movimiento + cómo adaptar Matter/Rough/Three/D3
        └── AUDIO_AND_QA.md           # Edge TTS + Whisper + SFX Python + loudnorm + QA frames
```

### Ejemplo de `SKILL.md` compatible con los límites oficiales de Antigravity
```markdown
---
name: creative-video-director
description: >-
  Dirige y produce videos terminados en MP4 por encargo independiente usando HyperFrames, GSAP y librerías web/3D, con dirección artística adaptativa, voz opcional (Edge TTS + Whisper), sonido procedural y control de calidad visual. Usar cuando el usuario pida crear un video completo desde una idea o tema. No usar para desarrollar plataformas SaaS, dashboards de video ni apps web interactivas.
---

# Director Creativo de Producción Audiovisual Directa

Cuando el usuario pida un video ("Crea un video sobre X"), trabaja siempre en una **carpeta independiente** (`./prod-<slug>/`) y delega el renderizado determinista a `/hyperframes` (o Remotion si el encargo exige React/video complejo). Tu único entregable es un **MP4 terminado y revisado**.

## Árbol de decisión rápido
1. **¿Lleva voz?** Explicativos/ensayos/psicología -> sí (leer `references/AUDIO_AND_QA.md`). Storytelling mudo, showreel o tipografía musical -> no (sincronizar al BPM).
2. **¿Qué estética encaja mejor?** Elige libremente según el tema (Dark Minimal, Editorial Papel, Infografía Color, Sketch con `Rough.js`, Física con `Matter.js`, 3D con `Three.js` o Pop-Up a 12–15 fps). Nunca fuerces una misma plantilla.
3. **¿Necesita librería externa?** Consulta `references/MOTION_AND_LIBS.md` para asegurar reloj determinista (`t = frame/fps`) y `seed` fijo.

## Flujo autónomo (sin pedir pasos manuales al usuario)
1. Define concepto, duración, aspecto (9:16 por defecto para redes, 16:9 si se pide) y estilo en `brief.md`.
2. Si lleva voz: genera `voice.mp3` (Edge TTS) y `transcript.json` (Faster-Whisper) antes de animar.
3. Inicializa el proyecto con `/hyperframes` y diseña el storyboard adaptativo (`references/ADAPTIVE_DIRECTION.md`).
4. **Pre-check de 1 frame:** renderiza 1 fotograma clave para validar composición, contraste y Safe Zones antes de completar todas las escenas.
5. Implementa todas las escenas, integra audio/SFX normalizados (`-14 LUFS`) y renderiza el MP4.
6. Extrae fotogramas clave (y transiciones críticas), inspecciónalos visualmente, corrige cualquier fallo y entrega el `final.mp4`.
```

---

## 8. VALIDACIÓN LOCAL Y COMPROBACIONES MÍNIMAS EN WINDOWS

Antes de encargar el primer video, Antigravity (o vos en PowerShell) debe ejecutar estas **5 comprobaciones mínimas** para verificar el entorno real en Windows:

```powershell
# 1. Verificar versiones mínimas (Node >= 22 para HyperFrames; FFmpeg >= 7 para Opuscar/audio; Python >= 3.11)
node -v
ffmpeg -version | Select-Object -First 1
python --version

# 2. Verificar paquetes Python gratuitos de voz, alineación y SFX
python -c "import edge_tts, faster_whisper, numpy, scipy, PIL; print('Python audio/QA OK')"

# 3. Instalar HyperFrames Core Skills en la carpeta del workspace de Antigravity
npx skills add heygen-com/hyperframes
# -> En el selector interactivo elegir: "Core Skills" y "Antigravity"

# 4. Verificar que Antigravity detecta la skill (abrir nuevo chat tras instalar)
npx hyperframes skills check

# 5. Prueba de humo (smoke test): crear y renderizar un clip de 3 segundos
npx hyperframes init _smoke_test
cd _smoke_test
npx hyperframes render
```

---

## 9. LIMITACIONES VERIFICADAS Y RECOMENDACIÓN DEFINITIVA

### Limitaciones reales que deben tenerse en cuenta
1. **HyperFrames Pro vs. Open Source:** el framework y las *Core Skills* son Apache 2.0 y 100% gratuitos, pero HeyGen marca `/reverse-any-video` y `/style-sampling` como *HyperFrames Pro* en su documentación (aunque el skill existe en el repo, ciertas capacidades integradas con Studio/modelos pagos requieren suscripción). Para uso 100% gratuito, basta con las *Core Skills* + tu skill propia `creative-video-director`.
2. **Lemo-Opuscar en Antigravity/Windows:** no tiene soporte oficial de primera clase para Antigravity (fue afinado para Claude), exige Git Bash y sus tiempos de ejecución (30–60 min) y consumo de tokens son elevados. Úsalo como referencia estilística o extrae solo estilos puntuales, no como motor principal diario.
3. **Contenido 3D CGI fotorrealista / personajes Pixar:** ningún motor HTML/SVG/Canvas reproduce iluminación cinematográfica de personajes 3D orgánicos. Para eso se requieren clips generativos externos o Blender (`bpy`), usando HyperFrames/Remotion para montaje, ritmo, subtítulos y sonido.

### Recomendación definitiva de entorno (mínima y lista para producir hoy)
1. **Instalar una sola vez en Windows:** `Node.js 22+`, `FFmpeg 7+`, `Python 3.12+` y `pip install edge-tts faster-whisper numpy scipy pillow`.
2. **Instalar HyperFrames Core Skills para Antigravity:** `npx skills add heygen-com/hyperframes` (seleccionando *Core Skills* + *Antigravity*) en tu carpeta de trabajo.
3. **Añadir tu skill liviana `.agents/skills/creative-video-director/`** con las reglas adaptativas, el catálogo de librerías deterministas (`Rough.js`, `Matter.js`, `Three.js`, `D3.js`, `Tone.js`) y el flujo de voz/audio/QA gratuito.
4. **Abrir un chat nuevo en Antigravity** y pedir directamente: *"Crea un video de 45 segundos sobre [tu tema]"*. Antigravity activará `/hyperframes` y `/creative-video-director`, decidirá estética, código, audio y QA, y te entregará el `.mp4` terminado en una carpeta independiente.

---

## 10. AMPLIACIÓN DE MECANISMOS CREATIVOS Y EJECUTABLES (R01–R10 — ADAPTACIÓN A 16:9 LONG-FORM)

> **Alcance y criterio editorial:** Los 10 referentes complementarios (`R01`–`R10`, provenientes de Shorts/TikTok) aportan **mecanismos de creatividad, animación, composición, edición y ejecución audiovisual**, **NO** estructura narrativa, duración, ritmo ni formato para videos largos (`8–20 min`, `1920×1080`). Todas las implementaciones indicadas abajo son **posibilidades técnicas ejecutables** con las librerías y catálogos ya instalados en `C:\Users\Usuario\yt-fabrica`, nunca afirmaciones sobre qué herramientas usaron los autores originales ni estilos/herramientas obligatorias. Una pieza minimalista bien dirigida y actuada puede superar a una compleja: **no confundir calidad con complejidad**.

### 10.1 Matriz de cobertura previa vs. valor incremental (`R01`–`R10`)

Solo se amplía lo que aporta valor ejecutable nuevo, evitando duplicar lo ya cubierto en `V01–V22`, `C01–C18`, `F1–F5`, `LEMO-OPUSCAR`, `F13Cinema`, `hyperframes-registry` y `remotion/src/`.

| Ref. | Eje creativo | Ya cubierto localmente (no duplicar) | Valor incremental incorporado aquí (ejecutable en 16:9) |
| :---: | :--- | :--- | :--- |
| **R01** | **Ilustración editorial expresiva** | `V05`/`C02` microexpresiones; `F3` editorial papel; `RoughJS` con `{ seed }` y *boil*; `MorphSVG`/`MotionPath`; `LEMO-OPUSCAR` `DIRECTOR.md` §9 y estilos `colored-pencil`/`watercolor`/`sketchnote`/`marker-paper`/`scifi-toon`. | Arco emocional continuo del personaje ilustrado acoplado a **transformaciones cromáticas y morfológicas coordinadas** entre personaje y objeto narrativo en el mismo encuadre 16:9. |
| **R02** | **Comparación narrativa luminosa** | `V01`/`V11`/`V21` contraste binario gris/oro; `C01` `drawSpotlightCone`; `C15` partículas `mulberry32`; `F1`; Remotion `SplitShadowMetaphor`/`SwarmToLaserViz`; `LEMO-OPUSCAR` `firefly-pointillism`/`neon-tubes`. | **Redistribución dinámica de luz, carga y objetos simbólicos** entre personajes o decisiones (evolución progresiva de temperatura luminosa y flujo de partículas, más allá del contraste binario estático). |
| **R03** | **Minimalismo cinematográfico** | `F1` espacio negativo; `C01` foco; `C06` trim-path; `C13` `beginCamera`; `C18` continuidad; `V22` orbe guía; `LEMO-OPUSCAR` `flat-space-explainer`/`shadow-puppet`/`silhouette-rhythm`/`printed-long-take`. | **Escenarios arquitectónicos/atmosféricos mínimos con luz focal y escala narrativa** donde el vacío y la trayectoria curva (`MotionPath`) cuentan la historia sin caer en el cliché "fondo negro + línea punteada". |
| **R04** | **Tipografía protagonista** | `SplitText`/`DrawSVG`/`MorphSVG`/`ScrambleText` en `REUSABLE_CATALOG`; `C05` título tras sujeto; tipografía sin subtítulos duplicados (§6); Remotion `KineticTypography`/`ScrambleRevealCard`/`SplitTypography`; `LEMO-OPUSCAR` `swiss-motion`/`spy-titles`; `hyperframes-registry` (`bottom-up-letters`, `canopy-part-title`). | **Transformación semántica palabra↔símbolo/objeto**: la propia tipografía actúa físicamente su sentido (mutación de letra/glifo a forma, tachado/reescritura con `DrawSVG`, tensión física por carácter) dosificada como hito en 16:9. |
| **R05** | **Actuación corporal y storytelling espacial** *(Prioridad alta)* | `C02` esqueleto SVG + `getWorldAnchor`; `V22` ascenso en edificio; `LEMO-OPUSCAR` `DIRECTOR.md` §9, `TECHNIQUE.md` §10 (rig 2.5D), `stick-explainer` (springs), `isometric-picture-book`, `hd-2d`, `neon-tubes` (reflejos); Remotion `WalkingCharacter`/`ProgressStairs`. | **Actuación diegética integral en mundo continuo**: el personaje *vive* la metáfora (esfuerzo, obstáculos, cambios de postura), con **escenarios en perspectiva + reflejos en piso + zonas conceptuales físicas** reveladas por una cámara espacial continua (`world -> screen`). |
| **R06** | **Comparación social visual** | `V05`/`V06`/`V08`/`V11`/`V18` comparativas A vs. B; `C08` balanza; `LEMO-OPUSCAR` `stick-explainer` (multitudes/ripples); Remotion `CrowdSimulation`. | **Evolución acumulativa de atributos, responsabilidades y entorno**: en lugar de split estático, carriles o espacios contiguos en 16:9 donde objetos, postura, espacio vital y paleta se transforman hasta una resolución narrativa. |
| **R07** | **Continuidad estética** | `C18` morph entre escena A y B (`V17` Regla 6); `LEMO-OPUSCAR` `DIRECTOR.md` §3 (*ending that echoes*) y `MY-STYLES.md`; `creative_history.json` (diversidad *entre* episodios). | **Continuidad de identidad intra-episodio (8–20 min)**: sistema de 1–3 *motifs* visuales que reaparecen y mutan de escala/material/rol entre capítulos, variando encuadres y composiciones sin repetir plantillas. |
| **R08** | **Visualización conceptual** | `F2`; `C06`/`C07`/`C08`/`C14`; `D3.js`; `LEMO-OPUSCAR` `dataviz`/`data-physical`/`iso-infographic`/`white-model`; Remotion `AnimatedCurveGauge`/`DistributionCurve`/`RadialProgress`/`TopoJourneyMap`; regla anti-cifras inventadas. | **Fusión diegética personaje + escenario + diagrama** (trayectorias, gráficos circulares/radiales con profundidad y textura en composición horizontal equilibrada) bajo regla explícita: **no convertir automáticamente cada explicación en un gráfico**. |
| **R09** | **Motion Design espacial avanzado** *(Máxima prioridad creativa, opcional)* | `C10` carrusel CSS 3D; `C13` cámara 2D; `C15` partículas; `Three.js` base; `F13Cinema` (`drawContactShadow`/`drawSpotlightCone`); `GSAP` (`DrawSVG`/`MotionPath`/`Flip`); `LEMO-OPUSCAR` `glass-product`/`data-physical`/`white-model`/`paper-popup`/`hd-2d`/`printed-long-take`; `hyperframes-registry` (`cinematic-zoom`, `app-showcase`). | **Caja ejecutable completa 3D/2.5D con lo ya instalado**: tipografía extruida/volumétrica y circular/curva, galerías espaciales, objetos flotantes, pedestales cinematográficos, DoF/enfoque selectivo, trazos luminosos espaciales, transiciones por cámara, objetos específicos reconocibles, pausas visuales intencionales y optimización CPU/GPU local. |
| **R10** | **Metáforas visuales progresivas** | `V01` cadenas/pendiente; `V21` jaula/fractura (`C15`); `V22` sótano/ascenso; `Matter.js` paso fijo; `Physics2DPlugin`/`CustomBounce`/`CustomWiggle`; `V17` Reglas 3–4. | **Arco físico completo de la metáfora** (acumulación → saturación/deformación → quiebre físico → liberación) sincronizado con la evolución de iluminación, temperatura cromática y apertura de encuadre del protagonista. |

---

### 10.2 Recetas ejecutables de alta prioridad: Actuación espacial (`R05`) y Motion Design espacial (`R09`)

#### A. Actuación corporal y storytelling espacial (`R05` — Prioridad creativa alta)
*Principio rector:* el personaje **experimenta la historia dentro del espacio**, nunca queda relegado a "adorno al costado de textos explicativos".
1. **Escenario continuo en coordenadas de mundo (`world -> screen`):** construir el recorrido completo (llanura, rampa, obstáculo, umbral, cima) en un sistema único de coordenadas y desplazar la cámara (`F13Cinema.beginCamera`, CSS 3D o `THREE.PerspectiveCamera`) siguiendo al personaje. El desplazamiento de cámara revela nuevas zonas conceptuales integradas físicamente en la arquitectura del mundo (carteles diegéticos, cambios de nivel, luz que atraviesa un umbral) sin necesidad de cortar escena ni abrir cajas de texto flotantes.
2. **Rig articulado con peso y continuidad postural:** usar jerarquía de nodos SVG (`<g>` por cadera → torso → hombros/cabeza/extremidades) o Canvas 2D con curvas cuadráticas (`LEMO-OPUSCAR` `stick-explainer` / `TECHNIQUE.md` §10: orden abducción→flexión, articulaciones con `damped springs` o curvas GSAP `CustomEase`/`power2.inOut`, nunca cambios bruscos dentro de `if`). Anclar objetos manipulados con `F13Cinema.getWorldAnchor(ctx, x, y)` para empujar, cargar, trepar o soltar sin deslizamientos.
3. **Perspectiva, reflejos en piso y capas de profundidad:**
   - *En Canvas 2D / SVG liviano:* proyectar plano de suelo en trapecio o grilla de fuga; duplicar el dibujo del personaje/escenario invertido en Y (`ctx.scale(1, -0.55)`) bajo una máscara de gradiente alfa descendente + blur sutil o ondas sinusoidales (patrón `LEMO-OPUSCAR` `neon-tubes` / `silhouette-rhythm`), rematado con `F13Cinema.drawContactShadow` para asentar el peso físico.
   - *En Three.js / 2.5D:* plano de suelo con `MeshStandardMaterial` de baja rugosidad o planos recortados con `alphaTest` + sombras reales (`LEMO-OPUSCAR` `hd-2d` / `paper-popup`).

#### B. Motion Design espacial avanzado (`R09` — Máxima prioridad como repertorio opcional)
Todos estos mecanismos son implementables **100% offline** con librerías ya instaladas en `node_modules/` (elegir siempre la técnica más liviana que logre la intención artística):

| Mecanismo espacial (`R09`) | Implementación liviana (CPU rápida: CSS 3D / SVG / Canvas / GSAP) | Implementación 3D real (`Three.js` 0.187 local + `examples/jsm/`) | Receta / referencia local |
| :--- | :--- | :--- | :--- |
| **Cámaras con perspectiva y transiciones por cámara** | Contenedor `perspective: 1100–1600px`, `transform-style: preserve-3d`; animar `translate3d`/`rotateX/Y` en GSAP para *dolly-arc*, *whip-pan* o *push-through* atravesando un marco/objeto al siguiente plano. | `THREE.PerspectiveCamera` interpolada sobre `CatmullRomCurve3` con `lookAt(target(t))` determinista (`t = frame/30`); cambio de escena atravesando geometría o giro orbital. | `F13Cinema.beginCamera`; `LEMO-OPUSCAR` `printed-long-take`; `hyperframes-registry` `cinematic-zoom`. |
| **Tipografía extruida y volumétrica** | Capas DOM/SVG apiladas en Z (`translateZ(-i * 2px)` con sombreado progresivo y bisel frontal) usando fuentes locales `@fontsource/*`, o extrusión isométrica en Canvas 2D. | `SVGLoader` (`examples/jsm/loaders/SVGLoader.js`) → `THREE.ExtrudeGeometry` con bisel (`bevelEnabled: true`) y `MeshStandardMaterial`; o `TextGeometry` (`examples/jsm/geometries/TextGeometry.js` + `FontLoader`) si se provee `.typeface.json` local. *(Nota: `three/examples/fonts` no incluye JSON preinstalado).* | `@fontsource/*`; `LEMO-OPUSCAR` `white-model` / `data-physical`. |
| **Tipografía circular y curva** | `SVG <textPath href="#arc">` animando `startOffset` en GSAP; o letras individuales de `SplitText` dispuestas en anillo CSS 3D (`rotateY(θ) translateZ(R)`). | Texto pintado en `CanvasTexture` transparente envuelto sobre `THREE.CylinderGeometry(..., openEnded: true)` o plano curvado rotando en `t`. | `SplitText.min.js` + SVG nativo. |
| **Galerías espaciales y objetos flotantes** | Planos distribuidos en Z (pasillo, arco, espiral) con `preserve-3d`, flotación determinista desfasada `y + A*sin(t*ω + phase)` y `Flip.min.js` para reordenamientos espaciales continuos. | `PlaneGeometry` / `RoundedBoxGeometry` (`examples/jsm/geometries/RoundedBoxGeometry.js`) con `CanvasTexture`/imágenes locales y `InstancedMesh` si hay muchos elementos. | `C10`; `Flip.min.js`; `hyperframes-registry` `app-showcase`. |
| **Pedestales y presentación cinematográfica** | Base elíptica/cilíndrica con gradiente de estudio + `F13Cinema.drawContactShadow` + `drawSpotlightCone` + reflejo invertido sutil sobre suelo oscuro o neutro. | Plinto cilíndrico/prismático PBR (`MeshPhysicalMaterial` / `MeshStandardMaterial`), luz clave + *rim light* trasera + plano de suelo con desvanecimiento radial (sin línea de horizonte dura). | `LEMO-OPUSCAR` `glass-product`, `data-physical`, `white-model`. |
| **Profundidad de campo (DoF) y enfoque selectivo** | Simulación por plano Z: `filter: blur(k * |z - zFocus(t)|)` en capas DOM/SVG/Canvas, animando `zFocus(t)` en GSAP para *rack focus* sin costo GPU. | `EffectComposer` + `RenderPass` + `BokehPass` (`examples/jsm/postprocessing/`) o shader DoF por CoC (patrón `paper-popup` / `hd-2d`), manteniendo `preserveDrawingBuffer: true`. | `LEMO-OPUSCAR` `paper-popup`, `hd-2d`, `glass-product`. |
| **Trazos luminosos y partículas ambientales** | `DrawSVGPlugin` + `MotionPathPlugin` con `<filter><feGaussianBlur>` o Canvas `globalCompositeOperation = 'lighter'`; partículas por capas de profundidad con semilla `mulberry32` (o `p5.js` con `noLoop()`). | `TubeGeometry` sobre `CatmullRomCurve3` animando `geometry.setDrawRange(0, count)` o `Line2` (`examples/jsm/lines/Line2.js`) + `UnrealBloomPass` selectivo (umbral `> 1.0`); polvo/chispas en `THREE.Points` con profundidad. | `C06`; `C15`; `LEMO-OPUSCAR` `glass-product` (*comet pulses*), `neon-tubes`, `firefly-pointillism`. |
| **Objetos específicos reconocibles y pausas visuales** | Construir siluetas/props detallados del dominio del guion (SVG estructurado, `RoughJS` o Canvas multicapa) en vez de íconos genéricos; frenar la cámara a deriva mínima (`<= 1%` escala en 1.5–3 s) en cada punto focal. | Geometría compuesta específica del tema (no cubos/esferas genéricas); intercalar movimientos orbitales/push con pausas sostenidas de lectura sobre el pedestal o detalle iluminado. | `LEMO-OPUSCAR` `DIRECTOR.md` §7–§8; `V17` Regla 8. |

**Optimización obligatoria para hardware local (Windows sin GPU dedicada):**
1. Elegir **CSS 3D / SVG / Canvas multicapa** cuando la escena no necesite iluminación PBR ni geometría 3D compleja: rinde a `< 5 ms/frame` en CPU y evita cuellos de botella en SwiftShader/ANGLE.
2. En **Three.js**, fijar `devicePixelRatio = 1`, `preserveDrawingBuffer: true`, evitar sombras de mapa gigantes y *post-processing* múltiple en capítulos largos (activar `BokehPass`/`UnrealBloomPass` solo en los planos héroe), usar `InstancedMesh` para grupos de objetos y pre-cachear `CanvasTexture` fuera de `render(t)`.
3. Si un plano 3D/shader pesado se repite o sirve de fondo atmosférico, **prerenderizar el clip o capa** y componerlo luego sobre `#media-layer` (`drawMediaShot` o `<video>` sincronizado) antes del render final `--crf 22 --workers 2`.

---

### 10.3 Complementos ejecutables puntuales (`R01`, `R02`, `R03`, `R04`, `R06`, `R07`, `R08`, `R10`)

- **Ilustración editorial reactiva (`R01`):** vincular variables de estado emocional (`mood: 0..1`) a tres canales simultáneos en GSAP: (1) morfología de postura/rostro/objeto (`MorphSVGPlugin`), (2) trazado o desplazamiento ilustrado (`RoughJS` con `{ seed }` fijo + `MotionPathPlugin`), y (3) temperatura/paleta cromática de fondo e iluminación.
- **Evolución luminosa y comparación social progresiva (`R02` + `R06`):** en vez de congelar un "malo gris vs. bueno oro", modelar transferencia continua de objetos/cargas/luz entre dos o más zonas horizontales (`x` en 16:9) — cada decisión modifica densidad de objetos, postura, espacio disponible y temperatura de foco hasta resolver el contraste narrativo.
- **Minimalismo cinematográfico no cliché (`R03`):** priorizar luz direccional motivada (ventanal, umbral, horizonte, foco rasante), escala del sujeto respecto al entorno arquitectónico y un objeto simbólico recurrente en movimiento suave (`MotionPath`), permitiendo paletas claras, neutras o cinematográficas (no solo negro puro).
- **Tipografía protagonista con mutación semántica (`R04`):** convertir palabras clave en agentes visuales — p. ej. una letra vectorizada que muta a objeto (`MorphSVG`), una palabra que se reescribe en vivo (`ScrambleTextPlugin` + `DrawSVGPlugin` para tachar/subrayar/conectar) o caracteres afectados por gravedad/tensión (`SplitText` + `Physics2DPlugin`). Omitir subtítulos durante estos planos y respetar tiempo cómodo de lectura.
- **Continuidad estética intra-episodio (`R07`):** en piezas largas (`8–20 min`), definir en la dirección artística **1–3 *motifs* visuales** (objeto, fuente de luz, textura o metáfora madre) que reaparecen transformados entre capítulos, conservando la familia material/lumínica mientras se varían encuadres (abierto, medio, detalle, cenital, lateral) para evitar repetición mecánica.
- **Visualización conceptual diegética y mesura (`R08`):** cuando la narración requiera magnitudes, proporciones o recorridos, integrar el gráfico (`D3` `d3.arc()`/`d3.line()`, SVG o `LEMO-OPUSCAR` `data-physical`/`dataviz`) dentro del mismo espacio con textura, profundidad y presencia del personaje en composición horizontal equilibrada. **Regla explícita:** no convertir automáticamente cada explicación en un gráfico; usar datos/diagramas solo cuando representen específicamente lo narrado.
- **Arcos metafóricos físicos progresivos (`R10`):** estructurar la metáfora psicológica en 4 tiempos ejecutables: (1) *acumulación* de peso/obstáculos (`Matter.js` a paso fijo `1000/30` o instancias deterministas), (2) *deformación/compresión* del espacio y la postura (`MorphSVG` / cierre de cámara / oscurecimiento gradual), (3) *quiebre o ascenso* (`Physics2DPlugin` / fractura con `mulberry32` + micro-shake `shakeEnvelope`), y (4) *liberación* abriendo encuadre, horizonte y luz cálida.

---

### 10.4 Traducción obligatoria: de referencia vertical (Shorts/TikTok) a video largo `1920×1080`

| Rasgo típico de Shorts/TikTok (NO importar por defecto) | Traducción correcta a 16:9 Long-Form (`8–20 min`) |
| :--- | :--- |
| Montaje frenético con corte/estímulo cada `1–2 s` | **Contraste rítmico**: alternar secuencias dinámicas con planos sostenidos, pausas visuales intencionales (`1.5–4 s`) y respiraciones entre bloques. |
| Saturación visual permanente (todo brilla, rebota y gira a la vez) | **Jerarquía focal y espacio negativo**: 1 foco principal por plano; usar el ancho `1920 px` para profundidad lateral, relación sujeto↔entorno y composición por tercios. |
| Subtítulos gigantes centrales tapando la acción | Subtítulos limpios en zona inferior segura (o ausentes cuando la tipografía *es* la escena `R04`), sin competir con titulares ni actuación corporal (`R05`). |
| Metáforas sueltas de 3 segundos sin memoria | **Continuidad espacial y de *motifs* (`R05`, `R07`, `R10`)**: sostener escenarios continuos y hacer evolucionar símbolos y obstáculos a lo largo de capítulos. |
| Complejidad 3D/VFX gratuita en todo el metraje | **Craft focalizado**: reservar el 3D/DoF/física compleja para gancho, giros y clímax; usar minimalismo cinematográfico (`R03`) o ilustración limpia (`R01`) cuando sirva mejor al tono. |
