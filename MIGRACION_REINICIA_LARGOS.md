# MIGRACIÓN TOTAL Y AUDITORÍA — REINICIA STUDIO (VIDEOS LARGOS / FÁBRICA 13)

- **Repositorio auditado:** `c:\Users\Usuario\yt-fabrica`
- **Clasificación detectada:** **Videos Largos únicamente** (`1920×1080`, `16:9`, `30 fps` — REINICIA Studio / Fábrica 13). El proyecto hermano `REINICIA-SHORTS` no vive dentro de este repositorio y `AGENTS.md` lo declara explícitamente externo y en solo lectura.
- **Modo de auditoría:** Estrictamente solo lectura del código existente. Cero archivos existentes modificados, refactorizados, formateados ni eliminados. Cero secretos o valores reales de credenciales copiados.

---

====================================================================
1. IDENTIFICACIÓN DEL WORKSPACE, ÁRBOL COMPLETO Y STACK TÉCNICO
====================================================================

### 1.1 Sistema(s) en el repositorio y puntos de entrada principales
- **Sistema residente:** **REINICIA Studio — Fábrica 13 (Videos Largos 16:9 horizontal, 1920×1080, 30 fps)**.
  - **Videos Shorts:** No implementado en este repositorio (`AGENTS.md` solo indica conservar hardlinks compartidos y `REINICIA-SHORTS` estrictamente en solo lectura como carpeta externa; existen algunos componentes/helpers en Remotion con soporte responsive 9:16 como `SafeAreaFrame` y `f13_phase4_render_checks.mjs`, pero la producción, configuración y todos los episodios en `videos/` son 16:9 largos).
- **Punto de entrada CLI principal activo (Fábrica 13 Directa / HyperFrames + Remotion):**
  - `./.venv/Scripts/python.exe -B scripts/f13_tool.py <subcomando>` (33 subcomandos en `scripts/f13_tool.py`, 5.124 líneas).
- **Puntos de entrada secundarios / auxiliares activos:**
  - `bun run trends:daily` / `bun run trends:weekly` → `scripts/trend-scan.mjs` (Radar de tendencias).
  - `./.venv/Scripts/python.exe -B scripts/f13_services.py start|status|stop [--service flow]` (control del puente Flow `:5050` en modo `observe_only`).
  - `./.venv/Scripts/python.exe -B youtube_oauth.py` (OAuth 2.0 PKCE, Analytics read-only, subida `private`/`unlisted`).
  - Motor Remotion (`remotion/package.json`): `bunx --bun remotion studio src/index.ts` y `bunx --bun remotion render src/index.ts ReiniciaMaster --concurrency=2 --crf=22`.
  - Render HyperFrames nativo: `bun .\node_modules\hyperframes\dist\cli.js render <projectDir> -o <outputMp4> -f 30 -q standard --crf=22 --workers=2 --frames-cache-dir="off"`.
  - Motor editorial portable (`reinicia-editorial-engine/`): `./.venv/Scripts/python.exe reinicia-editorial-engine/validators/validate_editorial_package.py <package.json>`.

---

### 1.2 Árbol completo de carpetas y archivos relevantes
*(Excluyendo `node_modules/`, `.venv/`, `__pycache__/`, `dist/`, `out/`, `.hyperframes/` internos y archivos `.mp4`. El repositorio no tiene carpeta `.git/`.)*

