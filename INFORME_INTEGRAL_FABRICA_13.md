# INFORME INTEGRAL — FÁBRICA 13 (REINICIA Studio)

**Fecha de corte de la evidencia:** 2026-12-09 (≈19:05–19:50, hora local UTC−3)
**Repositorio analizado:** `C:\Users\Usuario\yt-fabrica` (estado vivo, sin control de versiones `git` disponible)
**Naturaleza del documento:** investigación de solo lectura destinada a tres evaluadores externos independientes (ChatGPT, Gemini, Claude). Es autosuficiente: no requiere acceso al repositorio.
**Autor del informe:** agente de IA (Claude Sonnet 5.5, esfuerzo bajo) que además **ejecutó las dos últimas producciones analizadas** (ver §0.3 sobre conflicto de interés).

---

## 0. Cómo leer este informe

### 0.1 Escala de evidencia (obligatoria en cada afirmación importante)

| Código | Significado | Uso en este informe |
|---|---|---|
| **A** | Verificado directamente: código inspeccionado **y** evidencia de ejecución real | Ejecuté el comando o lo vi ejecutarse en esta misma sesión, o el artefacto de ejecución existe en disco y lo leí |
| **B** | Verificado en código | El código existe y lo leí; no comprobé que se ejecute o funcione |
| **C** | Evidencia documental | Log, informe JSON, memoria, manual o artefacto previo; no re-verificado |
| **D** | Inferencia | Hipótesis técnicamente fundamentada; **no** es un hecho |
| **E** | No verificado / información insuficiente | Se declara explícitamente qué falta |

Notación de referencias: `ruta:línea` salvo que se indique lo contrario. Las rutas son relativas a `C:\Users\Usuario\yt-fabrica`.

### 0.2 Qué **no** hice (límites metodológicos declarados)

1. **No reproduje ningún video de forma continua ni escuché ningún audio.** Todo juicio visual se basa en *contact sheets* y fotogramas aislados (ya existentes o generados por herramientas del propio sistema). Por lo tanto **ningún hallazgo de este informe constituye validación perceptiva** (movimiento continuo, actuación, ritmo percibido, naturalidad vocal).
2. **No volví a procesar los 35 videos de referencia.** Usé los análisis existentes (`knowledge/audiovisual/analisis-temporal.md`, `inventario.csv`, `corpus.md`).
3. **No ejecuté renders, no generé videos nuevos, no consumí APIs externas.** Ejecuté solo consultas locales de lectura (listados, `grep`, lectura de JSON, `hyperframes catalog` contra el manifiesto en caché, versiones de runtimes). Efecto lateral posible y declarado: el CLI de HyperFrames puede haber tocado archivos de caché en `work/hyperframes_cache/` al ejecutar `catalog` (no es código, configuración ni producción).
4. **No encontré en el repositorio el «informe independiente de Gemini»** mencionado en el encargo. Todo lo que se diga sobre él es **E** (no verificado). Tampoco hay informes de ChatGPT archivados.
5. **No pude localizar artefactos en disco de cinco producciones nombradas** (ver §17): *El espectador invisible*, *El secuestro del tiempo*, *Por qué perdés el interés…*, *El precio de posponer* y *Lo que queda fuera de la foto*. Existen solo como entradas de texto en memoria/historial. Todo lo que se afirme de ellas es **C o E**, nunca A.
6. No expongo claves, tokens ni identificadores de proyecto cloud (el ID de proyecto de Google aparece redactado como `<project-id-redacted>`). Existe un `.env` en la raíz; **no lo leí**.

### 0.3 Declaración de conflicto de interés (importante para los evaluadores)

Las dos producciones más recientes (*Estar ocupado no significa estar avanzando*, 60 s; *La trampa del camino fácil*, 75 s) fueron **producidas por el mismo agente que redacta este informe, en esta misma conversación**. Los resúmenes de entrega que ese agente emitió al usuario **sobredeclararon el uso de implementaciones** (p. ej. mencionaron «Match Cut», «Beat Freeze Cut», «Scale Zoom Explainer», «Microgame Frenzy», «GSAP Flip/MorphSVG/MotionPath» como «utilizadas»). El análisis de código de este informe (§8, §9, §18) **corrige esa sobredeclaración** con evidencia A. Los evaluadores deben tratar los resúmenes de entrega anteriores como **no confiables en cuanto a «herramientas utilizadas»** y usar las tablas de este informe.

---

## Índice

