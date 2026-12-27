# Mapa de Correspondencia: `reinicia_editorial_package.v1` ↔ Fábrica 13

Este mapa documenta la correspondencia exacta con los artefactos reales consumidos por F13 después de `preproduccion` (sin inventar campos):

| Sección `reinicia_editorial_package.v1` | Artefacto destino en F13 | Campos exactos en F13 |
| --- | --- | --- |
| `metadata` + `target_duration` | `expediente.json` / `guion_estructurado.json` | `tema`, `target_duration_min`, `voice_provider`, `estimated_total_sec` |
| `sources` | `investigacion_editorial.json` | `opportunities`, `audience_questions`, `limitations` |
| `packaging` (`candidates` M1–M3, `selected_id`, `description`, `tags`) | `empaque_seo.json` | `candidates` (3 items `M1`..`M3`, `title <= 100`, `text <= 45`), `selected_id`, `selection_reason`, `description`, `tags` (`<= 20`) |
| `spoken_narration.structure_name` + `spoken_narration.blocks[]` | `guion_estructurado.json` | `structure_name`, `blocks[]` (`block_id`, `beat_type`, `personaje`, `narracion_exacta`, `proposito_narrativo`, `objetivo_emocional`, `accion`, `lugar`, `plano`, `movimiento_camara`, `composicion_visual`, `iluminacion`, `sonido`, `transicion`, `texto_pantalla`) |
| `spoken_narration.narration_sha256` | `artifact_integrity.py` / `f13_narrative_contract.snapshot` | Protección criptográfica contra reescrituras involuntarias de `narracion_exacta` |
| `visual_direction` (`style_id`, `scenes[]`) | `storyboard_continuidad.json` (`semantic_plan`) | `style_id` (`VALID_STYLE_IDS`), `scenes[]` (`block_id`, `narrative_unit`, `characters`, `component` en los 79 registrados, `engine`, `camera`, `transition`, `element_animation`, `screen_text <= 9 palabras`, `properties` validadas por `FIELD_GROUPS`) |
| `visual_direction.units[]` *(canónico)* y `visual_direction.visual_units[]` *(alias compatible v1)* | `storyboard_continuidad.json` (`semantic_plan.units` / `visual_units`) → `timeline_central.json` (`semantic_direction.preserve_semantics: true`, `source_directed: true`) → `SceneRouter.tsx` (`assertSemanticFidelity`) | Dirección semántica por unidades (`unit_id`, `block_id`, `narration` / `narration_fragment` literal con puntuación, `narrative_unit`, `purpose`, `visual_concept`, `emotion`, `component` en 79-catálogo, `properties` completas según `component_contracts` y `property_shapes`, `screen_text` completo o `""`, `action`, `evolution`, `camera`, `transition`, `continuity`, `emphasis`, `sfx`, `alternatives`). Sin timestamps inventados: F13 alinea al audio real y `word_timestamps` preservando intactas las decisiones creativas. |
| `audio_direction` (`voice_provider`, `music_acts`, `cues[]`) | `voz_engine.py` + `timeline_central.json` | `voice_provider` (`edge-tts` / `kokoro-local`), `music_acts` (`remotion/public/music_acts/`), `sfx` (`remotion/public/sfx/`), silencios y énfasis. **Nota:** la sincronización frame-exacta corresponde a `WordBoundary` / `sincronizacion` en F13. |
| `evaluations` | `guion_estructurado.json` (`editorial_reviews`) | Puntaje `0..100` con evidencia textual + `critical_defects` |
| `readable_script` | `guion_completo_con_escenas.md` | Representación legible para lectura humana y locución |