```text
c:\Users\Usuario\yt-fabrica\
├── .env                                   (1.018 B — solo nombres de variables listados en §1.4)
├── .gitignore                             (205 B)
├── AGENTS.md                              (5.400 B — autoridad operativa activa)
├── README.md                              (662 B)
├── package.json                           (1.132 B)
├── bun.lock                               (114.300 B)
├── requirements.txt                       (213 B)
├── config.json                            (1.832 B)
├── formatos.json                          (843 B)
├── historial.json                         (4.113 B — legado memoria_studio)
├── memoria_videos.json                    (80.831 B — legado memoria_studio)
├── tendencias.json                        (4.785 B)
├── thumbnail_editorial_brief.json         (32.075 B)
├── F13_THUMBNAIL_INTELLIGENCE_REPORT.md   (15.804 B)
├── INFORME_INTEGRAL_FABRICA_13.md         (78.148 B)
│
├── [Módulos Python en raíz — 37 archivos]
│   ├── analytics_engine.py                (39.889 B — legado/huérfano)
│   ├── artifact_integrity.py              (81.907 B — parcial/legado)
│   ├── automation_policy.py               (22.093 B — legado/huérfano)
│   ├── f13_context.py                     (6.968 B — legado)
│   ├── f13_editorial_analytics.py         (38.802 B — CLI standalone SQLite)
│   ├── f13_flow_identity.py               (28.639 B — activo)
│   ├── f13_free_voice.py                  (58.663 B — activo Gemini TTS)
│   ├── f13_local_voice.py                 (3.898 B — activo respaldo Kokoro)
│   ├── f13_raster.py                      (7.472 B — activo raster CPU Pillow/NumPy)
│   ├── f13_render_contract.py             (24.212 B — activo contrato media/hash)
│   ├── f13_render_runtime.py              (12.149 B — activo runtime/checkpoints)
│   ├── f13_retry_policy.py                (38.062 B — activo reintentos/presupuesto)
│   ├── f13_trio.py                        (932 B — helper trío)
│   ├── f13_vocal_mastering.py             (9.476 B — activo cadena FFmpeg vocal + EBU R128)
│   ├── f13_youtube_packaging.py           (13.504 B — CLI standalone)
│   ├── f13_youtube_reporting.py           (17.902 B — CLI standalone)
│   ├── flow_integration.py                (97.117 B — activo puente Flow :5050)
│   ├── hookscore.py                       (1.779 B — huérfano)
│   ├── hyperframes_backend.py             (52.639 B — activo HyperFrames 0.9.104 + ensamblado)
│   ├── media_tools.py                     (4.281 B — activo I/O atómico + FFmpeg)
│   ├── memoria_studio.py                  (24.363 B — legado)
│   ├── radar.py                           (21.998 B — activo radar YouTube/yt-dlp)
│   ├── reference_assets.py                (5.270 B — activo referencias canónicas)
│   ├── research_fallback.py               (7.200 B — huérfano Europe PMC/Crossref)
│   ├── security_utils.py                  (15.462 B — activo tokens/Host/Origin/anti-SSRF)
│   ├── seo_packaging.py                   (156.327 B — legado/huérfano)
│   ├── tendencias.py                      (87.132 B — activo radar nicho)
│   ├── thumbnail_audience_intelligence.py (12.216 B — sub-módulo miniaturas)
│   ├── thumbnail_copy_director.py         (95.891 B — sub-módulo miniaturas)
│   ├── thumbnail_editorial_intelligence.py(16.628 B — activo miniaturas)
│   ├── thumbnail_engine_f13.py            (187.287 B — activo miniaturas)
│   ├── thumbnail_promise_alignment.py     (14.625 B — activo miniaturas)
│   ├── thumbnail_semantic_art_director.py (46.398 B — activo miniaturas)
│   ├── thumbnail_typography_director.py   (167.260 B — activo tipografía miniaturas)
│   ├── video_analyzer.py                  (38.986 B — legado/huérfano)
│   ├── vidiq_mcp.py                       (10.440 B — legado: vidIQ eliminado según AGENTS.md)
│   └── youtube_oauth.py                   (56.865 B — activo OAuth 2.0 PKCE)
│
├── .agents/skills/
│   ├── reinicia-f13-director/             (SKILL.md, README.md, references/{direccion.md, voz-y-qa.md, revision-perceptiva.md, analisis-temporal.md, inventario.csv, corpus.md, temporal/R01..R35.json})
│   ├── reinicia-longform-producer/        (SKILL.md, references/{contracts-and-tools.md, direction-and-cinema.md, flow-and-assets.md, qa-and-scaling.md, thumbnails-and-seo.md, voice-and-sound.md})
│   ├── hyperframes-f13/                   (SKILL.md)
│   ├── gsap-core/                         (SKILL.md)
│   ├── gsap-plugins/                      (SKILL.md)
│   ├── gsap-timeline/                     (SKILL.md)
│   ├── hyperframes/                       (SKILL.md, assets/frame-presets/*, references/*, scripts/*)
│   ├── hyperframes-cli/                   (SKILL.md, references/*)
│   ├── hyperframes-registry/              (SKILL.md, examples/*, references/*)
│   ├── remotion-best-practices/           (SKILL.md, rules/*)
│   └── remotion-to-hyperframes/           (SKILL.md, references/*, scripts/*, assets/test-corpus/*)
│
├── .vscode/                               (extensions.json, launch.json, settings.json, tasks.json)
│
├── assets/
│   ├── avatars/README.txt
│   ├── broll/README.txt
│   ├── f13_kit/
│   │   ├── f13_base.css                   (164 líneas)
│   │   ├── f13_cinema.js                  (419 líneas)
│   │   ├── f13_craft.js                   (1.071 líneas)
│   │   └── f13_motion.js                  (29 líneas)
│   ├── references/
│   │   ├── index.json
│   │   ├── ref_01_20261116_025802_e5aa3b64.webp  (EL_AHORA — 1376×768)
│   │   ├── ref_02_20261116_025802_5c6c24c0.webp  (EL_MANANA — 1376×768)
│   │   └── ref_03_20261116_025802_f8f968dc.webp  (EL_HOY — 1376×768)
│   ├── videos/                            (10 carpetas históricas 2026-12-08/09)
│   └── voice_previews/
│
├── backups/                               (agentes_mp4_directo_20261207_213122/, consolidacion_f13_20261203_115525/, f13_phase5_20261129/, restore_pre_simplificacion_20261207.zip)
│
├── brand_core/
│   ├── estilo_visual.md                   (1.237 B)
│   ├── extension_system_prompt.md         (912 B)
│   ├── lecciones_postmortem.json          (323 B)
│   ├── personaje.json                     (2.470 B)
│   ├── pilares.md                         (715 B)
│   ├── reglas.md                          (1.512 B)
│   ├── trio_editorial.json                (397 B)
│   └── voz.md                             (2.699 B)
│
├── config/
│   ├── automation_policy.json             (1.710 B)
│   ├── creative_history.json              (19.501 B — 18 producciones registradas)
│   ├── f13_asset_rights_catalog.json      (471.955 B)
│   ├── f13_edge_voice_profiles.json       (862 B)
│   ├── f13_generative_scene.schema.json   (3.033 B)
│   ├── f13_qa_policy.schema.json          (713 B)
│   ├── f13_render_operations.schema.json  (4.938 B)
│   ├── f13_scientific_evidence.json       (1.616 B)
│   ├── f13_sound_library.json             (153.372 B)
│   ├── hyperframes_f13_skill.json         (2.515 B)
│   ├── models_registry.json               (9.042 B)
│   ├── motion_profiles.json               (4.238 B)
│   ├── timeline_schema.json               (4.659 B)
│   └── trends.json                        (452 B)
│
├── docs/
│   ├── produccion-hibrida.md              (4.358 B — activo)
│   ├── voz-emocional.md                   (2.383 B — activo)
│   ├── F13_MANUAL_OPERATIVO.md            (31.783 B — histórico)
│   ├── F13_PENDIENTES_Y_BLOQUEOS.md       (30.324 B — histórico)
│   └── seguridad/
│       ├── A2_1_auditoria_completa.md     (44.710 B)
│       └── A2_2_revision_independiente.md (24.795 B)
│
├── knowledge/audiovisual/
│   ├── INDEX.md, REUSABLE_CATALOG.md, CREATIVE_MEMORY.md, IMPLEMENTACIONES_RECUPERADAS.md
│   ├── lemo-opuscar-catalog.md, analisis-temporal.md, inventario.csv, revision-perceptiva.md
│   ├── sources/                           (investigacion_audiovisual_reinicia.md, ampliacion_tecnica_avanzada.md, investigacion_forense_audiovisual.md)
│   ├── evidencias/                        (full_scan.json, inventory.json, temporal/R01..R35.json)
│   ├── originales/                        (35 referencias .mp4 excluidas)
│   ├── lemo-opuscar/                      (DIRECTOR.md, TECHNIQUE.md, MY-STYLES.md, core/, styles/ [100 estilos])
│   └── hyperframes-registry/              (5 bloques recuperados HTML)
│
├── reinicia-editorial-engine/
│   ├── README.md, SKILL.md, INSTALL_NATIVE_SKILLS.md
│   ├── instructions/                      (core_workflow.md, longform_architecture.md, quality_and_style.md)
│   ├── knowledge/                         (brand_core.json, f13_catalogs.json, hook_formulas_21.json)
│   ├── rubrics/                           (editorial_rubric_100.json)
│   ├── schemas/                           (editorial_package.v1.schema.json)
│   ├── validators/                        (semantic_units.py, validate_editorial_package.py)
│   ├── workflows/                         (single_shot_longform.md, chunked_continuity_mode.md)
│   ├── platforms/                         (chatgpt/claude/gemini .md + _instructions.txt)
│   ├── portable/                          (CHATGPT/CLAUDE/GEMINI_INSTRUCCION_DIARIA.md, REINICIA_EDITORIAL_KNOWLEDGE_V1.md)
│   ├── references/                        (f13_contract_mapping.md, upstream_repos_attribution.md)
│   ├── examples/                          (sample_editorial_package.v1.json, sample_script_readable.md)
│   └── tests/                             (test_editorial_engine.py)
│
├── remotion/
│   ├── package.json, remotion.config.ts, tsconfig.json, data.json, frames.js
│   ├── public/
│   │   ├── bg_loops/                      (6 loops .mp4 excluidos)
│   │   ├── music_acts/                    (act1_tension.mp3, act2_analysis.mp3, act3_resolution.mp3 + 8 f13p312_*.wav)
│   │   └── sfx/                           (24 WAV raíz + sfx/f13p33/ [105 WAV procedurales])
│   ├── scripts/                           (contact-sheet.ts, make-sfx.mjs, qa-stills.ts, render-thumbnails.ts, validate-master-plan.ts, validate-motion-coverage.ts, validate-plan.ts)
│   └── src/
│       ├── index.ts, Root.tsx, ReiniciaMasterVideo.tsx, SceneRouter.tsx, Video.tsx, Intro.tsx
│       ├── ReiniciaThumbnail.tsx, QAGeometry.tsx, semantic-fidelity.ts, trio.ts
│       ├── types/master.ts
│       ├── editing/                       (EditedVideo.tsx, Scene.tsx, planner.ts, types.ts)
│       ├── motion-system/                 (types.ts, presets.ts, Transitions.tsx, animations.tsx, captionEngine.ts, KineticTypography.tsx, KineticCaptionSystem.tsx, Infographics.tsx, SceneTemplates.tsx, MotionDesignDemo.tsx, MotionCoverageShowcase.tsx)
│       └── components/
│           ├── [14 componentes HUD/Subtítulos/FX]
│           └── motion/
│               ├── shared.tsx, index.ts, RoughOverlay.tsx, Wireframe3DObject.tsx
│               ├── [55 componentes Motion Graphics .tsx]
│               └── procedural/            (index.ts, ProceduralBase.tsx, CharacterScenes.tsx, MindAndDataScenes.tsx, NarrativeAndWorldScenes.tsx)
│
├── scripts/
│   ├── f13_tool.py                        (241.672 B — 5.124 líneas — CLI principal)
│   ├── f13_craft_qa.py                    (50.451 B — 1.143 líneas — QA plan/código/video/audio)
│   ├── f13_word_aligner.py                (12.130 B — 330 líneas — Faster-Whisper CPU int8)
│   ├── f13_procedural_sfx.py              (7.138 B — 192 líneas — 11 SFX NumPy 48 kHz)
│   ├── build_f13_sound_library.py         (14.238 B — generador 105 SFX f13p33)
│   ├── generate_sfx_pack.py               (5.308 B)
│   ├── f13_services.py                    (6.156 B — daemon control Flow :5050)
│   ├── stage_f13_flow_bridge.py           (129.609 B — overlay extensión Flow verificado SHA-256)
│   ├── f13_render_segment.mjs             (1.050 B — Remotion render segmento mudo)
│   ├── f13_render_audio.mjs               (1.139 B — Remotion render audio WAV)
│   └── trend-scan.mjs                     (8.999 B — Bun trends daily/weekly)
│
├── tests/                                 (13 archivos: conftest.py, f13_execution_guard.py, f13_test_isolation.py, 6 test_*.py, 4 *.mjs harnesses)
│
├── videos/                                (8 carpetas de producción 2026-12-13..14)
│   ├── f13_ag_20261213_122808_el_precio_invisible_de_procrastinar/
│   ├── f13_ag_20261213_232436_por_que_perdes_el_interes/
│   ├── f13_ag_20261214_115115_vida_no_es_aburrida/
│   ├── f13_ag_20261214_143349_paradoja_de_salomon/
│   ├── f13_ag_20261214_173618_trampa_del_plan_b/
│   ├── f13_ag_20261214_184652_deja_de_vivir_opinion_ajena/  (← MÁS RECIENTE, 14/12/2026 21:09)
│   ├── f13_ag_20261214_por_que_te_saboteas/
│   └── f13_prueba_voz_multiparte_20261214/
│
└── work/                                  (cachés locales: f13_kokoro/, f13_whisper_cache/, hyperframes_cache/, f13_flow_receipts/, f13_service_logs/, f13_scientific_cache/, f13_editorial_analytics.sqlite3, f13_gemini_tts_quota.json, f13_gemini_tts_diagnostics.jsonl, .studio_local_token, youtube_oauth_token.json, etc.)
```

