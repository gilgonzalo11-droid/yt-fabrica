# Índice Maestro de Conocimiento Audiovisual — REINICIA Studio (Fábrica 13)

Índice de divulgación progresiva (**no cargar todos los archivos a la vez**). Consultar únicamente las referencias relevantes al estilo, lenguaje visual y etapa activa de cada episodio.

## 1. Investigación Forense, Competitiva y Técnica Avanzada (Local)
- [investigacion_audiovisual_reinicia.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/sources/investigacion_audiovisual_reinicia.md) — Investigación competitiva y audiovisual aplicada de **10 videos largos exitosos (5 EN + 5 ES, 5–15 min)** inspeccionados cuadro a cuadro en YouTube (`0/3/5/10/15/30 s` y `25–95%`), documentación oficial de retención de YouTube, diagnóstico práctico de REINICIA y principios transferibles de hooks, storytelling, cohesión estética, actuación y diseño sonoro.
- [investigacion_forense_audiovisual.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/sources/investigacion_forense_audiovisual.md) — Análisis de 22 videos de referencia (psicología, retención, encuadre, transiciones, dirección visual, ritmo editorial y diseño sonoro).
- [ampliacion_tecnica_avanzada.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/sources/ampliacion_tecnica_avanzada.md) — Animación procedural, librerías deterministas, principios adaptativos y ampliación ejecutable **`R01`–`R10`** (§10: actuación espacial `R05`, motion design espacial avanzado `R09`, tipografía semántica `R04`, continuidad intra-episodio `R07`, visualización diegética `R08` y metáforas físicas progresivas `R10`, adaptados a 16:9).

## 2. Biblioteca Lemo-Opuscar (MIT, 100 estilos en 15 estaciones)
- Catálogo rápido de las 15 estaciones: [lemo-opuscar-catalog.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/lemo-opuscar-catalog.md)
- Guías maestras de dirección y reloj determinista:
  - [DIRECTOR.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/lemo-opuscar/DIRECTOR.md) — Jerarquía: sonido -> ritmo -> cámara -> dirección; silencios antes de giros; cortes J/L.
  - [TECHNIQUE.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/lemo-opuscar/TECHNIQUE.md) — Reloj determinista `render(t)`, capas visuales y lectura visual (`readcheck`).
  - [MY-STYLES.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/lemo-opuscar/MY-STYLES.md) — Reglas para derivar estilos propios validando siempre 1 style frame antes de escalar.
- Estilos individuales bajo demanda: `knowledge/audiovisual/lemo-opuscar/styles/<slug>/STYLE.md` (gramática, materiales, cámara, pitfalls) y `styles/<slug>/DEMO.md` (59 recetas ejecutables con motores de pincel/capas/fórmulas — abrir solo el estilo elegido para el episodio; nunca cargar los 100 a la vez).

## 3. Skills Técnicas Disponibles Localmente (`.agents/skills/`)
- **Producción Long-Form (Maestra):** `.agents/skills/reinicia-longform-producer/SKILL.md`
- **HyperFrames (HTML/CSS/SVG/Canvas/GSAP determinista):** `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `hyperframes-f13`
- **GSAP (Core, Timelines, Plugins gratuitos):** `gsap-core`, `gsap-timeline`, `gsap-plugins`
- **Remotion (React/TS 1080p, 79 componentes opcionales):** `remotion-best-practices`, `remotion-to-hyperframes`
- **Operación y vigilancia de servicios locales:** `reinicia-orquestador`

## 4. Conocimiento Editorial y Catálogos Propios de Fábrica 13
- `reinicia-editorial-engine/` — Identidad editorial REINICIA, voz narrativa, estructuras psicológicas, catálogo de los 79 componentes opcionales (`knowledge/f13_catalogs.json`) y 8 estilos base.
- `config/f13_asset_rights_catalog.json` — Registro comercial de los 115 SFX verificados, 11 pistas musicales verificadas (disponibles en `mix-audio` con `music_enabled: true`) y fuentes.
- `assets/references/` — Trío 3D original de REINICIA (personajes de referencia cuando el episodio requiera continuidad de identidad en Flow o ilustración).

## 5. Capacidades Operativas Destiladas (Sin Clonar Repositorios Redundantes)
Los principios útiles de referentes open-source y de los 22 videos (`V01`–`V22`) ya viven operativos dentro de `.agents/skills/reinicia-longform-producer/references/` y `scripts/f13_tool.py`:
1. **Sistemas visuales, `C01`–`C18`, `R01`–`R10` y librerías deterministas (`HyperFrames` / `GSAP` / `Remotion` / `Lemo-Opuscar` / `Three.js` / `Matter.js` / `D3` / `p5.js` / `RoughJS`):** dirección creativa y catálogo operativo en `.agents/skills/reinicia-longform-producer/references/direction-and-cinema.md`, [REUSABLE_CATALOG.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/REUSABLE_CATALOG.md) (§4–§5) y [ampliacion_tecnica_avanzada.md](file:///C:/Users/Usuario/yt-fabrica/knowledge/audiovisual/sources/ampliacion_tecnica_avanzada.md) (§10), con reloj determinista (`window.__timelines` / `useCurrentFrame()`).
2. **Retención, hooks, EDL y empaquetado (`investigacion_audiovisual_reinicia.md` / `youtube-agent-skill`):** Frame 0 *in media res* con acontecimiento y bucle abierto (validando título + miniatura en los primeros `5–15 s`), Prueba del Silencio, encadenamiento causal con rehooks y callbacks, mapeo Transcripción -> EDL por timestamps reales (`Faster-Whisper` CPU `int8`), variedad de planos/ángulos y publicación siempre humana (`auto_publish: false`).
3. **Investigación local con evidencia (`last30days` adaptado offline + Radar local):** `scripts/f13_tool.py research` contrastando memoria interna (`memoria_videos.json`) y tendencias locales sin APIs externas pagas.
4. **Rigor de ingeniería y verificación continua (`ECC` / `Lemo-Opuscar readcheck` / `HyperFrames seam-gate`):** checkpoints SHA-256 por capítulo, compuerta de Style Frame y `ch01`, tiras de 4 fotogramas en transiciones (`check-chapter --transitions`), 3 stems 48 kHz + SFX procedurales (`procedural:<kind>`) con calibración RMS-a-RMS y reporte honesto de derechos.
