# Contratos Técnicos Exactos (`F13Cinema`, CLI y Esquemas JSON)

Referencia directa para evitar errores silenciosos y lecturas repetidas de módulos extensos.

## 1. API de `window.F13Cinema` ([assets/f13_kit/f13_cinema.js](../../../../assets/f13_kit/f13_cinema.js))
- **`C.W` / `C.H`:** `1920`, `1080`.
- **`C.beginCamera(ctx, opts)` / `C.endCamera(ctx)`:** recibe **un objeto** `{ zoom, tiltRad, panX, panY, pivotX, pivotY, shakeX, shakeY }`. Jamás pasar números posicionales.
- **`C.shakeEnvelope(t, triggerTimes, amp, decayRate)`:** `triggerTimes` es **un Array** de segundos (ej. `[24.52, 26.42]`); retorna `{ x, y }` (sin `.dx`/`.dy`).
- **`C.drawSpotlightCone(ctx, xTop, yTop, xBot, yBot, topHalfW, botHalfW, colorHex, intensity)`:** 9 argumentos completos (incluyendo `topHalfW` y `botHalfW`).
- **`C.drawGaussianSweep(ctx, xCenter, wBar, colorHex, intensity)`**
- **`C.drawContactShadow(ctx, cx, cy, rx, ry, alpha)`** | **`C.drawVignette(ctx, alpha)`** | **`C.drawFilmGrain(ctx, alpha)`** (cacheados offscreen).
- **`C.drawDepthTitle(ctx, text, { x, y, align, font, color })`**
- **`C.beginWipeClip(ctx, progress, direction)` / `C.beginIrisClip(ctx, cx, cy, progress)` / `C.endClip(ctx)`:** `progress` siempre en `[0..1]`, `direction` en `"left_to_right" | "right_to_left" | "vertical_open" | "horizontal_open"`.
- **`C.drawSubtleFlash(ctx, t, triggerTime, colorHex)`:** recibe `(ctx, t, t0, "#FFFFFF")`, duración automática `<= 0.22 s`, alfa `<= 0.24`.
- **`C.getWorldAnchor(ctx, localX, localY)`:** retorna `{ x, y }` en coordenadas canvas globales (`Grip Tracking`).
- **`C.drawMediaShot(ctx, img, { progress, zoomFrom, zoomTo, panFromX, panToX, panFromY, panToY, focusX, focusY, alpha, tintColor, tintAlpha })`** *(usar solo para placas pictóricas intencionales; para capas móviles, actuación o profundidad usar `F13Craft.drawFlowLayer` / `drawParallaxScene`)*
- **`C.mulberry32(seed)`** | **`C.posterizeTime(t, fpsStep)`** | **`C.initSubtitles({ daylight })`** (`updateSubs(t, isDaylightOverride)`) | **`C.mountMasterTimeline({ durationSec, renderFrame })`**
- **Invariante de hardlinks:** todo lo que `scaffold-chapter` / `scaffold-composition` enlaza dentro de `compositions/<id>/assets/` (`f13_base.css`, `f13_cinema.js`, `f13_motion.js`, `f13_craft.js`, `libs/*`, fuentes `.woff2`, `gsap.min.js`, `flow/*`) es **solo lectura**; para editar alguno en una composición, borrar primero el enlace y crear copia independiente.

## 1B. API de `window.F13Craft` ([assets/f13_kit/f13_craft.js](../../../../assets/f13_kit/f13_craft.js))
- **Curvas, luz, sombras y materiales cacheados:** `paintPath`, `drawCurve(ctx, svgPath, fill, stroke, lw)`, `drawOrganicPoly`, `linearGrad`, `radialGrad`, `drawSoftGlow`, `drawVolumetricShaft`, `drawProjectedShadow`, `getMaterialPattern(ctx, "paper"|"linen"|"wood"|"stone"|"concrete"|"halftone"|"chalk")`, `drawSurfaceTexture`, `drawAtmosphereDust(ctx, t, opts)`.
- **Personajes articulados y manos:** `drawCharacter(ctx, { x, y, scale, facing, t, lean, crouch, stride, walkAmp, headTilt, mood, gazeX, gazeY, talkOpen, coatTop, coatMid, coatDeep, skinLight, skinShade, rimColor, accentColor, leftArmLocal, rightArmLocal })` *(retorna anclas globales `{ head, handL, handR, hip, feet }`)*; `drawHand(ctx, { x, y, scale, angle, flip, grip, sleeve })`.
- **Escenarios y 2.5D:** `createStage3D({ eye, lookAt, zoom })` (`setCamera`, `project`, `depth`, `drawWorldPoly`, `drawWorldLine`, `drawWorldBox` con texto español en perspectiva), `drawBackdropStage(ctx, { style: "warm_room"|"dark_studio"|"editorial_paper", horizonY, parallax, lightColor })`.
- **Capas, profundidad y Flow animado:** `drawFlowLayer(ctx, img, { t, x, y, width, height, scale, breathAmp, swayRad, floatY, anchorX, anchorY, radius, mask, shadow, blur, tintColor, rimColor })`, `drawParallaxScene(ctx, layers, camOpts)`.
- **Continuidad y tiempo:** `monotoneScalar(keys)`, `monotoneTrack(keyframes)`, `resolveScene(t, scenes)`, `dampSpring(dt, freq, decay)`, `envelope(t, a, b, fi, fo)`.