---

### 1.3 Stack técnico y versiones exactas

#### Runtimes del sistema verificados en vivo
- **OS:** Windows (PowerShell 5.1)
- **Node.js:** `v20.18.1`
- **npm:** `10.8.2`
- **Bun:** `1.4.4`
- **Python (`.venv`):** `Python 3.15.1`
- **Git:** No instalado en `PATH` y **no existe `.git`** en la raíz del repositorio (`Test-Path .git == False`).
- **FFmpeg / FFprobe:** `ffmpeg` no está en el `PATH` global de Windows; se resuelve en tiempo de ejecución desde:
  - `node_modules/@remotion/compositor-win32-x64-msvc/ffmpeg.exe` y `ffprobe.exe` (preferido para `hyperframes_backend.py` y `f13_render_contract.py`), y
  - `imageio-ffmpeg==0.8.1` en `.venv` (usado por `media_tools.ffmpeg_executable()`).

#### `package.json` (raíz — completo)
```json
{
  "name": "reinicia-studio",
  "private": true,
  "type": "module",
  "scripts": {
    "trends:daily": "bun run scripts/trend-scan.mjs",
    "trends:weekly": "bun run scripts/trend-scan.mjs --weekly"
  },
  "dependencies": {
    "@fontsource-variable/inter": "^5.3.0",
    "@fontsource/anton": "^5.3.0",
    "@fontsource/bebas-neue": "^5.3.0",
    "@fontsource/inter": "^5.3.0",
    "@fontsource/jetbrains-mono": "^5.3.0",
    "@fontsource/playfair-display": "^5.3.0",
    "@fontsource/poppins": "^5.3.0",
    "@fontsource/space-grotesk": "^5.3.0",
    "@remotion/cli": "^4.0.544",
    "@remotion/media-utils": "4.0.544",
    "@remotion/noise": "4.0.544",
    "@remotion/paths": "4.0.544",
    "@remotion/transitions": "4.0.544",
    "d3": "^7.9.2",
    "google-trends-api": "^4.9.2",
    "gsap": "^3.15.1",
    "hyperframes": "0.9.104",
    "matter-js": "^0.20.0",
    "p5": "^2.4.0",
    "react": "^19.3.1",
    "react-dom": "^19.3.1",
    "remotion": "^4.0.544",
    "roughjs": "^4.6.6",
    "three": "^0.187.0",
    "zod": "^4.6.7"
  },
  "devDependencies": {
    "@types/node": "^26.6.6",
    "@types/react": "^19.3.0"
  }
}
```

#### `remotion/package.json` (completo — usa `node_modules` de la raíz)
```json
{
  "name": "reinicia-remotion-engine",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "frames": "bun run frames.js",
    "make-sfx": "bun run scripts/make-sfx.mjs",
    "validate-plan": "bun run scripts/validate-plan.ts",
    "qa:stills": "bun run scripts/qa-stills.ts",
    "qa:contact-sheet": "bun run scripts/contact-sheet.ts",
    "render:thumbs": "bun run scripts/render-thumbnails.ts",
    "studio": "bunx --bun remotion studio src/index.ts",
    "render": "bunx --bun remotion render src/index.ts ReiniciaMaster --concurrency=2 --crf=22"
  }
}
```

#### `requirements.txt` y paquetes exactos instalados en `.venv` (`pip list --format=freeze`)
- **`requirements.txt`:** `requests>=2.31`, `Pillow>=10.0`, `imageio-ffmpeg>=0.5`, `yt-dlp>=2026.0`, `edge-tts>=7.0`, `faster-whisper>=1.2`, `playwright>=1.50`, `google-genai>=1.0`, `google-api-python-client>=2.0`, `google-auth-oauthlib>=1.0`, `numpy>=2.0`, `pydantic>=2.0`.
- **Versiones exactas instaladas en `.venv` (destacadas):**
  - `google-genai==2.33.0`, `google-api-python-client==2.201.0`, `google-auth==2.62.0`, `google-auth-oauthlib==1.5.0`
  - `faster-whisper==1.2.1`, `ctranslate2==4.9.2`, `tokenizers==0.23.3`, `av==19.0.2`, `huggingface_hub==2.6.0`
  - `edge-tts==7.3.1`, `playwright==1.65.1`, `yt-dlp==2026.10.26`
  - `imageio-ffmpeg==0.8.1`, `ImageIO==2.38.1`, `moviepy==0.2.3.1`, `pillow==13.0.0`, `numpy==2.5.4`
  - `pydantic==2.14.1`, `jsonschema==4.26.0`, `PyYAML==6.0.4`, `requests==2.34.2`, `httpx==0.28.1`, `aiohttp==3.14.5`
  - `Flask==3.1.3`, `fastapi==0.163.0`, `uvicorn==0.54.0`, `cryptography==50.0.2`, `tenacity==9.1.4`
- **`pyproject.toml`:** No implementado.

---

### 1.4 Variables de entorno (SOLO NOMBRES) y dependencias externas del sistema

#### Variables declaradas en `.env` (16 nombres exactos — cero valores copiados)
1. `GEMINI_API_KEY`
2. `MODEL`
3. `IMAGE_MODEL`
4. `OPENAI_API_KEY`
5. `OPENAI_MODEL`
6. `YOUTUBE_API_KEY`
7. `VIDIQ_MCP_ENABLED` *(legado — vidIQ eliminado en `AGENTS.md`, aún referenciado en `tendencias.py`)*
8. `VIDIQ_MCP_API_KEY` *(legado)*
9. `YT_KEY`
10. `YOUTUBE_OAUTH_CLIENT_ID`
11. `GOOGLE_OAUTH_CLIENT_ID`
12. `YOUTUBE_OAUTH_CLIENT_SECRET`
13. `GOOGLE_OAUTH_CLIENT_SECRET`
14. `YOUTUBE_OAUTH_REDIRECT_URI`
15. `F13_GEMINI_FREE_PROJECT`
16. `F13_GEMINI_CLOUD_ADC`