1. [Objetivo de la investigación](#1-objetivo-de-la-investigación)
2. [Alcance y restricciones](#2-alcance-y-restricciones)
3. [Metodología y clasificación de evidencia](#3-metodología-y-clasificación-de-evidencia)
4. [Resumen ejecutivo](#4-resumen-ejecutivo)
5. [Arquitectura completa del sistema](#5-arquitectura-completa-del-sistema)
6. [Inventario completo de herramientas](#6-inventario-completo-de-herramientas)
7. [Inventario de componentes audiovisuales](#7-inventario-de-componentes-audiovisuales)
8. [Lemo-Opuscar](#8-lemo-opuscar)
9. [HyperFrames y HyperFrames Registry](#9-hyperframes-y-hyperframes-registry)
10. [Remotion y motores propios](#10-remotion-y-motores-propios)
11. [Sistema de personajes y actuación](#11-sistema-de-personajes-y-actuación)
12. [Referencias audiovisuales y conocimiento creativo](#12-referencias-audiovisuales-y-conocimiento-creativo)
13. [Skills, agentes e instrucciones](#13-skills-agentes-e-instrucciones)
14. [Flujo completo de producción](#14-flujo-completo-de-producción)
15. [Dirección audiovisual y decisiones creativas](#15-dirección-audiovisual-y-decisiones-creativas)
16. [Voz, música y diseño sonoro](#16-voz-música-y-diseño-sonoro)
17. [Historial completo de producciones](#17-historial-completo-de-producciones)
18. [Análisis forense de las últimas producciones](#18-análisis-forense-de-las-últimas-producciones)
19. [Brecha entre referencias y resultados](#19-análisis-de-la-brecha-entre-referencias-y-resultados)
20. [Validación técnica y perceptiva](#20-validación-técnica-y-perceptiva)
21. [Hardware, rendimiento y eficiencia](#21-hardware-rendimiento-y-eficiencia)
22. [Costos y autonomía](#22-costos-y-autonomía)
23. [Aprendizaje acumulado](#23-aprendizaje-acumulado)
24. [Matriz integral de problemas](#24-matriz-integral-de-problemas)
25. [Evidencia para evaluadores externos](#25-evidencia-para-evaluadores-externos)
26. [Preguntas abiertas](#26-preguntas-abiertas-para-la-evaluación-independiente)
27. [Entregable, limitaciones y archivos adicionales](#27-entregable-final-limitaciones-y-archivos-adicionales-mínimos)

---

## 1. Objetivo de la investigación

Documentar el estado real —no el declarado— de Fábrica 13 para que tres IA independientes puedan diagnosticar por qué, **pese a una infraestructura audiovisual amplia y a numerosas producciones**, el sistema no alcanza de forma consistente la calidad, dinamismo, entretenimiento y dirección artística de los videos de referencia.

## 2. Alcance y restricciones

Cumplidas: investigación de solo lectura salvo la creación de este archivo; sin modificar código, skills, instrucciones, configuración, dependencias, componentes, producciones, memoria creativa ni REINICIA-SHORTS (no abierto); sin instalar herramientas; sin renders; sin APIs externas; sin secretos en el documento.

## 3. Metodología y clasificación de evidencia

Ver §0.1. Procedimiento: (1) inventario de carpetas, tamaños y fechas con PowerShell/Python locales; (2) lectura directa de `AGENTS.md`, skills, catálogos, `scripts/f13_tool.py` y módulos críticos; (3) lectura de informes JSON de producciones (`technical_report.json`, `audio_mix_report.json`, `rights_report.json`, cachés de voz); (4) conteo mecánico de uso de bibliotecas en el código de cada producción (regex sobre `film.js` excluyendo `vendor/`); (5) lectura de la memoria creativa y del historial; (6) contraste *declarado vs. medido*.

---

## 4. Resumen ejecutivo

### 4.1 Qué es hoy Fábrica 13

Un **conjunto de utilidades locales + documentación operativa + dos "skills" de agente** para que un agente de IA (Antigravity u otro) produzca **videos largos 16:9 (1920×1080, 30 fps) del canal «REINICIA»** (nicho declarado: disciplina, hábitos, mentalidad; español rioplatense). No existe una "fábrica autónoma" en sentido estricto: el núcleo es un **CLI de apoyo** (`scripts/f13_tool.py`, 3 741 líneas, 26 subcomandos) y un conjunto de convenciones. **La dirección visual, el guion, la programación de cada escena y el montaje los improvisa el agente en cada encargo escribiendo un `film.js` nuevo** (≈ 750–6 150 líneas por producción) sobre un kit pequeño (`F13Cinema`, `F13Motion`) y bibliotecas JS de `node_modules`. (**A**: `scripts/f13_tool.py:3538-3721`; escaneo de código de producciones, §17.)

### 4.2 Qué problema pretende resolver

Producir de forma local, gratuita y autónoma videos explicativos/narrativos de calidad «de referencia», con voz natural en rioplatense, sonido, subtítulos, miniatura y SEO, sin publicación automática. (**C**: `AGENTS.md`, `config/automation_policy.json`.)

### 4.3 Cómo fue diseñada originalmente y cómo evolucionó (cronología por evidencia)

| Fase (aprox.) | Diseño | Evidencia |
|---|---|---|
| ≤ 2026-12-03 | **Estudio automatizado con Remotion «master»**, dashboard (`dashboard.py` :5055), «cerebro» LLM vía OpenCode (:5056), puente Google Flow (:5050), 79 componentes Remotion, presupuesto por etapa en USD | `config.json` (`render_engine: remotion`, `remotion_mode: master`), `config/models_registry.json`, `config/automation_policy.json`, `memoria_videos.json` (`production_diagnostics` hasta 2026-12-03) — **C** |
| 2026-12-03 | «Consolidación F13» (backup con `restore.zip` 11,7 MB, manifest 160 KB) | `backups/consolidacion_f13_20261203_115525/` — **A** (existencia), **C** (contenido) |
| 2026-12-07 | «Simplificación» (backup `restore_pre_simplificacion_20261207.zip`) y luego «**agentes producen MP4 directo**» (backup `agentes_mp4_directo_20261207_213122`) | `backups/` — **A** (existencia) |
| 2026-12-07 → hoy | **Modo Libre por defecto**: el agente genera una composición HyperFrames por episodio (HTML + `film.js` + Canvas/Three.js), con CLI de apoyo para voz, mezcla, render y ensamblaje; Flow opcional; Remotion «si encaja» | `AGENTS.md`, `.agents/skills/*` — **A** |

**Contradicción estructural detectada:** `config.json` y `config/automation_policy.json` **siguen describiendo la arquitectura Remotion/dashboard/Flow** (voz Fenrir o Edge por defecto, `automatic_remotion_render: true`, `render_engine: remotion`) mientras que `AGENTS.md` y las skills vigentes describen la ruta HyperFrames + agente. Ningún código que yo haya leído en la ruta vigente consume esas claves (**D**; no rastreé todos los consumidores). (**A**: lectura de ambos archivos.)

### 4.4 Qué funciona (con evidencia)

| Capacidad | Estado | Evidencia |
|---|---|---|
| Ruta CLI voz→mezcla→render→ensamblaje→miniatura→paquete | **Funciona de extremo a extremo** y es determinista para su alcance | **A** (ejecutada en esta sesión para las 2 últimas producciones; `technical_report.json` de 10 producciones) |
| Formato de salida (1920×1080, 30 fps CFR, H.264 yuv420p BT.709, AAC 48 kHz) | Cumplido en las 10 producciones con artefactos | **A/C** (`output/technical_report.json`) |
| Sonoridad ≈ −14 LUFS, true peak ≈ −1,7…−2,0 dBTP | Cumplido en las 10 | **C** |
| Alineación palabra a palabra local (Faster-Whisper `base`, CPU int8) | Funciona | **A** |
| Lint/snapshot de composiciones HyperFrames | Funciona | **A** |
| Biblioteca de SFX verificados (115) y procedurales (11) con catálogo de derechos | Existe y se usa | **A** (`catalog`, `mix-audio`) |

### 4.5 Qué presenta limitaciones

1. **No hay ningún control automático de calidad creativa** (§20). El sistema puede declarar «técnicamente completo» sobre un video aburrido o defectuoso.
2. **La reutilización de implementaciones profesionales es nominal**: de 99 estilos Lemo-Opuscar solo **3** conservan demo ejecutable (el catálogo dice 59); del registro HyperFrames hay **448 ítems indexados pero 5 instalados**; las dos últimas producciones **no montaron ningún bloque del registro ni código ejecutable de Lemo-Opuscar** (reimplementaron ideas o copiaron una porción de `gears.js`). (**A**, §8–§9.)
3. **Voz inconsistente por diseño de cuota**: la voz «Achird» de las dos últimas producciones se sintetizó **mezclando dos modelos distintos (gemini-2.5-flash-preview-tts y gemini-3.1-flash-tts-preview) dentro de una misma narración**, porque los modelos solicitados (3.8) estaban sin cuota diaria (10 solicitudes/día en nivel gratuito). (**A**, §16.)
4. **Ausencia de verificación de que lo pronunciado coincide con los subtítulos**: los subtítulos se construyen desde el *texto del guion* con tiempos de Whisper; la métrica de coincidencia existe en el código del alineador pero **no se persiste ni se usa como compuerta**. (**A**, §16.)
5. **Personajes y actuación** limitados a un rig 2D con IK de 2 brazos/2 piernas, parpadeo y ojos; **sin ciclo de caminata, sin boca, sin colisiones cuerpo-objeto** (§11).
6. **Evidencia perceptiva inexistente** en todas las producciones: ninguna fue evaluada con reproducción continua por el agente; solo hay valoraciones humanas puntuales registradas en memoria (§17, §20).

### 4.6 Resultados reales

Diez producciones con artefactos completos en disco (8 de ≈150–185 s, 1 de 66 s, 1 de 12,4 s, más las 2 de 60 y 75 s → ver §17: en total **10 carpetas**, de las cuales 2 están en `videos/` y 8 en `assets/videos/`). Valoración humana numérica registrada solo para *El secuestro del tiempo* (**4/10**, Gonzalo), cuyo artefacto **no está en disco**. Para otras piezas hay comentarios cualitativos («mejora apreciable, pero persisten animaciones bugueadas…»). **No hay métricas de retención ni de audiencia asociadas a ninguna producción** (**E**).

### 4.7 Autonomía y decisiones que dependen del agente

- **Automatizado (código):** síntesis de voz con caché y fallback de modelos, alineación, subtítulos, mezcla de 3 stems con calibración RMS, render HyperFrames, ensamblaje con medición EBU R128, contact sheets de muestreo, miniaturas por HTML/Canvas, empaquetado SEO, informes de derechos. (**A/B**)
- **Dependiente del agente (prompt/criterio):** idea, guion, dirección artística, elección de motor, diseño de personajes, coreografía, qué recursos reutilizar, **todo el código `film.js`**, tiempos de eventos SFX, qué fotogramas revisar y cómo interpretarlos, y qué se declara como «utilizado». (**A**)
- **Dependiente del humano:** aprobación (objetivo 8/10 antes de publicar), verificación comercial de términos de Gemini free tier, publicación (manual). (**C**: `AGENTS.md`)

### 4.8 Síntesis de contradicciones «capacidad declarada vs. resultado/medición»

| # | Declarado | Medido | Evidencia |
|---|---|---|---|
| 1 | «59 estilos incluyen carpeta `demo/` ejecutable» (`knowledge/audiovisual/REUSABLE_CATALOG.md` §4) | 3 estilos con `demo/index.html` (`microgame`, `flat-space-explainer`, `precise-mechanism`) | **A** |
| 2 | «~450 bloques instalados como fuente editable» (skill `hyperframes-registry`, `REUSABLE_CATALOG.md` §3) | 448 en el catálogo indexado; **5** archivos instalados localmente; `add` requiere red | **A** |
| 3 | «100 estilos Lemo-Opuscar» | 99 directorios (sin contar `_template`) | **A** |
| 4 | Voz solicitada `gemini-3.8-flash-lite-tts` | Modelos efectivos: `gemini-2.5-flash-preview-tts` y `gemini-3.1-flash-tts-preview`, alternados por fragmento | **A** |
| 5 | «Música desactivada por defecto» | Cierto en `episode_state` inicial (`music_enabled: false`), pero las 2 últimas producciones la activaron vía plan de mezcla | **A** |
| 6 | Config: motor Remotion master, voz Fenrir/Edge | Práctica vigente: HyperFrames; voces Achird/Orus/Charon (Gemini) y Edge en 4 producciones | **A** |
| 7 | Resúmenes de entrega previos: «implementaciones utilizadas» | El código muestra uso parcial/nominal (§18) | **A** |
| 8 | 35 referencias «corpus de calidad» | 28 verticales, 6 horizontales, 1 de otra relación; muchas son **tutoriales** de herramientas de animación; revisión perceptiva continua **pendiente** | **A/C** |
| 9 | `creatively_reviewed: true` en `teatro-fantasma-3m` | No hay en el repo registro de quién/cómo lo marcó | **A** (flag) / **E** (origen) |



---

## 5. Arquitectura completa del sistema

### 5.1 Estructura principal de carpetas (`C:\Users\Usuario\yt-fabrica`)

| Carpeta / Archivo | Rol real vigente | Estado | Evidencia |
|---|---|---|---|
| `AGENTS.md` (6.5 KB) | Autoridad operativa principal para agentes | **Activo** | **A** |
| `scripts/f13_tool.py` (173 KB, 3 741 líneas) | CLI central de producción (26 subcomandos) | **Activo** | **A** |
| `scripts/f13_word_aligner.py`, `f13_procedural_sfx.py` | Alineación local Faster-Whisper y síntesis Foley procedural | **Activo** | **A** |
| `hyperframes_backend.py` (52.6 KB) | Shim Windows para lint, snapshot, render HyperFrames y ensamblaje híbrido FFmpeg | **Activo** | **A** |
| `f13_free_voice.py` (48.1 KB) | Síntesis Gemini TTS con verificación `billingEnabled=false` vía Cloud API / ADC | **Activo** | **A** |
| `f13_vocal_mastering.py` (9.4 KB), `media_tools.py` (4.2 KB) | Normalización EBU R128 (`-14 LUFS`, `-2 dBTP`), silencios y wrapper FFmpeg | **Activo** | **A** |
| `assets/f13_kit/` (`f13_base.css`, `f13_cinema.js`, `f13_motion.js`) | Kit cinematográfico y de IK compartido por hardlink NTFS en capítulos | **Activo** | **A** |
| `assets/references/` | Referencias 3D canónicas del trío REINICIA (`EL_HOY`, `EL_AHORA`, `EL_MANANA`) | **Opcional** (solo si el encargo usa personajes oficiales) | **A/B** |
| `videos/` | Carpeta de producciones recientes (`estar-ocupado-no-avanzar-60s`, `la-trampa-del-camino-facil-75s`) | **Activo** | **A** |
| `assets/videos/` | 8 producciones anteriores (`2026-12-08` a `2026-12-09`) + `experimentos_audiovisuales_20261208` | **Histórico / archivo** | **A** |
| `knowledge/audiovisual/` | Memoria creativa (`CREATIVE_MEMORY.md`), catálogo (`REUSABLE_CATALOG.md`), implementaciones recuperadas, 35 originales MP4 (`originales/`), 99 estilos Lemo-Opuscar (`lemo-opuscar/`), 5 bloques/componentes Registry (`hyperframes-registry/`) | **Activo (consulta)** | **A** |
| `.agents/skills/` | 11 skills locales (director, producer, hyperframes, gsap, remotion) | **Activo** | **A** |
| `remotion/` | Proyecto Remotion 4.0.544 con 79 componentes catalogados y `public/sfx/` (129 WAVs), `public/music_acts/` (11 pistas) | **Mixto:** `public/sfx` y `public/music_acts` **activos**; componentes React **en desuso reciente** | **A** |
| `thumbnail_engine_f13.py` (180 KB) + 5 módulos `thumbnail_*.py`, `seo_packaging.py` (156 KB) | Motor de composición y evaluación técnica de miniaturas (techo ≤ 75/100) y empaquetado SEO | **Activo (subconjunto)** vía `thumbnails-free` y `package` | **A/B** |
| `flow_integration.py` (97 KB), `f13_flow_identity.py`, `scripts/stage_f13_flow_bridge.py` (129 KB) | Puente Google Flow (`:5050`) bajo demanda | **Opcional (no usado en Modo Libre)** | **B** |
| `f13_raster.py` (7.4 KB) | Renderizado raster CPU con Pillow/NumPy/FFmpeg extraído de `E01–E03` | **Experimental / opcional** | **B/C** |
| `config.json`, `config/automation_policy.json`, `config/models_registry.json`, `config/motion_profiles.json` | Configuraciones heredadas de la arquitectura Remotion/Dashboard/OpenCode | **Compatibilidad / legado** | **A/C** |
| `docs/F13_MANUAL_OPERATIVO.md`, `docs/F13_PENDIENTES_Y_BLOQUEOS.md` | Documentación histórica (cierre 30/11/2026) declarada no vigente en `README.md` | **Histórico** | **A** |
| `backups/` | Respaldos de migraciones (`2026-11-29`, `2026-12-03`, `2026-12-07`) | **Archivo** | **A** |
| `work/` | Cachés locales (`f13_whisper_cache` 141 MB, `f13_kokoro` 421 MB, `hyperframes_cache` 21 MB, `f13_gemini_tts_quota.json`) | **Activo (runtime)** | **A** |
| `reinicia-editorial-engine/` | Conocimiento editorial, catálogos (`f13_catalogs.json`) y prompts portables | **Consulta / legado** | **B/C** |
| `analytics_engine.py`, `youtube_oauth.py`, `radar.py`, `tendencias.py`, `vidiq_mcp.py` | Radar de tendencias, OAuth YouTube y analítica | **Opcional bajo demanda** | **B** |

### 5.2 Diagrama del flujo real de ejecución vigente (Modo Libre)

```mermaid
flowchart TD
    U["Prompt del usuario"] --> AG["Agente IA (lee AGENTS.md + skills)"]
    AG --> INIT["f13_tool.py init-episode"]
    INIT --> VS["Agente redacta voice_script.json"]
    VS --> VO["f13_tool.py voice (Gemini TTS / Edge / Kokoro + Faster-Whisper)"]
    VO --> SCA["f13_tool.py scaffold-chapter (hardlinks f13_kit + subtitles_data.js)"]
    SCA --> CODE["Agente programa index.html + film.js (+ copia libs a assets/vendor/)"]
    VO --> MIXP["Agente redacta audio_mix_plan.json"]
    MIXP --> MIX["f13_tool.py mix-audio (3 stems 48 kHz, -14 LUFS)"]
    CODE --> CHK["f13_tool.py check-chapter (HyperFrames lint + snapshots + contact sheet)"]
    CHK -->|Agente inspecciona PNG| CODE
    CHK --> PRE["f13_tool.py render-preflight"]
    PRE --> REN["f13_tool.py render-chapter (HyperFrames CLI + Chrome + FFmpeg)"]
    REN --> ASM["f13_tool.py assemble (mux H.264 + audio_master.wav + EBU R128 + final_contact_sheet)"]
    MIX --> ASM
    ASM --> TH["f13_tool.py thumbnails-free (HTML -> PNG 1280x720 + hoja móvil)"]
    TH --> PKG["f13_tool.py package (seo.json + subtitles.srt + thumbnail, auto_publish=false)"]
    PKG --> HUM["Revisión perceptiva y publicación MANUAL (humano)"]
```

---

## 6. Inventario completo de herramientas

### 6.1 Ficha técnica de herramientas localizadas

| Herramienta | Versión | Ubicación | Licencia | Función en F13 | Limitaciones / Coste |
|---|---|---|---|---|---|
| **HyperFrames** | `0.9.104` | `node_modules/hyperframes/` | Apache-2.0 | Motor de render HTML/Canvas/WebGL→MP4, lint y snapshot | Captura por Chrome headless; `add` de Registry requiere red; sin audio nativo en ruta multi-stem F13. Coste: 0 USD. |
| **HyperFrames Registry** | `0.9.104` (catálogo 448 ítems) | `knowledge/audiovisual/hyperframes-registry/` (5 archivos) | Apache-2.0 | Bloques y componentes editables (transiciones, cámaras, morphs, texto) | Solo **5 archivos** descargados localmente; los otros 443 requieren red (`add`). Coste: 0 USD. |
| **Remotion** | `4.0.544` | `node_modules/remotion/`, `remotion/` | Remotion License (comercial según tamaño de empresa) | Motor React/TS con 79 componentes propios catalogados | No usado en las últimas 10 producciones (2026-12-08/09). Coste: 0 USD (uso individual). |
| **Lemo-Opuscar** | Commit `439b98af` | `knowledge/audiovisual/lemo-opuscar/` | MIT (código) + OFL-1.1 (fuentes) | 99 estilos en `STYLE.md`/`DEMO.md` + 3 demos ejecutables + `core/` | 96 estilos son solo recetas Markdown; `core/audio/` requiere `scipy`/`soundfile`/`librosa` **no instalados** en `.venv`. Coste: 0 USD. |
| **GSAP + Plugins** | `3.15.1` | `node_modules/gsap/dist/` | GSAP Standard "no charge" | Reloj maestro `window.__timelines["main"]`; plugins `Flip`, `MorphSVG`, `MotionPath`, `SplitText`, `DrawSVG`, `CustomEase` | En las 2 últimas producciones los plugins se cargaron por `<script>` pero se invocaron **0 veces** en `film.js` (**A**). Coste: 0 USD. |
| **Three.js** | `0.187.0` | `node_modules/three/` | MIT | Escenas 3D WebGL deterministas (`preserveDrawingBuffer: true`) | Sin `.typeface.json` en `examples/fonts`; depende de Intel HD 620 / ANGLE. Coste: 0 USD. |
| **Matter.js** | `0.20.0` | `node_modules/matter-js/` | MIT | Física rígida 2D pre-simulada para seek determinista | Requiere pre-simulación en array por frame; usado solo en `la-trampa-del-camino-facil-75s` (14 bloques). Coste: 0 USD. |
| **D3.js** | `7.9.2` | `node_modules/d3/` | ISC | Generación de curvas/escalas (`d3.linkHorizontal`) | Uso mínimo (1 llamada en `la-trampa-del-camino-facil-75s`). Coste: 0 USD. |
| **p5.js** | `2.4.0` | `node_modules/p5/` | LGPL-2.1 | Arte generativo en modo instancia (`noLoop`) | Uso mínimo (campo de 36 círculos en Seq 04 de `la-trampa`). Coste: 0 USD. |
| **RoughJS** | `4.6.6` | `node_modules/roughjs/` | MIT | Trazos bocetados a mano en Canvas/SVG | Su bundle contiene `Math.random()` como fallback; dispara error de lint HyperFrames si no se parchea la copia local (**A**). Coste: 0 USD. |
| **FFmpeg** | `9.0.2-essentials` | `imageio_ffmpeg` (Python `.venv`) | GPL/LGPL | Decodificación, mezcla, EBU R128, mux H.264/AAC, extracción de frames | Operativo y verificado (**A**). Coste: 0 USD. |
| **Playwright** | `1.65.1` | `.venv` | Apache-2.0 | Automatización headless Chrome (diagnóstico / miniaturas) | Operativo (**A**). Coste: 0 USD. |
| **Python / Node / Bun** | `3.15.1` / `v20.18.1` / `1.4.4` | Sistema / `.venv` | PSF / MIT | Runtimes de CLI, render y scripts | Operativos (**A**). Coste: 0 USD. |
| **Faster-Whisper** | `1.2.1` (`ctranslate2 4.9.2`) | `.venv` + `work/f13_whisper_cache/` (`base`, 141 MB) | MIT | Alineación acústica local palabra a palabra (CPU `int8`) | No verifica divergencia semántica guion vs. audio como compuerta (§16). Coste: 0 USD. |
| **F13Cinema** | Interno | `assets/f13_kit/f13_cinema.js` (418 líneas, 29 funciones) | Interno | Cámara 2D, `shakeEnvelope`, grano, viñeta, wipes, subtítulos, `mountMasterTimeline` | Operativo y usado en las 10 producciones recientes (**A**). |
| **F13Motion** | Interno | `assets/f13_kit/f13_motion.js` (29 líneas, 2 funciones) | Interno | `twoBone` (IK 2 huesos) y `sampleTrail` | Muy básico (2 funciones); sin física, sin caminar, sin colisiones (**A**). |
| **F13 Raster** | Interno | `f13_raster.py` (7.4 KB) | Interno | Render CPU fotograma a fotograma con Pillow + NumPy + FFmpeg | No usado en las 10 producciones recientes (`videos/` y `assets/videos/f13_ag_*`) (**A**). |
| **Gemini TTS** | `3.8-flash-tts`, `3.8-flash-lite-tts`, `3.1-flash-tts-preview`, `2.5-flash-preview-tts` | `f13_free_voice.py` | Google API Unpaid Standard (`GEMINI_FREE_TIER_VERIFY_TERMS`) | Narración expresiva en español rioplatense con `style_prompt` | Cuota estricta (10 req/día en 3.8); mezcla modelos distintos en un mismo video al caer en fallback (**A**). Coste: 0 USD (`billingEnabled=false`). |
| **Kokoro Local** | ONNX | `work/f13_kokoro/` (421 MB) | Apache-2.0 | TTS offline comercial | Rechazado por Gonzalo (4/10, prosodia plana, acento no rioplatense) (**C**). Coste: 0 USD. |
| **Edge TTS** | `>=7.0` | `.venv` | Microsoft (`PRIVATE_REVIEW_ONLY`) | Borradores privados rápidos | Prohibido para publicación comercial; usado en 4 producciones del 2026-12-08 (**A/C**). Coste: 0 USD. |
| **Google Flow Bridge** | `:5050` | `flow_integration.py`, `scripts/stage_f13_flow_bridge.py` | Externo (cuenta Google) | Generación de imágenes/clips bajo demanda (Modo Flow) | Excluido explícitamente en las últimas producciones; sin uso verificado reciente (**B/C**). |

### 6.2 Matriz de estado real de herramientas

*(Leyenda: **Sí** = evidencia A/B; **Parcial** = uso limitado o nominal; **No** = sin evidencia; **Pend.** = sin validación perceptiva continua).*

| Herramienta | INSTALADA | DISPONIBLE | INTEGRADA | EJECUTABLE | UTILIZADA EN PROD. | VALIDADA AUDIOVISUALM. |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| HyperFrames 0.9.104 | Sí | Sí | Sí | Sí (**A**) | Sí (10/10 recientes) | Pend. (solo muestras) |
| HyperFrames Registry | Parcial (5/448) | Parcial (catálogo offline, `add` online) | Parcial (manual) | Sí (**B**) | No (montaje nativo = 0; reescrituras parciales) | No |
| Remotion 4.0.544 | Sí | Sí | Sí (`render-chapter`) | Sí (**C**) | Sí (legado ≤ 2026-12-03; 0 en 10 recientes) | No |
| Lemo-Opuscar | Parcial (3/99 con demo) | Sí (solo lectura) | No (copia manual) | Sí (3 demos, **B**) | Parcial (`gears.js` en 2 prod.) | No |
| GSAP Core 3.15.1 | Sí | Sí | Sí (`mountMasterTimeline`) | Sí (**A**) | Sí (solo reloj maestro) | Pend. |
| GSAP Plugins (Flip/Morph/MotionPath) | Sí | Sí | Parcial (`scaffold --gsap-plugin`) | Sí (**B**) | **No** (0 llamadas reales en `film.js`) | No |
| Three.js 0.187.0 | Sí | Sí | Manual (`vendor/`) | Sí (**A**) | Sí (3 prod.: teatro, ocupado, trampa) | Pend. |
| Matter.js 0.20.0 | Sí | Sí | Manual (`vendor/`) | Sí (**A**) | Parcial (1 prod.: trampa, 14 bloques) | Pend. |
| D3.js 7.9.2 | Sí | Sí | Manual (`vendor/`) | Sí (**A**) | Nominal (1 prod.: 1 curva) | Pend. |
| p5.js 2.4.0 | Sí | Sí | Manual (`vendor/`) | Sí (**A**) | Nominal (1 prod.: 36 círculos) | Pend. |
| RoughJS 4.6.6 | Sí | Sí (requiere parche lint) | Manual (`vendor/`) | Sí (**A**) | Parcial (1 prod.: Seq 06) | Pend. |
| FFmpeg 9.0.2 | Sí | Sí | Sí | Sí (**A**) | Sí (10/10) | Sí (técnico) |
| Faster-Whisper 1.2.1 | Sí | Sí | Sí | Sí (**A**) | Sí (prod. Gemini/external) | Sí (técnico) |
| F13Cinema | Sí | Sí | Sí (hardlink) | Sí (**A**) | Sí (10/10 recientes) | Pend. |
| F13Motion | Sí | Sí | Sí (`--motion-kit`) | Sí (**A**) | Parcial (5/10 recientes) | Pend. |
| F13 Raster | Sí | Sí | Opcional | Sí (**C**) | No (solo E01–E03) | No |
| Gemini TTS (`Achird`/`Orus`/`Charon`) | Sí | Parcial (cuota 10/día en 3.8) | Sí | Sí (**A**) | Sí (6/10 recientes) | Pend. (escucha humana) |
| Kokoro Local | Sí | Sí | Sí | Sí (**C**) | Histórica (rechazada 4/10) | Rechazada (4/10) |
| Edge TTS | Sí | Sí | Sí | Sí (**A**) | Sí (4/10 recientes, solo privado) | No |

---

## 7. Inventario de componentes audiovisuales

En Fábrica 13 conviven **tres ecosistemas desconectados** de componentes:

1. **Kit HyperFrames F13 (`assets/f13_kit/`) — Activo pero mínimo:**
   - **Cámaras y composición:** `F13Cinema.beginCamera` / `endCamera` / `shakeEnvelope` / `getWorldAnchor` / `drawMediaShot`.
   - **Iluminación, sombras y efectos:** `drawSpotlightCone`, `drawGaussianSweep`, `drawContactShadow`, `drawVignette`, `drawFilmGrain` (cacheado offscreen), `drawSubtleFlash`.
   - **Transiciones:** `beginWipeClip`, `beginIrisClip`, `endClip`.
   - **Subtítulos y reloj:** `initSubtitles`, `mountMasterTimeline`, `posterizeTime`, `mulberry32`.
   - **Articulaciones / IK / Estelas:** `F13Motion.twoBone`, `F13Motion.sampleTrail`.
   - *Ausentes en el kit:* personajes reutilizables, actuación facial, físicas encapsuladas, gráficos/diagramas, partículas, tipografía cinética avanzada, interfaces, shaders. Todo eso el agente lo programa desde cero en cada `film.js` (**A**).

2. **Componentes Remotion (`remotion/src/`) — 79 componentes catalogados en `reinicia-editorial-engine/knowledge/f13_catalogs.json`, actualmente inactivos en producción:**
   - *Tipografía y subtítulos:* `KineticTypography.tsx`, `KineticCaptionSystem.tsx`, `captionEngine.ts`, `ReiniciaBoxSubtitles.tsx`.
   - *Transiciones y atmósfera:* `LumaMatteTransition.tsx`, `Transitions.tsx`, `TextureOverlayLayer.tsx`, `DuotoneBrollLayer.tsx`, `ImpactFxOverlay.tsx`, `CinematicCodeFx.tsx`.
   - *Diagramas, UI y tarjetas:* `Infographics.tsx`, `RadarSkillsCard.tsx`, `StreakHeatmapCard.tsx`, `TopoJourneyMap.tsx`, `SwarmToLaserViz.tsx`, `Wireframe3DObject.tsx`, `StudyPaper3D.tsx`, `XRayLoupeCard.tsx`, `RoughOverlay.tsx`, `RedactedDossierCard.tsx`, `SearchAndTimerCard.tsx`, `YoutubeCommentCard.tsx`, `SplitShadowMetaphor.tsx`.
   - *Personajes procedurales:* `remotion/src/components/motion/procedural/CharacterScenes.tsx` (referenciado en `REUSABLE_CATALOG.md`, no montable en HyperFrames sin portarlo).
   - *Limitación de accesibilidad:* requieren React + Remotion; no pueden importarse directamente en composiciones HTML/Canvas de HyperFrames (**B**).

3. **Bloques recuperados de HyperFrames Registry (`knowledge/audiovisual/hyperframes-registry/compositions/`) — 5 archivos locales:**
   - `beat-freeze-cut.html` (27.4 KB), `camera-dolly-zoom.html` (11.9 KB), `components/icon-morph-beat.html` (10.0 KB), `components/match-cut.html` (11.1 KB), `components/bottom-up-letters.html` (4.4 KB).
   - *Estado real:* disponibles como código fuente HTML/GSAP montable vía `data-composition-src`, pero **ninguna producción los montó directamente** (**A**).

**Conclusión de accesibilidad práctica:** Para un agente trabajando en HyperFrames, **no existe un catálogo ejecutable plug-and-play de componentes ricos**; el agente tiene que leer archivos dispersos, copiar/adaptar código manualmente a `compositions/ch01/` y resolver incompatibilidades de rutas, dependencias y lint (**A/D**).

---

## 8. Lemo-Opuscar

### 8.1 Inventario real local (`knowledge/audiovisual/lemo-opuscar/`)

- **Procedencia y licencia:** `lemomo-ai/lemo-opuscar` fijado al commit `439b98af08b04400f8fd8a8dd19cd773c0c96532` (MIT) + fuentes Google Fonts OFL-1.1 (`IMPLEMENTACIONES_RECUPERADAS.md:15`). Total en disco: **360 archivos, 5 MB** (**A**).
- **Estilos:** **99 carpetas** de estilo (más `_template`), cada una con `STYLE.md` y `DEMO.md` (recetas textuales). **Solo 3 estilos poseen carpeta `demo/` con código ejecutable (`index.html`)**: `microgame`, `flat-space-explainer`, `precise-mechanism` (**A**). *(Contradice `REUSABLE_CATALOG.md` §4 que afirma «59 estilos incluyen además carpeta `demo/` ejecutable».)*
- **Core compartido (`core/`):** `lib.js` (easing/ruido), `post/crt.js`, `three/post.js`, y `audio/` (`pluck.py`, `sampler.py`, `sfx.py`, `INSTRUMENTS.md`).
- **Dependencias faltantes para el audio de Lemo-Opuscar:** `IMPLEMENTACIONES_RECUPERADAS.md:13` indica que `core/audio/` requiere `scipy`, `soundfile`, `soxr` y `librosa`. **Ninguno de esos cuatro paquetes está instalado en `.venv`** (`pip list`, **A**).

### 8.2 Comparación: código original recuperado vs. código adaptado en Fábrica 13

| Implementación Lemo-Opuscar | Arquitectura original recuperada | Qué ocurrió en *Estar ocupado* (60 s) y *La trampa* (75 s) | Qué se perdió en la adaptación |
|---|---|---|---|
| **Color-Coded Mechanism** (`precise-mechanism/demo/`, 16 archivos, ≈1 880 líneas JS/CSS/py) | `gears.js` (122 L: involute, clubWheel, windows, hull, slab, spiralStrip), `physics.js` (40 L: tren de engranajes con relación exacta 4800×), `film.js` (570 L: cel-shading + corte de sección con hatching 45° + vista explotada + dye front), `film-outline.js` (63 L: contornos por normales en postproceso), `film-overlay.js` (198 L). | **Reutilizado parcialmente:** se copió y simplificó `gears.js` (117 L, manteniendo `involute`, `windows`, `circle`, `slab`, eliminando `clubWheel`, `hull`, `spiralStrip`). Se reescribió el shader cel básico en `film.js` usando *inverted-hull* (`BackSide` escalado) en lugar de `film-outline.js`. | Se perdieron: contornos nítidos por detección de bordes en normales (`film-outline.js`), planos de corte con achurado 45°, vista explotada escalonada, física de escape (`physics.js`) y overlay técnico sincronizado (`film-overlay.js`). |
| **Microgame Frenzy** (`microgame/demo/`, 25 archivos, ≈3 600 líneas) | `film.js` (272 L) + `timeline.js` (41 L, BPM/compases) + 8 motores visuales distintos (`g_crayon`, `g_ink`, `g_ascii`, `g_riso`, `g_pixel`, `g_blue`, `g_swiss`, `g_boss`) + `glpass.js` (WebGL post) + `stage.js` (transiciones de marco TV) + `chars.js` (297 L) + `hud.js` (mecha/sellos). | **Reimplementado desde cero de forma mínima:** en *Estar ocupado* se tomó solo la fórmula de la grilla suiza de 12 columnas (`GRID`, `colX`) de `g_swiss.js` y se dibujaron 3 escenas Canvas 2D planas (rectángulos de mensajes, tarjetas de calendario, lista). Ningún archivo de `microgame/demo/` fue importado. | Se perdieron: el motor de transiciones de escenario (`stage.js`), los 8 tratamientos visuales alternados, el `glpass.js`, el *instant replay* en cámara lenta con barra de repetición real de `g_swiss.js`, y la sincronía musical por BPM (`timeline.js`). |
| **Scale Zoom Explainer** (`flat-space-explainer/demo/`, 10 archivos, ≈1 900 líneas) | `film.js` (256 L: cámara logarítmica `camAt(t)` con parallax por exponente `Math.pow(cam.z, f)`), `scenes.js` (817 L: escenas SVG anidadas dentro de máscaras circulares/lentes `inG()`, cinta de escala logarítmica `eAt()` de 28 órdenes de magnitud), `orbi.js` (personaje con anticipación, parpadeo, recoil, follow-through de antena). | **Solo inspiración documental:** en *Estar ocupado* se dibujaron dos círculos estáticos lado a lado con un zoom lineal `1.0 -> 1.48` y una barra superior simple. Ningún archivo ni mecanismo de anidación de escalas SVG fue reutilizado. | Se perdieron: el zoom logarítmico continuo entre órdenes de magnitud, el parallax exponencial por capa, el anidado de escenas reales dentro de máscaras y la expresividad procedural de `orbi.js`. |

---

## 9. HyperFrames y HyperFrames Registry

- **Versión e integración:** `hyperframes 0.9.104` (Apache-2.0), ejecutado vía `bun .\node_modules\hyperframes\dist\cli.js` envuelto por `hyperframes_backend.py` (`lint_hyperframes_project`, `snapshot_hyperframes_frames`, `render_html_composition_with_hyperframes`). Determinismo offline exigido por `hyperframes-f13/SKILL.md` (prohibido `Math.random()`, `Date.now()`, `fetch()`, CDNs). (**A**)
- **Catálogo Registry:** `hyperframes catalog --json` devuelve **448 ítems** desde caché local (`work/hyperframes_cache`). Sin embargo, `hyperframes add <nombre>` **requiere acceso a red** (`hyperframes-registry/SKILL.md:25`). En disco existen **solo 5 archivos** recuperados en `knowledge/audiovisual/hyperframes-registry/compositions/`:
  1. `beat-freeze-cut.html` (875 líneas): transición completa con congelado, pulso, corte en beat y dos planos A/B.
  2. `camera-dolly-zoom.html` (355 líneas): rig CSS 3D con invariante exacto `P(t) / d(t) = constante` y 5 arcos de profundidad.
  3. `components/icon-morph-beat.html` (258 líneas): subcomposición `<template>` con pares de paths SVG de igual topología y pulso.
  4. `components/match-cut.html` (310 líneas): subcomposición `<template>` con geometría compartida y corte duro en fotograma exacto sin crossfade.
  5. `components/bottom-up-letters.html` (105 líneas): divisor de texto determinista en spans `.hf-bottom-up-letters-char`.
  *(Nota: `Warm Grain` no existe con ese nombre en el catálogo; la búsqueda `warm grain` devuelve `grain-overlay`, `grain-field`, etc., ninguno instalado localmente — **A**.)*

**Uso real en Fábrica 13:** HyperFrames se usa hoy **casi exclusivamente como renderizador de un único `<canvas>` + GSAP dummy timeline** (`C.mountMasterTimeline` solo hace `tl.to({t:0}, {t:DUR, onUpdate: () => renderFrame(t)})`). **Ninguno de los 5 bloques del Registry se montó mediante `data-composition-src`** en las producciones recientes (`data-composition-src: 0` en ambos `film.js`/`index.html` — **A**). En *La trampa del camino fácil* (`film.js:780-781`), la recreación manual de `Camera Dolly Zoom` incluso **rompió la ecuación del efecto**: escribió `dzRig.style.transform = translateZ(0px)` fijo en vez de `translateZ(P - d)`, eliminando el desplazamiento de cámara del efecto Hitchcock (**A**).

---

## 10. Remotion y motores propios

### 10.1 Remotion (`remotion/`)

- **Estado:** Remotion `4.0.544` está instalado y soportado por `f13_tool.py` (`check-chapter --engine remotion` corre `tsc --noEmit`; `render-chapter --engine remotion` llama a `@remotion/cli`). Contiene `ReiniciaMasterVideo.tsx`, `SceneRouter.tsx` (52 KB) y 79 componentes React catalogados. (**A/B**)
- **Uso reciente:** **0 de las 10 producciones** de 2026-12-08 y 2026-12-09 usaron Remotion. Todas usaron HyperFrames (**A**). Su uso quedó confinado a producciones anteriores a 2026-12-03 (`memoria_videos.json`, **C**).
- **Fricción de combinación:** aunque `assemble` puede concatenar MP4s de distintos motores (misma resolución y FPS), combinar Remotion y HyperFrames dentro de una misma pieza exige mantener dos árboles de código, dos relojes y dos procesos de render separados; ningún flujo automatiza el paso de estado entre ambos (**B/D**).

### 10.2 Motores propios (`F13Cinema`, `F13Motion`, `F13 Raster`)

- **`F13Cinema` (`assets/f13_kit/f13_cinema.js`, 418 líneas):** útil como capa de conveniencia para Canvas 2D (cámara 2D, `shakeEnvelope`, grano/viñeta cacheados, subtítulos karaoke y montaje de timeline GSAP). **Efecto secundario arquitectónico (D):** al centrar el scaffold en `#scene-canvas` + `renderAtTime(t)` imperativo, empuja al agente a dibujar todo manualmente en Canvas 2D frame a frame en lugar de usar timelines declarativos de GSAP, plugins (`Flip`, `MorphSVG`, `MotionPath`) o subcomposiciones HTML de HyperFrames Registry.
- **`F13Motion` (`assets/f13_kit/f13_motion.js`, 29 líneas):** contiene únicamente `twoBone(origin, goal, upper, lower, bend)` y `sampleTrail(sceneTime, lagSeconds, stateAt)` (**A**). Es una utilidad geométrica mínima, no un sistema de animación de personajes.
- **`F13 Raster` (`f13_raster.py`, 7.4 KB):** helper Python (Pillow + NumPy + FFmpeg) extraído de los experimentos `E01–E03`. Sin uso en las 10 producciones recientes (**A/C**).

---

## 11. Sistema de personajes y actuación

### 11.1 Capacidades reales actuales

No existe un sistema de personajes reutilizable en HyperFrames. Cada producción que necesita un personaje lo programa desde cero dentro de su `film.js` (o usa `CharacterScenes.tsx` en Remotion, inactivo). Las únicas piezas reutilizables son `F13Motion.twoBone` (IK de 2 segmentos) y `F13Cinema.getWorldAnchor` (**A**).

### 11.2 Análisis forense del personaje «Pivote» (*La trampa del camino fácil*)

Inspección directa de `videos/f13_ag_20261209_184006_la-trampa-del-camino-facil-75s/compositions/ch01/film.js`:

- **Construcción 2D (`drawPivote2D`, líneas 89–238):** cápsula de torso (`roundRect`), cabeza (`roundRect`), visor oscuro con 2 círculos de ojos, cejas condicionales por `expr` (`curious`, `relieved`, `panicked`, `focused`, `determined`), 2 brazos y 2 piernas resueltos con `solveIK` (que acota el alcance al `91%` de `upper + lower`), parpadeo periódico cada `3.4 s` y respiración sinusoidal. **Sin boca**, sin rotación 3/4, sin manos articuladas.
- **Defecto clave observado en código (`film.js:98, 639-879`):** aunque `drawPivote2D` acepta `footL` y `footR` como parámetros, **en las 10 llamadas a `drawPivote2D` en todo el archivo nunca se pasan `footL` ni `footR`** (conteo de `footL`: 3 apariciones, todas dentro de la propia definición de `drawPivote2D` — **A**). En consecuencia, cuando Pivote «corre» en la Secuencia 05 (`runX = 540 + Math.sin(lt * 3.2) * 140`, línea 768) o camina escribiendo la línea en la Secuencia 07 (`x: lerp(440, 1340, k)`), **sus piernas permanecen completamente quietas y el personaje se desliza patinando sobre el suelo**.
- **Construcción 3D (`p3d`, líneas 319–347):** primitivos Three.js (`CapsuleGeometry` para torso, `BoxGeometry` para cabeza, brazo y piernas, `CylinderGeometry` para la llave). Sin articulación de codo ni rodilla; rotación simple en hombro y cadera derecha.
- **Causa observable de por qué algunos personajes se ven pequeños o rígidos (A/D):** en `drawPivote2D`, el personaje mide ≈`260 px` de alto en un lienzo de `1080 px` (≈24% de la altura) y se renderiza con `scale = 1` por defecto sobre fondos vacíos sin escenografía ni planos medios/primeros planos; sumado a la ausencia de ciclo de caminata y de contactos físicos reales con los objetos de `Matter.js` (Pivote no es un cuerpo en el mundo `Matter.js`, solo se dibuja al lado de la pila de bloques).


---

## 12. Referencias audiovisuales y conocimiento creativo

### 12.1 Inventario real de referencias (`knowledge/audiovisual/`)

- **35 originales MP4** en `knowledge/audiovisual/originales/` (`151.5 MB` en total, `76 301` fotogramas, `2 543.30 s`), catalogados en `inventario.csv` (`R01–R35`) con SHA-256, duración, resolución, FPS y métricas RGB/audio (`analisis-temporal.md`). (**A**)
- **Distribución real del corpus (`inventario.csv`):** **28 verticales** (`576×1024`), **6 horizontales** (`1024×576`: `R06`, `R13`, `R15`, `R24`, `R29`, `R32`) y **1 de otra relación** (`R27`, `576×720`). Además, **al menos 10 de los 35 son tutoriales o catálogos de herramientas de IA/motion** (`R02`, `R03`, `R08`, `R09`, `R16`, `R18`, `R20`, `R21`, `R26`, `R27`, `R33`, `R34`, `R35`), no piezas narrativas largas. (**A**)
- **Estado de revisión del corpus (`inventario.csv` y `revision-perceptiva.md`):** los 35 archivos figuran explícitamente como `MUESTREADO; continua pendiente` en visual y `DECODIFICADO; escucha pendiente` en audio. **Ninguna de las 35 referencias ha sido evaluada perceptivamente en reproducción continua y escucha real.** (**A/C**)
- **Documentación derivada:** `corpus.md` (59 KB), `temporal/R01.json–R35.json`, `sources/investigacion_forense_audiovisual.md` (99.7 KB, análisis de 22 videos `V01–V22`) y `sources/ampliacion_tecnica_avanzada.md` (46.2 KB, patrones `R01–R10`). (**A**)

### 12.2 Uso real durante la producción

Las referencias **permanecen casi por completo como documentación pasiva** (**A/D**):
- No existe ningún vínculo ejecutable entre `R01–R35` (o `C01–C18` / `R01–R10`) y código reutilizable en `assets/f13_kit/`.
- El índice `INDEX.md` advierte explícitamente *«no cargar todos los archivos a la vez»* por límite de contexto. En las dos últimas producciones, el agente leyó `SKILL.md` (que resume en 7 líneas algunos IDs `R19`, `R25`, etc.) pero **no abrió `corpus.md`, `investigacion_forense_audiovisual.md` ni `ampliacion_tecnica_avanzada.md`**. (**A**)

---

## 13. Skills, agentes e instrucciones

### 13.1 Inventario de instrucciones locales

| Fuente | Ubicación | Tamaño | Prioridad / Tipo |
|---|---|---|---|
| `AGENTS.md` | Raíz | 6.5 KB | **Autoridad operativa principal** (bajo prompt del usuario) |
| `reinicia-f13-director` | `.agents/skills/reinicia-f13-director/` | 43 archivos, 510 KB | Guía creativa, referencias y revisión artística |
| `reinicia-longform-producer` | `.agents/skills/reinicia-longform-producer/` | 7 archivos, 33 KB | Guía técnica, comandos CLI, voz, mezcla, QA y empaquetado |
| `hyperframes` + `hyperframes-cli` + `hyperframes-f13` + `hyperframes-registry` | `.agents/skills/hyperframes*/` | 115 archivos, 1.44 MB | Contrato HyperFrames, CLI, invariantes Windows y Registry |
| `gsap-core` + `gsap-plugins` + `gsap-timeline` | `.agents/skills/gsap-*/` | 3 archivos, 40 KB | Referencia oficial GSAP |
| `remotion-best-practices` + `remotion-to-hyperframes` | `.agents/skills/remotion*/` | 210 archivos, 629 KB | Referencia Remotion y migración a HyperFrames |
| `CREATIVE_MEMORY.md` + `REUSABLE_CATALOG.md` | `knowledge/audiovisual/` | 27 KB | Memoria cualitativa y catálogo de reutilización |

### 13.2 Reglas en código vs. reglas solo en texto

- **Aplicadas por código (`f13_tool.py` / `hyperframes_backend.py` / `f13_free_voice.py`):** determinismo básico (`lint` detecta `Math.random()`, `Date.now()`, `fetch()`), `billingEnabled=false` en Gemini TTS, derechos de SFX (`VERIFIED` vs `UNVERIFIED_LEGACY`), calibración RMS de SFX vs. voz, límites de LUFS/True Peak en `assemble`, higiene técnica de miniaturas (techo ≤ 75/100) y bloqueo `auto_publish: false`. (**A/B**)
- **Dependientes exclusivamente de la interpretación del modelo:** diseño artístico, calidad de actuación, evitar fondos vacíos o tramos inmóviles, reutilizar realmente implementaciones en lugar de simularlas, consultar `CREATIVE_MEMORY.md`, elegir motor, y reportar con precisión qué bibliotecas se usaron realmente. **El sistema no detecta si un agente ignora una herramienta, carga un `<script>` sin invocarlo o simplifica en exceso una demo de Lemo-Opuscar.** (**A**)
- **Contradicciones / sobrecarga documental:** existen **≈2.65 MB** de archivos en `.agents/skills/` y **>170 KB** de informes en `knowledge/audiovisual/sources/`. Además, `hyperframes-registry/SKILL.md` instruye enviar telemetría (`events`/`feedback`) mientras `hyperframes-f13/SKILL.md` prohíbe toda telemetría externa; y `config.json` / `automation_policy.json` siguen apuntando a Remotion + Edge/Fenrir frente a `AGENTS.md` (HyperFrames + Modo Libre). (**A**)
- **Diferencias operativas Codex vs. Antigravity:** en `docs/F13_MANUAL_OPERATIVO.md:26` figuran revisiones históricas firmadas por «Codex Work» (hasta 30/11/2026) y en `lemo-opuscar-catalog.md:4` se indica explícitamente «Uso correcto en Antigravity/Windows». No hay registros sistemáticos comparativos entre ambos agentes en el repositorio (**E**).

---

## 14. Flujo completo de producción

Recorrido real verificado (**A**) en las producciones recientes de Modo Libre:

| Etapa | Responsable | Automatización real | Artefacto de salida |
|---|---|---|---|
| 1–4. Prompt, enfoque, guion | Usuario / Agente | **0%** (manual/LLM) | `voice_script.json` |
| 5–8. Dirección artística, herramientas, referencias, storyboard | Agente | **0%** (improvisado en contexto; sin esquema obligatorio) | Ninguno obligatorio (implícito en `film.js`) |
| 9–10. Voz y alineación | `f13_tool.py voice` | **100%** (Gemini TTS + caché SHA-256 + Faster-Whisper `base`) | `audio/ch01_voice.wav`, `ch01_words.json`, `packaging/subtitles.srt` |
| 11. Scaffold | `f13_tool.py scaffold-chapter` | **100%** (hardlinks NTFS de `f13_kit` + `subtitles_data.js`) | `compositions/ch01/` |
| 12–13. Programación de escenas y animación | Agente | **0%** (agente escribe `index.html` y `film.js` desde cero) | `compositions/ch01/index.html`, `film.js`, `assets/vendor/` |
| 14–15. SFX y música | Agente (plan) + `mix-audio` (mezcla) | **50%** (tiempos elegidos a mano por agente; mezcla/ducking/RMS automáticos) | `audio_mix_plan.json`, 3 stems `output/*_master.wav` |
| 16–18. Previsualización y QA | `check-chapter` + Agente (lectura de PNG) | **50%** (lint + snapshots + contact sheet automáticos; juicio visual por agente sobre stills) | `qa/ch01_contact_sheet.png` |
| 19–20. Render y ensamblaje | `render-preflight`, `render-chapter`, `assemble` | **100%** | `chapters/ch01_video.mp4`, `output/final_1080p.mp4`, `technical_report.json`, `rights_report.json` |
| 21–23. Miniaturas, SEO y entrega | Agente (HTML/JSON) + `thumbnails-free` + `package` | **70%** | `miniaturas_seo/`, `packaging/thumbnail_1280x720.png`, `packaging/seo.json` |
| 24–25. Aprobación y aprendizaje | Humano (Gonzalo) | **0%** (manual; `auto_publish: false`) | Entrada manual en `CREATIVE_MEMORY.md` / `creative_history.json` |

---

## 15. Dirección audiovisual y decisiones creativas

**Hallazgo central (A/D):** No existe ninguna metodología operativa ejecutable que traduzca las decisiones de dirección (hook, escala, encuadre, ocupación espacial, densidad de microacontecimientos, humor, anticipación, payoff) en código o restricciones verificables. Todas residen como prosa en `AGENTS.md`, `reinicia-f13-director/SKILL.md` y `direction-and-cinema.md`.

**Controles ausentes:** el sistema **no mide ni bloquea**:
- Porcentaje de espacio vacío en pantalla (ej. Pivote ocupando 24% de altura sobre fondo liso en *La trampa*).
- Tramos donde solo se mueve la cámara o donde el personaje se desliza sin mover las piernas.
- Repetición de composiciones o paletas entre secuencias.
- Penetraciones geométricas, *z-fighting*, contactos falsos o texto que roza a un personaje (como ocurrió con `REINICIA` y la cabeza de Pivote en `74.40 s` de *La trampa*).
- Pérdida de ritmo o aburrimiento.

---

## 16. Voz, música y diseño sonoro

### 16.1 Proveedores y derechos (`f13_tool.py voice-providers`, **A**)

| Proveedor | Estado | Derechos | Notas verificadas |
|---|---|---|---|
| **Gemini TTS** (`f13_free_voice.py`) | Activo | `GEMINI_FREE_TIER_VERIFY_TERMS` (verificación humana comercial pendiente) | 18 voces (`Achird`, `Orus`, `Charon`, `Fenrir`, `Kore`, etc.). Soporta `style_prompt` por bloque. Requiere `billingEnabled=false` verificado vía `F13_CLOUD_READ_TOKEN` (expira a 1 h) o `F13_GEMINI_CLOUD_ADC=1`. |
| **Kokoro Local** (`work/f13_kokoro`, 421 MB) | Disponible (offline) | `COMMERCIAL_VERIFIED_APACHE2` | Rechazado por Gonzalo (4/10, prosodia plana, no rioplatense). |
| **Edge TTS** | Disponible (online) | `PRIVATE_REVIEW_ONLY` | Prohibido para publicación comercial. |
| **External** | Disponible (offline) | `USER_OWNED_EXTERNAL_AUDIO` | Audio grabado por humano, alineado con Faster-Whisper. |

### 16.2 Causa documentada y verificada de inconsistencia vocal (**A**)

La inspección de `work/f13_gemini_tts_quota.json` y de los metadatos de caché (`audio/cache/*.json`) de las dos últimas producciones revela una **causa técnica concreta** de los cambios de timbre/acento dentro de un mismo video:
- El nivel gratuito de Gemini impone **10 solicitudes/día** para `gemini-3.8-flash-tts` y `gemini-3.8-flash-lite-tts` (`work/f13_gemini_tts_quota.json`).
- Cuando esos modelos agotan cuota diaria, `f13_free_voice.py` hace **fallback silencioso fragmento por fragmento** entre `gemini-3.1-flash-tts-preview` y `gemini-2.5-flash-preview-tts`.
- **Evidencia A en *Estar ocupado* (7 fragmentos, todos pidiendo `Achird` + `gemini-3.8-flash-lite-tts`):** 5 fragmentos salieron con `gemini-3.1-flash-tts-preview` y **2 con `gemini-2.5-flash-preview-tts`**.
- **Evidencia A en *La trampa* (9 fragmentos, todos pidiendo `Achird` + `gemini-3.8-flash-lite-tts`):** 4 fragmentos salieron con `gemini-3.1-flash-tts-preview` y **5 con `gemini-2.5-flash-preview-tts`**.
- Mezclar dos generaciones distintas de modelos TTS (`2.5` y `3.1`) dentro de una misma narración explica directamente que fragmentos consecutivos suenen con timbre, acento o cadencia ligeramente distintos.

### 16.3 Verificación de subtítulos vs. audio pronunciado (**A**)

En `scripts/f13_word_aligner.py:148-235`, `_reconcile_script_tokens()` alinea los timestamps de Whisper **sobre el texto exacto del guion** (`script_tokens`), preservando la ortografía del guion y calculando `exact_anchor_ratio` (fracción de palabras donde Whisper coincidió exactamente). Sin embargo, **`scripts/f13_tool.py` nunca lee, registra ni valida `exact_anchor_ratio`** (0 apariciones en `f13_tool.py`, **A**). Si el TTS omite, inventa o altera una palabra, el subtítulo igual muestra el texto del guion interpolado sin emitir ninguna alerta.

### 16.4 Música y SFX

- **Música:** 11 pistas verificadas en `remotion/public/music_acts/` (`3` MP3 `act1–3`, `8` WAV mono `44.1 kHz` de `24.0 s` exactos `f13p312_*.wav`, **A**). Política por defecto: `MUSIC_DISABLED_BY_DEFAULT`, activable vía `music_tracks` en `audio_mix_plan.json` (con ducking automático bajo voz).
- **SFX:** `129` WAVs en disco (`115` `VERIFIED` comerciales + `14` `UNVERIFIED_LEGACY` bloqueados) + `11` procedurales (`procedural:click|pop|tick|whoosh|thump|ding|chime|riser|shutter|heartbeat|stamp`). `mix-audio` mide RMS-a-RMS en ventanas de solape con voz y reporta `masking_risk_ids` y `under_audible_ids` (**A**).

---

## 17. Historial completo de producciones

### 17.1 Producciones con artefactos completos en disco (10 carpetas verificadas, **A**)

| Fecha | ID / Carpeta | Dur. | Motor | LOC | Libs medidas en código | Voz (script / real) | LUFS / TP | Revisión |
|---|---|---:|---|---:|---|---|---|---|
| 2026-12-08 | `assets/videos/f13_ag_20261208_120826_teatro-fantasma-3m` | 185.2 s | HyperFrames | 5 612 | Three.js (671), F13Cinema (5) | Gemini `Charon` (8 frags) | −14.1 / −1.8 | `creatively_reviewed: true` (origen no registrado, **E**) |
| 2026-12-08 | `assets/videos/f13_ag_20261208_163230_pensar-demasiado-3m` | 165.9 s | HyperFrames | 6 151 | F13Cinema (35) | Gemini `Charon` (10 frags) | −14.2 / −1.7 | Pendiente |
| 2026-12-08 | `assets/videos/f13_ag_20261208_202034_cerebro-vida-infeliz-3m` | 170.1 s | HyperFrames | 1 287 | F13Motion (8), F13Cinema (13) | Gemini `Orus` (5 frags) | −14.0 / −1.8 | Pendiente |
| 2026-12-08 | `assets/videos/f13_ag_20261208_205702_cerebro-prefiere-infelicidad-3m` | 161.6 s | HyperFrames | 1 122 | F13Cinema (14) | Edge `JorgeNeural` | −14.5 / −1.8 | Pendiente |
| 2026-12-08 | `assets/videos/f13_ag_20261208_212855_vida-pasa-sin-darte-cuenta-3m` | 177.0 s | HyperFrames | 800 | F13Motion (8), F13Cinema (14) | Edge `JorgeNeural` | −14.1 / −1.8 | Pendiente |
| 2026-12-08 | `assets/videos/f13_ag_20261208_215837_prision-invisible-3m` | 151.0 s | HyperFrames | 751 | F13Motion (4), F13Cinema (13) | Edge `JorgeNeural` | −14.0 / −1.8 | Pendiente |
| 2026-12-08 | `assets/videos/f13_ag_20261208_231337_tiempo-pasa-rapido-doc-intro` | 66.0 s | HyperFrames | 433 | F13Motion (4), F13Cinema (10) | Edge `JorgeNeural` | −14.1 / −2.0 | Pendiente |
| 2026-12-09 | `assets/videos/f13_ag_20261209_013229_cerebro-sabotea-objetivos` | 12.4 s | HyperFrames | 649 | F13Cinema (6) | Gemini `Charon` (1 frag) | −13.9 / −2.0 | Visual por fotogramas (**C**) |
| 2026-12-09 | `videos/f13_ag_20261209_181052_estar-ocupado-no-avanzar-60s` | 60.0 s | HyperFrames | 1 273 | Three.js (56), F13Cinema (4) | Gemini `Achird` (7 frags, 3.1+2.5) | −14.1 / −1.9 | Visual por muestras; perceptivo pendiente |
| 2026-12-09 | `videos/f13_ag_20261209_184006_la-trampa-del-camino-facil-75s` | 75.0 s | HyperFrames | 1 154 | Three (56), Matter (10), Rough (10), F13Cinema (5), F13Motion (4), p5 (3), D3 (2) | Gemini `Achird` (9 frags, 3.1+2.5) | −14.0 / −1.8 | Visual por muestras; perceptivo pendiente |

*(Además existen `assets/videos/experimentos_audiovisuales_20261208` [E01–E03 sin MP4 final en esa raíz] y `work/preview_craft_20261206`.)*

### 17.2 Producciones documentadas en `CREATIVE_MEMORY.md` / `creative_history.json` **sin carpeta local encontrada** (**C / E**)

| Título | Evidencia disponible | Estado en disco |
|---|---|---|
| *El secuestro del tiempo* (apertura 66 s) | Valoración humana Gonzalo: **4/10** (monotonía, fondos pasivos, voz Kokoro rechazada) — `CREATIVE_MEMORY.md:46,61` (**C**) | No encontrada (distinta de `tiempo-pasa-rapido-doc-intro` que usa Edge) |
| *El espectador invisible* | Nota puntual sobre iris recortado en 0–0.8 s — `CREATIVE_MEMORY.md:67` (**C**) | **No encontrada** (**E**) |
| *Por qué perdés el interés en todo después de unos días* (3m24s) | Entrada en `CREATIVE_MEMORY.md:68` y `creative_history.json:105` (**C**) | **No encontrada** (**E**) |
| *El precio de posponer* (89.0 s) | Feedback humano + 5 bugs de código documentados en `CREATIVE_MEMORY.md:69` (**C**) | **No encontrada** (**E**) |
| *Lo que queda fuera de la foto* (180.0 s) | Entrada en `CREATIVE_MEMORY.md:70` (**C**) | **No encontrada** (**E**) |

---

## 18. Análisis forense de las últimas producciones

### A. *El espectador invisible*
- **Estado de evidencia: E (no verificado en código/MP4).** No existen archivos de esta producción en `C:\Users\Usuario\yt-fabrica`. La única referencia local es una línea en `CREATIVE_MEMORY.md:67` sobre un defecto de recorte de iris en `0–0.8 s` resuelto mediante deformación localizada. No es posible realizar análisis forense de su código ni de sus capas.

### B. *Estar ocupado no significa estar avanzando* (`60.0 s`, `videos/f13_ag_20261209_181052_estar-ocupado-no-avanzar-60s`)
- **Método real (A):** `index.html` + `gears.js` (117 L, adaptado de Lemo-Opuscar `precise-mechanism`) + `film.js` (953 L).
- **Qué funcionó técnicamente:** 1800 frames exactos, `-14.1 LUFS`, `0` errores de lint, render en 4m18s, 3D cel-shaded legible en Acto 1 y Actos 6–7, `Camera Dolly Zoom` en `#dz-stage` con ecuación `P(t) = d(t)` correctamente implementada.
- **Defectos y simplificaciones comprobados en código (A):**
  1. **Reutilización parcial/nominal:** no montó ningún bloque HTML de HyperFrames Registry (`data-composition-src: 0`), no usó `gsap.to`/`timeline` fuera del ticker de `mountMasterTimeline` (`gsap.: 0`), ni importó módulos de `microgame` o `flat-space-explainer`.
  2. **Inconsistencia vocal oculta:** mezcló `gemini-3.1-flash-tts-preview` (5 fragmentos) y `gemini-2.5-flash-preview-tts` (2 fragmentos) bajo la misma etiqueta `Achird`.
  3. **Recorte manual de audio:** `voice_master_raw.wav` duraba `60.192 s` y `film.js` `60.0 s`, lo que hizo fallar `assemble` (`>100 ms` de diferencia) y obligó a recortar `192 ms` finales con FFmpeg.
  4. **Informe independiente de Gemini:** no localizado en el repositorio (**E**); solo se conocen las conclusiones citadas en el encargo del usuario.

### C. *La trampa del camino fácil* (`75.0 s`, `videos/f13_ag_20261209_184006_la-trampa-del-camino-facil-75s`)
- **Método real (A):** `index.html` + `gears.js` (117 L) + `film.js` (904 L), cargando 10 scripts en `assets/vendor/`.
- **Aporte real vs. aporte nominal por tecnología (A):**
  - **Three.js (real, básico):** 4 escenas 3D con primitivos (`Capsule`/`Box`/`Cylinder`) para Pivote 3D y engranajes `gears.js`.
  - **Matter.js (real, limitado):** pre-simulación determinista de 14 bloques cayendo en Seq 05 (`preSimulateMatterBarrier`, líneas 502–535). Sin interacción física con Pivote.
  - **RoughJS (real, limitado):** 6 primitivas (`rectangle`, `circle`, `line`) en Seq 06 tras parchear `Math.random()` en la copia local de `rough.js`.
  - **F13Motion (parcial con bug):** `twoBone` usado en brazos y piernas de Pivote 2D, pero **`footL`/`footR` nunca se animaron en ninguna de las 10 llamadas**, haciendo que el personaje patine con piernas rígidas.
  - **D3.js y p5.js (nominales):** 1 llamada a `d3.linkHorizontal()` y 36 círculos simples en `p5` en Seq 04.
  - **GSAP `Flip`, `MorphSVGPlugin`, `MotionPathPlugin` (100% nominales):** cargados en `index.html`, **0 llamadas en `film.js`**.
  - **Camera Dolly Zoom (roto en código):** línea 781 fija `translateZ(0px)` en lugar de `translateZ(P - d)`.
  - **Solapamiento visual final:** en `final @ 74.40s` (`final_contact_sheet.png`), la cabeza de Pivote 3D roza la letra `R` de `REINICIA`.
  - **Voz:** misma mezcla `gemini-3.1` (4 frags) + `gemini-2.5` (5 frags).


---

## 19. Análisis de la brecha entre referencias y resultados

¿Por qué Fábrica 13 todavía no alcanza de forma consistente la calidad, dinamismo y dirección artística de las referencias pese a tener decenas de herramientas instaladas?

| Hipótesis causal | Evidencia a favor | Evidencia en contra / matiz | Grado de confianza |
|---|---|---|---|
| **1. "Ilusión de inventario" (instalado ≠ utilizable)** | De 99 estilos Lemo-Opuscar solo 3 tienen demo ejecutable; de 448 bloques Registry solo 5 están en disco; 79 componentes Remotion no son usables en HyperFrames; el agente escribe `film.js` desde cero en ≈900 líneas por video (**A**). | Three.js, Matter.js, RoughJS, GSAP y `gears.js` sí funcionan localmente cuando se invocan con cuidado. | **Alta (A/D)** |
| **2. Ausencia de retroalimentación de movimiento continuo y escucha real** | El agente solo ve *contact sheets* estáticos (`ch01_contact_sheet.png`, `final_contact_sheet.png`) y **nunca reproduce el MP4 ni escucha el WAV** (**A**). Así escapan piernas patinando, ritmos lentos, saltos de timbre 2.5↔3.1 y aburrimiento. | Los *contact sheets* sí permitieron atrapar bugs graves (404 de `f13_motion.js`, márgenes, solapes). | **Alta (A)** |
| **3. Simplificación extrema bajo presión de entrega en un solo turno** | En *Estar ocupado* y *La trampa*, las 3 demos Lemo-Opuscar (≈7 400 líneas combinadas) se redujeron a un único `film.js` de ≈900 líneas con primitivos geométricos simples (`roundRect`, `BoxGeometry`, `CapsuleGeometry`) (**A**). | *Teatro Fantasma* (`5 612` LOC) y *Pensar demasiado* (`6 151` LOC) demuestran que el sistema tolera composiciones mucho más elaboradas si se invierte más tiempo/capítulos. | **Alta (A/D)** |
| **4. Falta de validación creativa automática + aprobación solo técnica** | `assemble` devuelve `ok: true` y `technically_complete: true` aunque el video tenga personajes patinando, bibliotecas cargadas sin uso o texto tocando la cabeza del protagonista (**A**). | Ningún linter automático puede sustituir por completo el criterio artístico humano. | **Alta (A)** |
| **5. Prompts sobrecargados de requisitos de herramientas** | Cuando un encargo pide usar 8–10 tecnologías distintas en 75 s, el agente dedica presupuesto a "tocar todas las casillas" (D3 = 1 curva, p5 = 36 círculos, GSAP plugins = 0 llamadas) en lugar de pulir 2 técnicas a nivel profesional (**A/D**). | El encargo aclaraba que la asignación era orientativa; el defecto es tanto de interpretación del agente como de la densidad del prompt. | **Media-Alta (D)** |
| **6. Limitaciones de hardware** | CPU dual-core Intel i7-7500U + Intel HD 620 + 20 GB RAM; render 60–75 s tarda 4–5 min (**A**). | El hardware **no impide** buen diseño 2D/SVG/Canvas/Three.js ligero; *Teatro Fantasma* (3 min en Three.js) se renderizó en esta misma máquina. Es un factor de fricción en iteración, no la causa principal de pobreza artística. | **Media (A/D)** |
| **7. Inconsistencia vocal por cuota gratuita** | Mezcla automática de `gemini-2.5` y `gemini-3.1` en el mismo video por agotamiento de cuota de 10 req/día en `3.8` (**A**). | Afecta solo la continuidad vocal, no la calidad visual. | **Alta (A)** |

---

## 20. Validación técnica y perceptiva

| Nivel | Qué controla el sistema hoy | Dónde vive | Qué **no** detecta |
|---|---|---|---|
| **Técnica** | Resolución, FPS, H.264/yuv420p/BT.709, AAC 48 kHz, decodificación `-xerror`, desfase audio-video (`≤100 ms`), LUFS/dBTP, silencios anómalos, lint determinista (`Math.random`/`Date.now`/`fetch`), derechos SFX/música, espacio en disco. | `f13_tool.py`, `hyperframes_backend.py`, `f13_vocal_mastering.py` (**A**) | Todo lo artístico, narrativo y de movimiento. |
| **Visual por muestras** | Captura de stills en timestamps elegidos + tiras de 4 frames en transiciones (`--transitions`) + `final_contact_sheet.png` + `preview_legibilidad_movil.png`. | `check-chapter`, `assemble`, `thumbnails-free` (**A**) | Movimiento entre muestras (piernas quietas, tirones, velocidad real), micro-jitter, *z-fighting* fuera de los timestamps muestreados. |
| **Perceptiva y creativa** | **Ningún control automatizado.** `technical_report.json` separa explícitamente `technically_complete` de `creatively_reviewed` (que queda `false` salvo intervención manual). | `AGENTS.md`, `f13_tool.py:2972-2976` (**A**) | Entretenimiento, ritmo, actuación, humor, naturalidad vocal, coherencia de timbre entre fragmentos. |

**Conclusión (A):** Una producción puede superar el 100% de los controles técnicos y de *contact sheet* y seguir siendo visualmente básica, rígida o aburrida.

---

## 21. Hardware, rendimiento y eficiencia

### 21.1 Entorno de ejecución medido (**A**)

- **CPU:** Intel Core i7-7500U @ 2.70 GHz (**2 núcleos físicos, 4 hilos lógicos**).
- **GPU:** Intel HD Graphics 620 (`1 GB` VRAM reportada, driver `31.0.101.2145`).
- **RAM:** `19.88 GB` (~20 GB).
- **OS:** Microsoft Windows 10 Pro.
- **Almacenamiento:** `~23.76–24.04 GB` libres en `C:` (preflight requiere ~3.3–3.7 GB para 60–75 s).
- **Runtimes:** Node `v20.18.1`, Bun `1.4.4`, Python `3.15.1`, FFmpeg `9.0.2-essentials`.

### 21.2 Tiempos reales medidos en esta sesión (**A**)

| Etapa | *Estar ocupado* (60 s, 1800 f) | *La trampa* (75 s, 2250 f) |
|---|---:|---:|
| Síntesis voz `Achird` + alineación Faster-Whisper `base` | `1m 11s` (7 frags) | `1m 17s` (9 frags) |
| Mezcla 3 stems (`mix-audio`) | `13 s` | `15 s` |
| `check-chapter` (lint + ~41–44 snapshots + contact sheet) | `49 s` | `48 s` (tras fix) |
| Render HyperFrames (`--workers 2 --crf 22 --browser-gpu auto`) | `4m 18s` (≈7.0 fps efectivos) | `5m 02s` (≈7.4 fps efectivos) |
| `assemble` + `thumbnails-free` | `~24 s` | `19 s` |

**Diagnóstico de rendimiento (A/D):** El cuello de botella en producción corta (60–75 s) **no es el render** (~4–5 min es totalmente manejable), sino el **retrabajo por errores evitables** (p. ej. 404 de `f13_motion.js`, `Math.random()` en `rough.js`, recorte de `192 ms` de audio, regeneraciones de `thumbnails_spec.json` por metadatos faltantes).

---

## 22. Costos y autonomía

- **Coste directo en USD (A):** `0.00 USD`. Todo el pipeline local (HyperFrames, Three.js, Matter.js, FFmpeg, Faster-Whisper, SFX verificados/procedurales) es gratuito y offline; Gemini TTS corre bajo guardia `billingEnabled=false` verificada por Cloud API (`f13_free_voice.py`).
- **Límites críticos gratuitos (A):**
  - Gemini TTS `3.8-flash-tts` y `3.8-flash-lite-tts`: **10 solicitudes/día** en Free Tier (`work/f13_gemini_tts_quota.json`). Una pieza de 9 fragmentos consume casi toda la cuota diaria de un modelo y empuja al fallback mixto `3.1`/`2.5`.
  - Token de lectura Cloud (`F13_CLOUD_READ_TOKEN`) caduca cada ~1 hora; requiere `F13_GEMINI_CLOUD_ADC=1` para refresco automático.
  - Derechos comerciales de Gemini TTS Free Tier: `GEMINI_FREE_TIER_VERIFY_TERMS` (`commercial_cleared: false`, requiere verificación humana antes de monetizar).
  - Publicación: siempre manual (`auto_publish: false`).

---

## 23. Aprendizaje acumulado

Análisis de `knowledge/audiovisual/CREATIVE_MEMORY.md` y `config/creative_history.json` (**A/C**):
- **Aciertos registrados:** rechazo de Kokoro, separación de voz por unidad emocional, acotar IK al `91%` del alcance, prioridad de acción sobre tarjetas estáticas, revisión de solapes en *contact sheets*.
- **Brecha entre «almacenar» y «aplicar»:** aunque `CREATIVE_MEMORY.md:69` ya registró reglas claras (*sin tramos muertos*, *continuidad matemática*, *no sobrecargar en un solo bloque*), en las producciones posteriores **reaparecieron defectos de la misma familia**: personajes rígidos sin caminar (`footL`/`footR` sin animar), texto rozando al protagonista en el cierre (`74.40 s`), y sobredeclaración de herramientas usadas.
- **Conclusión (A/D):** `CREATIVE_MEMORY.md` funciona hoy como **bitácora pasiva**, no como aprendizaje operativo reforzado por pruebas o checklists ejecutables.

---

## 24. Matriz integral de problemas

| # | Problema | Tipo | Evidencia | Componente / Archivo | Impacto creativo | Impacto técnico | Causa confirmada / Hipótesis | Confianza |
|---|---|---|---|---|---|---|---|---|
| P1 | **Reutilización nominal de implementaciones** (Lemo-Opuscar 3/99 demos, Registry 5/448 bloques, GSAP plugins cargados con 0 llamadas) | Estructural | **A** | `REUSABLE_CATALOG.md`, `film.js` de últimas 2 prod. | **Muy alto** (calidad muy inferior a demos) | Medio | Falta de integración plug-and-play + presión por entregar en un turno | Alta |
| P2 | **Ceguera perceptiva del agente** (sin reproducción continua ni escucha) | Estructural | **A** | `check-chapter`, `assemble` | **Muy alto** (no detecta aburrimiento, patinaje ni ritmo) | Bajo | Solo existen stills y métricas técnicas | Alta |
| P3 | **Mezcla silenciosa de modelos TTS (`2.5` + `3.1`) en un mismo video** | Estructural | **A** | `f13_free_voice.py`, `work/f13_gemini_tts_quota.json` | **Alto** (cambios de timbre/acento) | Medio | Cuota de 10 req/día en 3.8 + fallback por fragmento | Alta |
| P4 | **Sin compuerta de fidelidad audio↔subtítulos** (`exact_anchor_ratio` ignorado) | Estructural | **A** | `scripts/f13_word_aligner.py:227`, `scripts/f13_tool.py` | Medio | Medio | Métrica calculada pero no consumida | Alta |
| P5 | **Ausencia de sistema de personajes y actuación reutilizable** | Estructural | **A** | `assets/f13_kit/f13_motion.js` (29 L) | **Muy alto** (personajes rígidos/patinando) | Bajo | Solo existe `twoBone`; cada video improvisa su rig | Alta |
| P6 | **Desconexión de los 79 componentes Remotion** respecto al motor activo (HyperFrames) | Estructural | **A/B** | `remotion/src/`, `AGENTS.md` | Alto (capital técnico ocioso) | Bajo | Cambio de arquitectura Remotion → HyperFrames sin migración | Alta |
| P7 | **Configuraciones y documentación contradictorias / obsoletas** | Estructural | **A** | `config.json`, `automation_policy.json`, `REUSABLE_CATALOG.md` | Medio (confunde al agente) | Medio | Evolución rápida sin limpieza de contratos heredados | Alta |
| P8 | **Defectos puntuales en *La trampa*** (`footL`/`footR` sin animar, Dolly Zoom con `translateZ(0)`, cabeza tocando `REINICIA` en `74.4 s`) | Puntual | **A** | `videos/...trampa.../film.js:98,781,883` | Alto | Bajo | Falta de QA por ráfagas en movimiento y de verificación de encuadre final | Alta |
| P9 | **Parche manual requerido en `rough.js` por `Math.random()`** | Puntual | **A** | `hyperframes_backend.py` lint vs `rough.js` | Bajo | Medio | Linter escanea `assets/vendor/` sin excluir librerías de terceros con seed explícito | Alta |
| P10 | **Referencias `R01–R35` sin revisión perceptiva y mayormente verticales/tutoriales** | Estructural | **A/C** | `knowledge/audiovisual/inventario.csv` | Alto | Bajo | Revisión continua pendiente; desajuste de formato (28/35 verticales) | Alta |

---

## 25. Evidencia para evaluadores externos

### 25.1 Contrato mínimo de `voice_script.json` (`f13_tool.py voice`)
```json
{
  "schema_version": 1, "provider": "gemini-tts", "voice": "Achird",
  "model": "gemini-3.8-flash-lite-tts", "global_speed": 1.0,
  "aligner": "faster-whisper", "whisper_model": "base",
  "chapters": [{
    "chapter_id": "ch01",
    "fragments": [{
      "line_id": "ch01_01", "pause_before_ms": 300, "pause_after_ms": 600,
      "preserve_exact_timing": true, "style_prompt": "Dirección tonal:", "text": "Texto."
    }]
  }]
}
```

### 25.2 Evidencia de mezcla de modelos TTS dentro de un mismo video (*La trampa*, `audio/cache/*.json`)
```text
0324b8c5 model=gemini-2.5-flash-preview-tts timing=faster_whisper_base voice=Achird
3b58c449 model=gemini-3.1-flash-tts-preview timing=faster_whisper_base voice=Achird
41e2664d model=gemini-2.5-flash-preview-tts timing=faster_whisper_base voice=Achird
84653345 model=gemini-2.5-flash-preview-tts timing=faster_whisper_base voice=Achird
8f40dd9d model=gemini-3.1-flash-tts-preview timing=faster_whisper_base voice=Achird
```

### 25.3 Fragmento real de `F13Motion` (`assets/f13_kit/f13_motion.js`, archivo completo: 29 líneas)
```js
function twoBone(origin, goal, upper, lower, bend = 1) {
  const dx = goal.x - origin.x, dy = goal.y - origin.y;
  const distance = Math.hypot(dx, dy);
  const ux = distance ? dx / distance : 1, uy = distance ? dy / distance : 0;
  const reach = Math.min(upper + lower, Math.max(Math.abs(upper - lower), distance));
  const end = { x: origin.x + ux * reach, y: origin.y + uy * reach };
  const along = reach ? (upper ** 2 - lower ** 2 + reach ** 2) / (2 * reach) : 0;
  const away = Math.sqrt(Math.max(0, upper ** 2 - along ** 2)) * (bend < 0 ? -1 : 1);
  return { joint: { x: origin.x + ux * along - uy * away, y: origin.y + uy * along + ux * away }, end };
}
```

### 25.4 Fragmento de bug real en *La trampa del camino fácil* (`film.js:768-782`)
```js
// Pivote se desplaza horizontalmente sin pasar footL/footR -> piernas congeladas
const runX = 540 + Math.sin(lt * 3.2) * 140;
drawPivote2D(ctx, { x: runX, y: 760, t, expr: "panicked", lookX: 1,
  armL: { dx: -75, dy: -35 + Math.sin(lt * 10) * 20 },
  armR: { dx: 75, dy: -35 - Math.sin(lt * 10) * 20 } });
// Camera Dolly Zoom sin translateZ(P - d) -> efecto Hitchcock anulado
dzStage.style.perspective = `${d.toFixed(1)}px`;
dzRig.style.transform = `translateZ(0px)`;
```

---

## 26. Preguntas abiertas para la evaluación independiente

1. ¿La arquitectura actual (un CLI utilitario + agente escribiendo `film.js` imperativo desde cero en HyperFrames) es adecuada para alcanzar calidad audiovisual consistente, o requiere una capa intermedia declarativa / biblioteca real de escenas y rigs?
2. ¿El cuello de botella principal está en el sistema (falta de componentes ejecutables y QA de movimiento), en los agentes (simplificación bajo contexto/turno único y sobredeclaración), en la metodología (prompts que piden demasiadas herramientas a la vez) o en la interacción de los tres?
3. ¿Qué capacidades faltan realmente (ej. revisión por video/audio multimodal nativa, rig de personajes reutilizable, bloqueo de fallback mixto de modelos TTS) frente a las que ya existen pero permanecen desaprovechadas (Remotion, GSAP plugins, Lemo-Opuscar `precise-mechanism`/`microgame`/`flat-space-explainer`)?
4. ¿Por qué las 35 referencias documentadas no se traducen en resultados equivalentes y qué mecanismo concreto cerraría esa brecha?
5. ¿Qué impide que los agentes monten directamente bloques de HyperFrames Registry o módulos completos de Lemo-Opuscar en lugar de reescribir versiones reducidas?
6. ¿Qué explica que errores ya documentados en `CREATIVE_MEMORY.md` vuelvan a aparecer en producciones nuevas?
7. ¿Cómo mejorar sustancialmente el entretenimiento, la actuación y la dirección artística sin aumentar los costos ni romper el límite de 0 USD?
8. De todo lo existente en Fábrica 13: ¿qué debería conservarse tal cual, qué debería corregirse, qué debería eliminarse y qué arquitecturas alternativas merecen estudiarse?

---

## 27. Entregable final, limitaciones y archivos adicionales mínimos

- **Archivo generado:** `C:\Users\Usuario\yt-fabrica\INFORME_INTEGRAL_FABRICA_13.md`
- **Limitaciones principales de esta investigación:**
  1. Sin reproducción continua ni escucha real de MP4/WAV (toda evaluación visual proviene de *contact sheets* y código).
  2. Cinco producciones históricas (*El espectador invisible*, *El secuestro del tiempo*, *Por qué perdés el interés*, *El precio de posponer*, *Lo que queda fuera de la foto*) y el «informe independiente de Gemini» no se encuentran en el disco local (`E`).
  3. Sin repositorio `git` accesible para auditar commits históricos.
- **Archivos mínimos sugeridos si los evaluadores externos desean profundizar:**
  1. `AGENTS.md` y `.agents/skills/reinicia-f13-director/SKILL.md`
  2. `scripts/f13_tool.py` y `f13_free_voice.py`
  3. `assets/f13_kit/f13_cinema.js` y `assets/f13_kit/f13_motion.js`
  4. `videos/f13_ag_20261209_181052_estar-ocupado-no-avanzar-60s/compositions/ch01/film.js` y `videos/f13_ag_20261209_184006_la-trampa-del-camino-facil-75s/compositions/ch01/film.js`
  5. `knowledge/audiovisual/CREATIVE_MEMORY.md` y `knowledge/audiovisual/IMPLEMENTACIONES_RECUPERADAS.md`
  6. Los MP4 finales de *Estar ocupado* y *La trampa* (para evaluación perceptiva real por un modelo o humano con capacidad audiovisual).