## 2. Esquema mínimo de `voice_script.json` (`f13_tool.py voice`)
Claves válidas raíz: `schema_version`, `provider`, `voice`, `model`, `global_speed`, `style` (o `style_prompt`), `aligner`, `whisper_model`, `chapters`.
Claves válidas en `fragments[]`: `line_id`, `text`, `style_prompt` / `style`, `delivery`, `voice`, `speed`, `rate`, `pitch`, `volume`, `pause_before_ms` (`<=2000`), `pause_after_ms` (`<=2500`), `preserve_exact_timing`, `audio_file`, `words`. Claves desconocidas fallan explícitamente.
```json
{
  "schema_version": 1, "provider": "gemini-tts", "voice": "Orus", "model": "gemini-3.8-flash-lite-tts", "global_speed": 1.0,
  "chapters": [{ "chapter_id": "ch01", "fragments": [{ "line_id": "ch01_01", "pause_before_ms": 1200, "pause_after_ms": 600, "preserve_exact_timing": true, "style_prompt": "Tono cálido argentino:", "text": "Texto aquí." }] }]
}
```

## 3. Plan de mezcla (`f13_tool.py mix-audio`)
Claves raíz admitidas: `schema_version`, `sample_rate` (`48000`), `target_lufs` (`-14.0`), `true_peak_dbtp` (`-2.0`), `music_tracks` (cues opcionales con `asset`, `at_sec`, `duration_sec`, `gain_db` —omitir o `"auto"` para calibración automática frente al *sidechain*—, `fade_in` y `fade_out`), `music_enabled` (override opcional), `target_duration_sec` o `chapter_durations_sec`, `sfx_events` (lista, vacía por defecto). `audio_mix_report.json` reporta `music_audibility` real post-ducking (`music_rms_under_voice_db`, `music_to_voice_diff_db`, `inaudible_music_risk`, `recommended_gain_delta_db`).
Claves válidas por evento: `id`, `chapter`, `chapter_relative`, `at_sec`, **`asset`** (`sfx/...` verificado o `procedural:click|pop|tick|whoosh|thump|ding|chime|riser|shutter|heartbeat|stamp`), `gain_db`, `trim_start`, `trim_end`, `fade_in`, `fade_out`, `pan`, `action`, `narrative_role`, `pitch`, `duration`, `seed`, `offsets_sec` (segundos relativos al cue para repetir una fuente). Usar `--target-duration <seg>` si se mezcla en paralelo al render.
```json
{
  "schema_version": 1, "sample_rate": 48000, "target_lufs": -14.0, "true_peak_dbtp": -2.0,
  "sfx_events": [{ "id": "hit_01", "chapter": "ch01", "at_sec": 1.5, "asset": "sfx/f13p33/pencil_on_paper.wav", "gain_db": -12.0, "pan": 0.0, "fade_in": 0.02, "fade_out": 0.12 }]
}
```

## 4. Comandos CLI exactos (`.\.venv\Scripts\python.exe -B scripts/f13_tool.py ...`)
- `init-episode --title "..." [--mode auto|continuous|chapters] [--slug ...]` · `research --topic "..." --mode local|radar`
- `catalog --kind resources|demos|libs|registry|styles|components|references|sfx|music [--query "..."] [--runnable-only] [--verified-only]`
- `validate-plan --episode <dir>` · `plan-brief --episode <dir> [--chapter <cid>] [--scenes s1,s2]`
- `voice --episode <dir> --script <voice_script.json|guion.txt> --provider gemini-tts|kokoro-local|external|edge-tts --voice Orus --aligner faster-whisper --whisper-model base`
- **Composición continua modular:** `scaffold-composition --episode <dir> [--name main] [--lib three --lib rough] [--gsap-plugin SplitText] [--tail-pad 0.5]`
- **Capítulos independientes:** `scaffold-chapter --episode <dir> --all [--lib ...] [--gsap-plugin ...] [--tail-pad 0.4]` *(incluye `f13_craft.js`, `f13_motion.js` y `plan_context.js` por defecto; `--no-craft` para omitir)*
- `check-chapter --episode <dir> --chapter main|ch01 --engine hyperframes --source <dir>/compositions/main --burst 0:15:1.5 --transitions 12.0 --check-plan`
- `qa-check --episode <dir> [--video <mp4>] [--source <dir>] [--sample-fps 2.0] [--still-min-sec 3.5] [--preview-mp4]`
- `render-chapter --episode <dir> --chapter main|ch01 --engine hyperframes --source <dir>/compositions/main --fps 30 --crf 22 --workers 2 --browser-gpu auto` (o `--engine remotion --composition <id>`)
- `mix-audio --episode <dir> --plan <audio_mix_plan.json> [--target-duration 45.0]`
- `thumbnails-free --episode <dir> --spec <thumbnails_spec.json> [--duration-label 0:45]`
- `assemble --episode <dir> --fps 30` · `package --episode <dir> [--thumbnail <png>] [--seo <json>]` · `rights-report --episode <dir>`