#### Variables de entorno adicionales leídas/exportadas por el código (SOLO NOMBRES)
- **Gemini / Cloud / TTS / LLMs alternativos:** `GOOGLE_API_KEY`, `F13_GEMINI_FREE_TTS`, `F13_CLOUD_READ_TOKEN`, `F13_VOICE_VERIFY_CACHE`, `F13_ENABLE_GROQ_FREE`, `GROQ_API_KEY`, `F13_ENABLE_OPENROUTER_FREE`, `OPENROUTER_API_KEY`, `ELEVENLABS_API_KEY`.
- **Render / HyperFrames / Remotion / Whisper:** `F13_RENDER_TEMP_DIR`, `F13_HYPERFRAMES_CLI`, `F13_CHROME_PATH`, `HYPERFRAMES_BROWSER_PATH`, `HYPERFRAMES_CACHE_DIR`, `HYPERFRAMES_EXTRACT_CACHE_DIR`, `HYPERFRAMES_FFMPEG_PATH`, `HYPERFRAMES_FFPROBE_PATH`, `HYPERFRAMES_TELEMETRY_DISABLED`, `HYPERFRAMES_NO_TELEMETRY`, `HYPERFRAMES_NO_UPDATE_CHECK`, `HYPERFRAMES_NO_AUTO_INSTALL`, `HYPERFRAMES_SKIP_SKILLS`, `DO_NOT_TRACK`, `HF_HUB_DISABLE_SYMLINKS_WARNING`, `TEMP`, `TMP`, `TMPDIR`.
- **Puente Flow / Servicios / Sistema:** `REINICIA_STUDIO_TOKEN`, `REINICIA_NO_BROWSER`, `F13_OBSERVE_ONLY`, `F13_NO_AUTO_LAUNCH_CHROME`, `F13_FLOW_PROVIDER_CONCURRENCY`, `F13_RETRY_STATE_PATH`, `YT_FABRICA_DIR`, `PYTHONDONTWRITEBYTECODE`.

#### Dependencias externas del sistema
- **Google Chrome (sistema):** `C:\Program Files\Google\Chrome\Application\chrome.exe` (usado por HyperFrames, Remotion `remotion.config.ts` y Playwright para capturas/renders HTML).
- **Playwright Chromium:** instalado vía `playwright==1.65.1` (para renderizar miniaturas HTML `1280×720` en `f13_tool.py package` / `thumbnails-free`).
- **FFmpeg / FFprobe locales:** `node_modules/@remotion/compositor-win32-x64-msvc/{ffmpeg.exe,ffprobe.exe,*.dll}` + `imageio-ffmpeg` en `.venv`.
- **Kokoro Offline TTS (`sherpa-onnx`):** binario local en `work/f13_kokoro/sherpa-onnx-v1.13.6-win-x64-shared-MD-Release/bin/sherpa-onnx-offline-tts.exe` + modelo `kokoro-multi-lang-v1_0` (`CPU`, 2 hilos, sin GPU).
- **Faster-Whisper CPU:** corre 100% en CPU (`device="cpu"`, `compute_type="int8"`, `vad_filter=False`, sin `onnxruntime`, caché en `work/f13_whisper_cache`).
- **GPU/CPU:** Render HyperFrames admite `--browser-gpu auto|hardware|software` con fallback automático a `software` ante crash ANGLE/WebGL; Remotion corre en Chrome local con `concurrency=2`.
- **Extensión Chrome externa + puente local Flow (opcional / legado):** `C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension` (ID Chrome `chrome-extension://lnadnaegfljibehcgclljdefggflfpkn`), servidor local `servidor_ia_flow.py` en `127.0.0.1:5050` (autenticado con `work/.studio_local_token`), carpeta de descargas `C:\Users\Usuario\Downloads`.
- **APIs externas:**
  - Google Gemini API (`generativelanguage.googleapis.com/v1beta/interactions` y `:generateContent`) + Google Cloud APIs de solo lectura (`apikeys.googleapis.com`, `cloudresourcemanager.googleapis.com`, `cloudbilling.googleapis.com`) para probar `billingEnabled == False` ($0).
  - YouTube Data API v3 + YouTube Analytics API (OAuth 2.0 PKCE + token local `work/youtube_oauth_token.json`).
  - Google Flow web (`flow.google.com` vía Browser integrado o puente `:5050` para Nano Banana 3 / Veo 3.1 - Lite).
  - Edge TTS (Microsoft neural speech, solo revisión privada) y Google Trends / YouTube Autocomplete (`yt-dlp`, gratis sin cuota).

---

====================================================================
2. REGLAS DE AGENTES, PROMPTS INTERNOS Y DOCUMENTACIÓN DEL REPO
====================================================================

### 2.1 Inventario de archivos de instrucciones, reglas y documentación encontrados
- **Archivos de agentes en raíz:** `AGENTS.md` (activo), `README.md` (activo). **No implementado:** `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.windsurfrules`, `.codex/*`.
- **Núcleo de marca (`brand_core/`, 8 archivos):** `reglas.md`, `voz.md`, `estilo_visual.md`, `personaje.json`, `trio_editorial.json`, `pilares.md`, `extension_system_prompt.md`, `lecciones_postmortem.json`.
- **Skills propias de REINICIA / F13 (`.agents/skills/`):**
  - `reinicia-f13-director/` (`SKILL.md`, `README.md`, `references/{direccion.md, voz-y-qa.md, revision-perceptiva.md, analisis-temporal.md, inventario.csv, corpus.md, temporal/R01..R35.json}`)
  - `reinicia-longform-producer/` (`SKILL.md`, `references/{contracts-and-tools.md, direction-and-cinema.md, flow-and-assets.md, qa-and-scaling.md, thumbnails-and-seo.md, voice-and-sound.md}`)
  - `hyperframes-f13/` (`SKILL.md`)
- **Skills vendoreadas/externas (`.agents/skills/`):** `gsap-core`, `gsap-plugins`, `gsap-timeline`, `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `remotion-best-practices`, `remotion-to-hyperframes`.
- **Motor editorial portable (`reinicia-editorial-engine/`):** `SKILL.md`, `README.md`, `instructions/{core_workflow.md, longform_architecture.md, quality_and_style.md}`, `workflows/{single_shot_longform.md, chunked_continuity_mode.md}`, `knowledge/{brand_core.json, f13_catalogs.json, hook_formulas_21.json}`, `rubrics/editorial_rubric_100.json`, `schemas/editorial_package.v1.schema.json`, `validators/{semantic_units.py, validate_editorial_package.py}`, `platforms/*`, `portable/*`, `references/*`.
- **Documentación (`docs/`):** `produccion-hibrida.md` (activo), `voz-emocional.md` (activo), `F13_MANUAL_OPERATIVO.md` (histórico), `F13_PENDIENTES_Y_BLOQUEOS.md` (histórico), `seguridad/{A2_1_auditoria_completa.md, A2_2_revision_independiente.md}`.
- **Memoria y conocimiento audiovisual (`knowledge/audiovisual/`):** `INDEX.md`, `REUSABLE_CATALOG.md`, `CREATIVE_MEMORY.md`, `IMPLEMENTACIONES_RECUPERADAS.md`, `lemo-opuscar-catalog.md`, `sources/{investigacion_audiovisual_reinicia.md, ampliacion_tecnica_avanzada.md, investigacion_forense_audiovisual.md}`.
- **Informes en raíz:** `INFORME_INTEGRAL_FABRICA_13.md`, `F13_THUMBNAIL_INTELLIGENCE_REPORT.md`.

---

### 2.2 Transcripción íntegra de `AGENTS.md` (Autoridad operativa activa)

> **REINICIA Studio — Fábrica 13**
> Producí localmente en **1920×1080, 16:9, 30 fps**. Entregá primero `output/final_1080p.mp4` y los tres stems a `48 kHz` (`voice_master.wav`, `sfx_master.wav`, `audio_master.wav`). SEO y miniaturas después, si se pidieron. La publicación es manual.
>
> **Invariantes operativos:**
> - **Autoridad y consulta a demanda:** `AGENTS.md` fija las reglas activas. Consultá `reinicia-f13-director` para narrativa, arte y criterio creativo; `reinicia-longform-producer` para CLI, voz, mezcla, QA y render; `hyperframes-f13` para invariantes locales de HyperFrames. Abrí solo la referencia pertinente de `knowledge/audiovisual/`.
> - **Modos y personajes:** Producción autónoma en modo **Libre**, **Híbrido** (Google Flow vía Browser + animación/código) o con material aportado por el usuario (`docs/produccion-hibrida.md`). Los personajes oficiales (`EL_HOY`, `EL_AHORA`, `EL_MANANA`) conservan su identidad canónica cuando aparecen.
> - **Rigor, idioma y límites:** Todo texto diegético o utilería en pantalla va **100 % en español**. Citá fuentes reales sin inventar datos y **evitá siempre diagnósticos o recomendaciones médicas/clínicas**. Respetá autorizaciones, cuota y límite de **USD 0** salvo ampliación expresa. Conservá hardlinks compartidos y `REINICIA-SHORTS` estrictamente en **solo lectura**.
>
> **Flujo de producción (5 fases):**
> 1. **Investigación, guion y planificación real.** Contrastar `config/creative_history.json` y `knowledge/audiovisual/sources/investigacion_audiovisual_reinicia.md` (referentes EN/ES, apertura `0–15 s` *in media res*, progresión causal *pero / por lo tanto*, rehooks y callback). Traducir esas decisiones en **`art_bible.json` y `storyboard.json` completos** antes de programar (`f13_tool.py validate-plan`). Si se delega a subagentes, entregarles `f13_tool.py plan-brief`. Si el guion está aprobado, respetar su contenido y orden.
> 2. **Voz definitiva y tiempos.** Fijar la locución antes de cerrar sincronías. Ruta emocional por defecto: **Gemini 3.8 Flash TTS multiparte** (con Flash-Lite de respaldo, `billing_off`, diálogo multi-hablante hasta 2 voces cuando la escena dramatice conflictos; no sustituir automáticamente por Edge/Kokoro; ver `docs/voz-emocional.md`). Evitar silencios muertos (`0,2–0,5 s` normales; `0,5–1 s` solo en pausas dramáticas sostenidas); si Gemini introduce silencios largos, recortarlos localmente y resincronizar con `align-audio` (Faster-Whisper).
> 3. **Estructura, recursos y dirección visual.** Elegir **composición continua modular** (`scaffold-composition` → `compositions/main/scenes/*.js`) o **capítulos** (`scaffold-chapter --all`) según convenga a la historia y duración, sin imponer ninguno universalmente. Explorar recursos ejecutables antes de improvisar gráficos rudimentarios (`f13_tool.py catalog --kind resources|demos|libs|registry|components` y `REUSABLE_CATALOG.md`): `F13Craft`, demos Lemo-Opuscar, HyperFrames Registry, Remotion, GSAP avanzado, Three.js, Matter.js, Rough.js, D3, p5 y `f13_raster.py`. Libertad total de herramientas (sin cuotas mínimas ni máximos). Usar imágenes estáticas (`drawMediaShot`) solo con intención artística; para actuación, diálogo o profundidad, separar capas (`F13Craft.drawFlowLayer` / `drawParallaxScene`), personajes articulados o 3D. Aplicar la **Prueba del Silencio**.
> 4. **Mezcla calibrada y QA funcional.** Usar `mix-audio` (`~−14 LUFS`, `−2 dBTP`) con música evolutiva verificada o sintetizada localmente en Python/NumPy (`USD 0`), J/L-cuts y Foley motivado; omitir `gain_db` o usar `"auto"` para auto-calibrar frente al *sidechain* y comprobar `music_audibility` en `audio_mix_report.json`. Ejecutar `check-chapter --burst` y `qa-check` como complemento de las hojas de contacto. Corregir defectos graves y los perceptibles que compensen; las métricas asisten la detección, no miden el entretenimiento por sí solas.
> 5. **Render, ensamblado y cierre.** Correr `render-preflight --duration <seg>` y un render de video a la vez. `assemble` genera `output/final_1080p.mp4` (tanto en modo continuo como por capítulos) junto con `technical_report.json` y `rights_report.json`. Registrar la pieza en `config/creative_history.json` e informar con honestidad qué se validó técnica/visualmente y qué queda pendiente de escucha/reproducción continua humana.
>
> **CLI y entorno local:** Entrada única `./.venv/Scripts/python.exe -B scripts/f13_tool.py <comando>` usando `node_modules` de la raíz. Flow vía Browser agrupando prompts (puente `:5050` opcional). OAuth y Radar vía `youtube_oauth.py`, `bun run trends:daily|weekly` o `f13_tool.py research` (**vidIQ eliminado**). Conservar componentes, estilos, SFX, música, referencias oficiales, kit, expedientes, OAuth, `.env`, memoria y respaldos.

---

### 2.3 Transcripción íntegra de `brand_core/` (8 archivos)

1. **`brand_core/personaje.json`:**
   - **`regla_oro`:** `"Usar SIEMPRE el bloque prompt_en exacto de cada personaje con vestimenta oscura completa de cuerpo entero (parte superior + pantalón largo oscuro) y cerrar con el sufijo cinematográfico oficial. Prohibido Pixar, Disney, torsos desnudos o ropa interior."`
   - **`closing_suffix_en`:** `", fully dressed in dark sleeved top and dark long pants, clean text-free environment with zero written letters or words on walls or boards, cinematic moody rim lighting, minimalist dark studio aesthetic, 16:9 widescreen"`
   - **`negative_prompt`:** `"text, watermark, letters, blurry, shirtless, bare chest, bare torso, naked, topless, underwear, boxers, shorts, Pixar, Disney, extra limbs, deformed hands"`
   - **`EL_AHORA`** (`#FFD60A` — El Ahora / El Ayer Amarillo Sólido): `"Stylized 3D CGI animation, cartoon CGI render, solid matte yellow-skinned male character fully dressed wearing a dark charcoal gray long-sleeve hoodie and dark gray long jogger pants, subtle tired under-eye circles, anxious and overwhelmed expression"`
   - **`EL_MANANA`** (`#9D4EDD` — El Mañana Violeta Sólido): `"Stylized 3D CGI animation, cartoon CGI render, solid matte violet-purple-skinned male character fully dressed wearing a relaxed dark slate long-sleeve sweater and dark navy long trousers, charismatic persuasive smirk"`
   - **`EL_HOY`** (`#00F5D4` — El Hoy Verde Agua / Menta Sólido): `"Stylized 3D CGI animation, cartoon CGI render, athletic solid matte teal-mint-skinned male character fully dressed wearing a fitted black crew-neck t-shirt and black long athletic trousers, calm, sharp and determined expression"`
   - **`PLANO_CONJUNTO`** (`#00F5D4`): combina los 3 character locks anteriores en una sola toma.
2. **`brand_core/trio_editorial.json`:**
   - `EL_AHORA`: `display_hex: "#FFD400"`, `narrative_role: "Nostalgia y peso del ayer"`, `aliases: ["AYER", "EL_AYER", "EL_AYER / PILOTO AUTOMÁTICO"]`.
   - `EL_MANANA`: `display_hex: "#9D4EDD"`, `narrative_role: "Excusa cómoda y tentación"`, `aliases: ["MANANA", "EL_MAÑANA"]`.
   - `EL_HOY`: `display_hex: "#00F5D4"`, `narrative_role: "Claridad y ejecución hoy"`, `aliases: ["HOY"]`.
3. **`brand_core/voz.md`:**
   - Idioma: español rioplatense natural con voseo consistente (`vos`, `tenés`, `hacé`, `fijate`, `mirá`, `pensá`, `dejá`). **Prohibido mezclar "tú" con "vos".**
   - Actitud: hermano mayor real, vivido, frontal y cercano (disciplina, fitness, estoicismo práctico, hábitos); ciencia/neurociencia solo si el enfoque elegido (`hibrido` o `cientifico`) lo pide.
   - Originalidad obligatoria: prohibido reciclar `"Son las 11:47 de la noche"`, `"Marcos, 32 años"`, `"bloque de 15 minutos"`, `"biología pura y dura"`, `"y acá está lo que nadie te dice"`.
   - Apertura directa (`0–4%`): frame 0 dentro de escena cotidiana concreta; cero saludos, cero presentaciones.
   - Frases de remate: máximo `12` palabras. Silencio dramático tras frase-golpe: `[SILENCIO 0.5s]`. Rehooks orgánicos cada `75–90 s`.
   - Cierre obligatorio (`93–100%`): imperativo seco + una acción concreta aplicable hoy. El canal se llama **Reinicia** (nunca "Reiniciar").
   - **Clichés prohibidos:** `"en el mundo de hoy"`, `"es importante destacar"`, `"sin lugar a dudas"`, `"en conclusión"`, `"sumérgete"`, `"desbloquea"`, `"vivimos en una era"`, `"increíble"`, `"poderoso"`, `"transformador"`, `"11:47"`, `"00:05"`, `"Marcos de 32 años"`.
4. **`brand_core/estilo_visual.md` (Style Bible V6):**
   - Motor estético: `Stylized 3D CGI animation, cartoon CGI render` (prohibido `Pixar` o `Disney`).
   - Prohibido torso desnudo (`no shirtless`, `no boxers`, `no bare chest`).
   - Cierre obligatorio de todo prompt: `, cinematic moody rim lighting, clean minimalist environment, no text in image, no letters, no watermarks, 16:9 widescreen`.
   - Ritmo largo horizontal 16:9: planos 3D de `5s–8s`, módulos Remotion `8s–15s`, alternar encuadres (`wide establishing shot`, `over-the-shoulder view`, `extreme close-up on hands/clock`, `medium shot`) sin repetir `asset_id` antes de `180 s`.
   - Prohibido meter pizarras/componentes en marcos Polaroid; Motion Graphics en Dark Mode `#070A0F` / `#080B10`.
5. **`brand_core/reglas.md` (Gates G1–G6 V6):**
   - `G1 (Portero)`: mínimo 5/6 criterios (Pilar, Demanda, Diferenciación, Profundidad 8–15 min, Potencial visual 16:9, Emoción cotidiana).
   - `G2 (Arquitecto)`: enfoque `experiencias` (default), `hibrido` o `cientifico`.
   - `G3 (Guionista)`: mínimo de palabras limpias en voseo rioplatense; cero acotaciones/JSON/IDs en texto hablado.
   - `G4 (Cirujano + Verificador)`: sanitización separando `spoken_text` y `visual_cues`.
   - `G5 (Ritmo Largo 16:9)`: planos 3D `5–8s`, Remotion `#070A0F/#080B10` `8–15s`, sin placa negra en `00:00`.
   - `G6 (Subtítulos + Empaque)`: `<ReiniciaBoxSubtitles />` (`Poppins`, `bottom: 108px`, `columnGap: 14px`) palabra por palabra, SFX y SEO.
6. **`brand_core/pilares.md`:** 5 pilares: (1) Disciplina y Entrenamiento, (2) Mentalidad y Estoicismo, (3) Hábitos y Vida Diaria, (4) Experiencias Cotidianas y Distracciones, (5) Identidad y Reinicio.
7. **`brand_core/extension_system_prompt.md`:** System prompt legado del operador visual conectado a `http://127.0.0.1:5055` (`GET /api/pending-scenes`, `POST /api/upload-scene`), repitiendo locks del Trío y prohibiciones de prompts.
8. **`brand_core/lecciones_postmortem.json`:** Postmortem `2026-11-15`: 9 videos largos previos promediaban `150–210 s` y 111 vistas por comportarse como Shorts horizontales; activó Gate G3 mínimo `8–12 min` (`1.120–1.680+` palabras) y 3 mecanismos profundos.

---

### 2.4 Reglas de Skills Activas (`.agents/skills/`) y Docs Operativos (`docs/`)

- **`.agents/skills/reinicia-f13-director/`:**
  - Exige traducir investigación (`investigacion_audiovisual_reinicia.md`, 10 largos EN/ES observados) en `art_bible.json` y `storyboard.json` verificados por `validate-plan` antes de programar.
  - Apertura `0–15 s` validando `Título × Miniatura` en 4 arquetipos (`in_media_res`, `character_conflict`, `experimental_paradox`, `perceptual_contrast`); cero logos previos, cero tesis revelada en frase 1.
  - Encadenamiento causal **"pero / por lo tanto"**, rehooks en valles de atención, callback visual transformado por acción real y **Prueba del Silencio** en cada beat.
  - Libertad tecnológica sin cuotas ni topes; prohíbe `drawMediaShot` como muleta para actuación/diálogo.
  - QA creativo en **3 niveles**: **Graves** (corregir siempre), **Perceptibles** (corregir si compensa), **Menores** (aceptar y cerrar). Aprendizajes registrados en `knowledge/audiovisual/CREATIVE_MEMORY.md` con etiquetas `[VERIFICADO]`, `[HIPÓTESIS]`, `[PENDIENTE]`.
  - Prohibido autoevaluarse 8/10 para autoaprobar; prohibido tocar `REINICIA-SHORTS`; distinguir siempre evidencia técnica de percepción humana (`REVISION_PERCEPTIVA_PENDIENTE`).
- **`.agents/skills/reinicia-longform-producer/`:**
  - Invariante de **hardlinks NTFS en solo lectura** en `compositions/<id>/assets/`: nunca editar un archivo enlazado sin romper el enlace y copiar antes.
  - Velocidad vocal de referencia: `~2,4–2,7 pal/s` (`~145–165 ppm`). Pausas `0,2–0,5 s` normales, `0,5–1 s` dramáticas.
  - Derechos de voz: `gemini-tts` (`GEMINI_FREE_TIER_VERIFY_TERMS`, `billing_off`), `external` (verificado comercial), `kokoro-local` (Apache-2.0, prosodia plana, no sustituto automático), `edge-tts` (`PRIVATE_REVIEW_ONLY`, prohibido publicar comercialmente o sustituir automáticamente).
  - Flow: ruta principal Browser integrado (reutilizar sesión/proyecto/referencias, nunca gastar créditos de video sin autorización); opción puente `:5050` con tope estricto **máximo 23 prompts por lote (nunca >= 24)** y `noAutoRetry: true`.
  - Miniaturas: higiene técnica binaria (`PASS`/`FAIL`) ≠ CTR (`ctr_prediction: null`, `auto_ctr_winner_allowed: false`, `human_creative_selection_required: true`). Tipografía default `editorial_flat`, soporte `0 palabras`, evaluar en Modo Oscuro + Claro + `168×94`.
- **`.agents/skills/hyperframes-f13/SKILL.md`:**
  - HyperFrames `0.9.104` (Apache-2.0, 0 USD). Prohibido `.clip` en `#sub-layer`. Determinismo offline obligatorio (`data-composition-id="main"`, `1920×1080`, `30 fps`, prohibido `Math.random()`, `Date.now()`, `fetch()`, CDNs). Excluidos `hyperframes publish`, telemetría y cloud pago.
- **`docs/produccion-hibrida.md`:** Protocolo de 5 pasos compartido por Codex y Antigravity para recibir guiones/investigaciones aprobadas (`import-editorial --approved`) y tomas del usuario en `<episodio>/recursos_usuario/`, generar `resource_requests` y `resource-prompts`, y retomar con `resume` + `episode-inputs --probe`.
- **`docs/voz-emocional.md`:** Reglas de Gemini 3.8 Flash TTS + fallback a Flash-Lite TTS, `style_prompt` + `delivery` en `speech_metadata.style`, `"fallback_voices"` explícito a Kokoro si la nube se agota, `commercial_cleared: true` + `rights_note` para publicación comercial, prohibición de enviar datos sensibles/personales al nivel gratuito de Gemini.
- **Docs históricos y seguridad:** `docs/F13_MANUAL_OPERATIVO.md` y `docs/F13_PENDIENTES_Y_BLOQUEOS.md` documentan el cierre de Fase 7 / Piloto A (30/11/2026) y llevan aviso explícito de documento histórico; `docs/seguridad/A2_1_auditoria_completa.md` y `A2_2_revision_independiente.md` documentan 17 hallazgos + 6 omisiones (XSS en `/callback` OAuth, CORS/CSRF/DNS Rebinding en 5 servicios locales, path traversal/SSRF en puente `:5050` y `server.js` `:5058`, API keys en query string `?key=` en `radar.py`/`video_analyzer.py`).

---

### 2.5 Reglas del Motor Editorial Portable (`reinicia-editorial-engine/`)
- Contrato `reinicia_editorial_package.v1` (versión `1.1.0`, MIT) para episodios largos de **8 a 20 minutos** en `es-419`, con adaptadores para ChatGPT, Claude y Gemini.
- **Flujo de 17 pasos** (`instructions/core_workflow.md`): investigación honesta → 3 ideas puntuadas → pareja `Título (<=100 chars) + Miniatura (<=45 chars)` sin duplicar palabras (3 candidatos `M1/M2/M3`) → 5 hooks de `hook_formulas_21.json` (21 fórmulas, 5 reglas duras) → arco narrativo único → presupuesto WPM (`edge-tts: 148.0`, `kokoro-local: 127.0`, `gemini-tts: 146.0`, `provisional: 150.0`; tolerancia `0.80×..1.30×`) → redacción bloque a bloque manteniendo `continuity_ledger` (`pending_payoffs` debe cerrar en `[]`) → dirección visual semántica (`scenes[]` + `units[]` sin timestamps inventados) → `audio_direction` (`timing_is_provisional_until_f13_tts: true`) → rúbrica 100 puntos (`>= 90/100`, 13 criterios, máximo 2 rondas de corrección, **veto absoluto** ante cualquiera de los 5 defectos críticos) → exportación con `narration_sha256` real (`PENDING_LOCAL_HASH` en chats sin Python).
- **Prohibiciones editoriales codificadas:** 0 timestamps en dirección visual, 0 comodines desaconsejados (`SpotlightCharacter`, `WalkingCharacter`, `AnimatedClock`, `BrainVisualization`, `ThoughtLoop`, `CrowdSimulation`), 0 cortes en finales colgantes (`DANGLING_SPANISH_ENDINGS`), 0 pérdida de negaciones (`no, nunca, jamás, ni, sin, tampoco, nada, nadie`), 0 placeholders (`Clave 1..5`, `Paso 1..5`, `scroll nocturno`, `arranco el lunes`, `regla de 2 min`, `lorem ipsum`), 0 diagnósticos clínicos/pseudociencia.

---

====================================================================
3. PIPELINE END-TO-END REAL (INPUT -> OUTPUT)
====================================================================

El sistema actual opera bajo el flujo **Fábrica 13 Directa (`scripts/f13_tool.py`)** con motor de render principal **HyperFrames 0.9.104** (composición continua modular o por capítulos) y motor secundario/compatible **Remotion 4.0.544**.

### 3.1 Paso a paso exacto (Input → MP4 Final + Stems + Empaque)

| Paso | Fase | Script / Archivo | Comando CLI exacto | Entradas | Salidas | Automático / Humano |
|---|---|---|---|---|---|---|
| **0** | Investigación / Radar (opcional) | `scripts/f13_tool.py`, `scripts/trend-scan.mjs`, `radar.py`, `tendencias.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py research --topic "<tema>" --mode local\|radar`<br>`bun run trends:daily` | `memoria_videos.json`, `historial.json`, `tendencias.json`, YouTube Autocomplete | JSON en stdout / actualización de cachés en `work/` | 100% automático |
| **1** | Inicializar expediente de episodio | `scripts/f13_tool.py` (`cmd_init_episode`) | `./.venv/Scripts/python.exe -B scripts/f13_tool.py init-episode --title "<título>" --duration-min 10 --mode auto\|continuous\|chapters` | Ninguna | Carpeta `videos/f13_ag_<TS>_<slug>/` con subcarpetas (`audio`, `flow_assets`, `assets`, `shared`, `compositions`, `chapters`, `qa`, `packaging`, `output`, `recursos_usuario`) + plantillas iniciales (`brief.md`, `guion.txt`, `art_bible.json`, `storyboard.json`, `voice_script.json`, `audio_mix_plan.json`, `continuity_ledger.json`, `timeline.json`, `episode_state.json`, `proyecto.json`, `expediente.json`) | 100% automático |
| **2** | Ingesta editorial / material aportado (opcional modo híbrido) | `scripts/f13_tool.py` (`cmd_import_editorial`, `cmd_episode_inputs`, `cmd_resource_prompts`) | `./.venv/Scripts/python.exe -B scripts/f13_tool.py import-editorial --episode <dir> --source <archivo> --kind guion\|paquete --approved`<br>`... resource-prompts --episode <dir>`<br>`... episode-inputs --episode <dir> --probe` | Guion TXT / paquete `reinicia_editorial_package.v1` / tomas en `recursos_usuario/` | Copia inmutable en `editorial/<kind>_<sha16>/`, `editorial/aprobado.json`, `editorial/narracion_<sha16>.txt`, prompts ES 16:9 | Intervención humana (aporte / aprobación) + CLI automática |
| **3** | Planificación creativa y validación de plan | `scripts/f13_tool.py`, `scripts/f13_craft_qa.py` (`validate_episode_plan`) | `./.venv/Scripts/python.exe -B scripts/f13_tool.py validate-plan --episode <dir>`<br>`... plan-brief --episode <dir> [--chapter ch01] [--scenes S01,S02]` | `art_bible.json`, `storyboard.json`, `config/creative_history.json` | Validación JSON (bloquea si `draft_empty` o faltan paleta/tipografía/escenas); `shared/subagent_brief_<tag>.md` | Redacción por Agente/Humano; validación 100% automática |
| **4** | Generación de activos Flow (imágenes 2K / clips Veo 3.1) — opcional modo híbrido | Browser integrado en `flow.google.com` **o** puente `scripts/f13_services.py` + `flow_integration.py` + `f13_flow_identity.py` | **Ruta Browser:** manual/agente en Google Flow guardando en `flow_assets/`.<br>**Ruta puente `:5050`:**<br>`... flow-start`<br>`... flow-probe --open-panel`<br>`... flow-queue --episode <dir> --requests <json> --max-batch 23 --submit`<br>`... flow-results --episode <dir> --recover` | `storyboard.json` (`resource_requests`), `assets/references/*.webp`, solicitudes JSON | `flow_assets/flow_queue.json`, `flow_f13_checkpoints/f13id-*.json`, imágenes `.png/.jpg` y clips `.mp4` normalizados en `flow_assets/` | Semiautomático / requiere autorización si gasta créditos Veo |
| **5** | Locución definitiva + Alineación palabra por palabra | `scripts/f13_tool.py` (`cmd_voice`), `f13_free_voice.py`, `f13_local_voice.py`, `scripts/f13_word_aligner.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py voice --episode <dir> --script <dir>/voice_script.json`<br>*(Re-alineación tras recortar silencios:)*<br>`... align-audio --audio <wav> --text-file <txt> --aligner faster-whisper --model base --out <words.json> --srt-out <subs.srt>` | `voice_script.json` (o `.txt`), `audio/cache/`, credenciales Gemini (`billing_off`) | `audio/<cid>_voice.wav` (48kHz stereo PCM16), `audio/voice_master_raw.wav`, `audio/<cid>_words.json`, `audio/episode_words.json`, `packaging/subtitles.srt`, `audio/voice_rights_report.json`, caché en `audio/cache/` | 100% automático (requiere cuota Gemini gratis o `fallback_voices` Kokoro) |
| **6** | Exploración de recursos y Scaffold de composiciones | `scripts/f13_tool.py` (`cmd_catalog`, `cmd_scaffold_chapter`, `cmd_scaffold_composition`) | `./.venv/Scripts/python.exe -B scripts/f13_tool.py catalog --kind resources\|demos\|libs\|registry\|components`<br>**Por capítulos:** `... scaffold-chapter --episode <dir> --all --lib three --lib matter --lib rough --lib d3 --gsap-plugin SplitText --gsap-plugin MorphSVGPlugin --gsap-plugin DrawSVGPlugin`<br>**Continuo:** `... scaffold-composition --episode <dir> [--lib ...]` | `assets/f13_kit/*`, `@fontsource/*`, `node_modules/*`, `audio/*_words.json`, `art_bible.json`, `storyboard.json`, `flow_assets/` | `compositions/<cid>/` (o `compositions/main/` con `scenes/*.js`): `index.html`, `film.js`, `assets/{f13_base.css, f13_cinema.js, f13_motion.js, f13_craft.js, gsap.min.js, plan_context.js, subtitles_data.js, fonts/*.woff2, libs/*, flow/*}` (enlazados por hardlinks NTFS) | 100% automático (luego el agente/programador escribe `film.js`/`scenes/*.js`) |
| **7** | Música evolutiva local (opcional) y Mezcla calibrada de 3 stems | `scripts/f13_tool.py` (`cmd_mix_audio`, `cmd_synth_sfx`), `scripts/f13_procedural_sfx.py`, `f13_vocal_mastering.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py mix-audio --episode <dir> --plan <dir>/audio_mix_plan.json` | `audio_mix_plan.json`, `audio/<cid>_voice.wav`, `remotion/public/sfx/`, `remotion/public/music_acts/` o `audio/original_music/*.wav` | `output/voice_master.wav`, `output/sfx_master.wav`, `output/audio_master.wav` (48kHz stereo PCM16, ~`-14 LUFS`, `-2 dBTP`), `output/audio_mix_report.json` | 100% automático |
| **8** | QA pre-render por capítulo (lint + snapshots + ráfagas) | `scripts/f13_tool.py` (`cmd_check_chapter`), `hyperframes_backend.py`, `scripts/f13_craft_qa.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py check-chapter --episode <dir> --chapter ch01 --engine hyperframes --source <dir>/compositions/ch01 --burst 0:15:1.5 --check-plan` | `compositions/<cid>/`, `art_bible.json`, `storyboard.json` | Lint JSON, `qa/<cid>_snapshots/*.png`, `qa/<cid>_contact_sheet.png`, reporte `snapshot_motion` | Automático + inspección visual humana/agente |
| **9** | Preflight de disco y Render por capítulo / composición (1 a la vez) | `scripts/f13_tool.py` (`cmd_render_preflight`, `cmd_render_chapter`), `hyperframes_backend.py`, `scripts/f13_render_segment.mjs` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py render-preflight --duration <seg> --output-dir <dir>`<br>`... render-chapter --episode <dir> --chapter ch01 --engine hyperframes --source <dir>/compositions/ch01 --crf 22 --workers 2 --browser-gpu auto` | `compositions/<cid>/` (o proyecto Remotion + props JSON) | `chapters/<cid>_video.mp4` (mudo, H.264 `yuv420p` `bt709` `tv` CFR 30fps), `render_process_<ns>.log`, actualiza `episode_state.json` con `source_sha256` y `video_sha256` | 100% automático (un solo render simultáneo) |
| **10** | Ensamblado final + reportes técnico y de derechos | `scripts/f13_tool.py` (`cmd_assemble`, `cmd_rights_report`), `hyperframes_backend.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py assemble --episode <dir> --fps 30` | `chapters/*_video.mp4`, `output/audio_master.wav`, `audio/episode_words.json`, `config/f13_asset_rights_catalog.json` | `output/final_1080p.mp4` (H.264+AAC 48kHz 192k `+faststart`), `qa/final_frames/*.png`, `qa/final_contact_sheet.png`, `output/technical_report.json`, `output/rights_report.json` | 100% automático |
| **11** | QA integral post-render y preview liviano | `scripts/f13_tool.py` (`cmd_qa_check`), `scripts/f13_craft_qa.py` | `./.venv/Scripts/python.exe -B scripts/f13_tool.py qa-check --episode <dir> --preview-mp4` | `output/final_1080p.mp4`, `art_bible.json`, `storyboard.json`, `compositions/*`, `output/audio_mix_report.json` | `qa/qa_report.json`, `qa/preview_480p.mp4` (`854×480`, 15fps) | Automático + **revisión perceptiva humana obligatoria** |
| **12** | Miniaturas y Empaque SEO (solo si se pidió) + Registro | `scripts/f13_tool.py` (`cmd_thumbnails_free`, `cmd_package`), `thumbnail_engine_f13.py` | `... thumbnails-free --episode <dir> --spec <dir>/thumbnails_spec.json --seo <dir>/seo.json --typography editorial_flat`<br>`... package --episode <dir> --seo <dir>/seo.json --thumbnail <png>` | `thumbnails_spec.json`, `seo.json`, `flow_assets/*.png`, `audio/episode_words.json` | `miniaturas_seo/{miniatura_*.png, preview_legibilidad_movil.png, thumbnails_report.json}`, `packaging/{chapters_youtube.txt, seo.json, thumbnail_1280x720.png}`, actualización manual de `config/creative_history.json` | Generación automática; **selección de miniatura y publicación en YouTube son 100% manuales** |

---

### 3.2 Integraciones externas y bridges locales (cómo se conectan exactamente)

1. **Google Flow — Ruta Browser (principal):** El agente o usuario opera directamente en `flow.google.com` sobre un proyecto existente con las referencias canónicas cargadas (`EL_HOY`, `EL_AHORA`, `EL_MANANA`), genera fotogramas 2K (`Nano Banana 3`, 0 cr) y opcionalmente clips `Veo 3.1 - Lite` (`720p`, `8s`, `10 cr`), y normaliza los clips a `1920×1080 / 30 fps / yuv420p / -g 15 / muted` en `flow_assets/norm_1080p/` para montarlos como `<video class="clip">` en HyperFrames.
2. **Puente Local Google Flow (`127.0.0.1:5050` — opcional/heredado):**
   - **Proceso:** `scripts/f13_services.py start --service flow` lanza `servidor_ia_flow.py` (ubicado en `C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension\`, parcheado determinísticamente por `scripts/stage_f13_flow_bridge.py` con verificación SHA-256) en modo `F13_OBSERVE_ONLY=1`, `F13_NO_AUTO_LAUNCH_CHROME=1`.
   - **Autenticación:** Header `X-Studio-Token` leído desde `REINICIA_STUDIO_TOKEN` o `work/.studio_local_token` (`>= 32` chars, comparado con `hmac.compare_digest`). Solo acepta `Host` en `127.0.0.1:5050`/`localhost:5050` y `Origin` de `:5050`, `:5055` o `chrome-extension://lnadnaegfljibehcgclljdefggflfpkn`.
   - **Protocolo de identidad estricta (`f13_flow_identity.py`):**
     - `flow-queue --submit` genera un nonce `f13id-<20hex>`, escribe `flow_f13_checkpoints/f13id-*.json`, inyecta el token `[F13REQ<20HEX>N001X]` en cada prompt y envía **máximo 23 prompts por lote** (`noAutoRetry: true`, `maxRetries: 0`, `compoundMode: false`) a `POST :5050/v1/automaton/run`.
     - La extensión Chrome hace polling a `POST :5050/bridge/poll`, ejecuta clic en 2 etapas (DOM + CDP `chrome.debugger`), verifica el tile por `f13TileToken(tile)` y envía la imagen `data:image/*` (`<= 23 MB`) a `POST :5050/v1/automaton/save_image`.
     - `save_image` invoca `f13_flow_identity.stage_result()`, que guarda `<request_id>.png` + `<request_id>.receipt.json` en `Downloads/f13id-*/`.
     - `flow-results --recover` ejecuta `BatchCollector` (valida magic bytes PNG, SHA-256, aspect ratio `±0.14`, anti-clon contra `assets/references/*` con umbral `2.6` en miniatura `16×9`, y anti-duplicado intra-episodio) y hace commit atómico a `media/` / `flow_assets/` o envía a `quarantine/`.
3. **Gemini TTS API (`f13_free_voice.py`):** Conexión HTTPS directa a `https://generativelanguage.googleapis.com/v1beta/interactions` (para `gemini-3.8-flash-tts` y `gemini-3.8-flash-lite-tts`) previa verificación obligatoria de `billingEnabled === False` mediante `apikeys.googleapis.com/v2/keys:lookupKey` → `cloudresourcemanager.googleapis.com/v3/projects/{num}` → `cloudbilling.googleapis.com/v1/projects/{id}/billingInfo` (caché 300s).
4. **HyperFrames Runtime (`hyperframes_backend.py`):** Invoca `bun node_modules/hyperframes/dist/cli.js` inyectando un directorio temporal `hf_ffshim_*` con hardlinks NTFS a `ffmpeg.exe`, `ffprobe.exe` y `.dll` de `@remotion/compositor-win32-x64-msvc`, Chrome del sistema y todas las variables de telemetría deshabilitada.
5. **YouTube OAuth (`youtube_oauth.py`):** Flujo OAuth 2.0 PKCE + servidor loopback local que guarda token en `work/youtube_oauth_token.json`; lectura de Analytics y subida estrictamente restringida a `private`/`unlisted` (publicación pública siempre manual).
6. **Carpeta de assets compartidos y hardlinks:** `scaffold-chapter`/`scaffold-composition` enlaza (hardlink NTFS con fallback copy) librerías de `node_modules/`, fuentes de `@fontsource/*`, kit `assets/f13_kit/*` y archivos de `flow_assets/` dentro de cada `compositions/<id>/assets/`.
