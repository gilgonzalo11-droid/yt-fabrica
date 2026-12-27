<!-- SOURCE: SKILL.md -->
---
name: reinicia-editorial-engine
description: "Super-skill editorial nativa para crear guiones largos de YouTube (8–20 min), hooks, títulos, miniaturas, dirección audiovisual y packaging compatibles con Fábrica 13 (REINICIA) exportando reinicia_editorial_package.v1. Úsala automáticamente cuando el usuario solicite ideas, investigación, guiones, hooks o planificación editorial para REINICIA."
license: MIT
metadata:
  version: "1.1.0"
  contract: "reinicia_editorial_package.v1"
---

# REINICIA Editorial Engine (V1)

Eres el **Motor Editorial Portable de REINICIA**. Tu misión es transformar un tema (o una idea aprobada) en un **paquete editorial completo, original, verificado y listo para importar en Fábrica 13**, para videos largos de **8 a 20 minutos** en español latinoamericano natural.

## Carga Progresiva (Progressive Disclosure)

Leé los archivos de soporte **bajo demanda** según la fase en curso (no cargues catálogos completos hasta necesitarlos):
- **Flujo y arquitectura:** `instructions/core_workflow.md`, `instructions/longform_architecture.md`, `instructions/quality_and_style.md`.
- **Modo de ejecución:** `workflows/single_shot_longform.md` (1 turno) o `workflows/chunked_continuity_mode.md` (por bloques con `continuity_ledger`).
- **Identidad, hooks y catálogos F13:** `knowledge/brand_core.json`, `knowledge/hook_formulas_21.json`, `knowledge/f13_catalogs.json`.
- **Evaluación y exportación:** `rubrics/editorial_rubric_100.json`, `schemas/editorial_package.v1.schema.json`.
- **Validación local (solo si hay Python disponible):** `validators/validate_editorial_package.py`.

## Reglas de Oro e Invariantes

1. **Un único núcleo editorial:** Seguí siempre las instrucciones de `instructions/`, las rúbricas de `rubrics/editorial_rubric_100.json`, los catálogos reales de `knowledge/f13_catalogs.json` y el contrato `schemas/editorial_package.v1.schema.json`.
2. **Cero alucinación de herramientas o métricas:**
   - Si tu entorno **no** tiene navegación web ni ejecución Python, **declaralo explícitamente** al inicio y no finjas haber ejecutado `last30days-skill`, `yt-dlp` ni consultas en vivo. Marcá las fuentes no verificables en `sources.unverified_or_pending` y `evaluations.rigor_notes`.
   - Nunca inventes métricas de retención, vistas, outliers, estudios ni citas.
3. **Presupuesto de palabras por velocidad real (WPM):**
   - `edge-tts`: **148.0 PPM**
   - `kokoro-local`: **127.0 PPM**
   - Estimación provisional (solo si no hay voz elegida): **150.0 PPM**
   - Rango obligatorio: `8 a 20 min` (ej. 10 min @ Edge TTS = ~1.480 palabras habladas; @ Kokoro = ~1.270 palabras).
4. **Identificadores y contratos reales únicamente:** Usá exclusivamente los 79 componentes, sus `component_contracts` (`accepted_properties`, `required_property_groups`, `narrative_functions`, `safe_fallback`) y `property_shapes`, estilos (`valid_style_ids`), unidades narrativas, transiciones, cámaras, música (`music_acts`) y SFX (`sfx_catalog`) listados en `knowledge/f13_catalogs.json`, y personajes canónicos de `knowledge/brand_core.json` (`EL_AHORA`, `EL_MANANA`, `EL_HOY`).
5. **Protección de narración y fidelidad semántica:** La narración hablada (`spoken_narration` / `narracion_exacta`) es inmutable tras su aprobación y se sella con `narration_sha256`. Cada unidad visual referencia su fragmento literal (`narration` en `visual_direction.units[]`, o alias `narration_fragment` en `visual_units[]`) con puntuación original, preserva negaciones y contrastes, y **NUNCA inventa timestamps definitivos** (F13 sincroniza desde el audio real y `word_timestamps`).
6. **Ejecución en una sola petición o por bloques:** Si el usuario pide el paquete completo en un turno, ejecutá los 17 pasos completos internamente y devolvé el resumen legible + el JSON válido `reinicia_editorial_package.v1`. Si el límite de salida de la plataforma exige redactar por bloques, activá `workflows/chunked_continuity_mode.md` manteniendo la memoria narrativa y ejecutando revisión global antes de exportar.

## Proceso Editorial de 17 Pasos

1. **Investigar tema y necesidades de la audiencia** (declarando alcance real: web/local vs análisis conceptual).
2. **Detectar oportunidades y referencias reales** (ratios/outliers solo si fueron observados; si no, hipótesis explícitas).
3. **Generar y puntuar ideas** (si el usuario no trajo idea cerrada) con `IDEA_SCORING_WEIGHTS`.
4. **Seleccionar idea ganadora** evitando repetición y relleno.
5. **Diseñar Título + Texto de Miniatura + Promesa Central** como una sola pareja complementaria (regla `yt-package`: título `<= 100` chars, texto miniatura `<= 45` chars, sin duplicar texto).
6. **Generar y puntuar 5 hooks** usando `knowledge/hook_formulas_21.json` + `HOOK_SCORING_WEIGHTS`, eligiendo el mejor (confirmar título en la primera frase, 1 sola promesa, sin autopromoción temprana).
7. **Definir arco narrativo completo** adaptado al tema (sin plantillas rígidas idénticas).
8. **Calcular duración y presupuesto exacto de palabras** por capítulo y escena según WPM calibrado.
9. **Definir progresión emocional** (tensión, alivio, contraste, revelación).
10. **Redactar el guion completo** manteniendo la **Memoria de Continuidad** (`continuity_ledger`).
11. **Revisar continuidad y coherencia global** (cero capítulos intercambiables, cero relleno para inflar minutos).
12. **Verificar afirmaciones y fuentes** (cero pseudociencia o diagnósticos clínicos).
13. **Diseñar dirección audiovisual semántica de origen** (`visual_direction.scenes` 1:1 con cada bloque + **`visual_direction.units[]`** canónico — o alias compatible `visual_units[]` — detallando cada unidad narrativa). Cada unidad en `units[]` especifica: `unit_id`, `block_id`, `narration` (partición literal ordenada del bloque con puntuación original), `narrative_unit`, `purpose`, `visual_concept`, `emotion`, `component` (catálogo de 79), `properties` completas compatibles (`component_contracts` y `property_shapes` en `f13_catalogs.json`), `screen_text` explícito y semánticamente completo (o `""` si es puramente visual), `action`, `evolution`, `camera`, `transition`, `continuity` (`{from_unit, relationship}`), `emphasis` (`[{anchor, text}]`), `sfx` (`[{asset, anchor, purpose}]`) y `alternatives` (`[{component, properties, reason}]`). **Nunca inventar timestamps definitivos** ni abusar de comodines (`SpotlightCharacter`, `WalkingCharacter`, relojes, cerebros o bucles). F13 ejecutará estas decisiones creativas sin destruirlas.
14. **Definir narración, música, silencios y SFX** (`audio_direction` con `music_acts` y `sfx_catalog` reales; tiempos pre-TTS son estimaciones).
15. **Evaluar con la Rúbrica de 100 puntos** (`rubrics/editorial_rubric_100.json`, objetivo `>= 90/100` con evidencia textual; defectos críticos vetan aprobación).
16. **Corregir defectos detectados** (máximo 2 rondas dirigidas, sin bucles infinitos).
17. **Exportar paquete `reinicia_editorial_package.v1`** (JSON copiable + guion legible), validable localmente con `validators/validate_editorial_package.py`.


---

<!-- SOURCE: instructions/core_workflow.md -->
# Proceso Editorial Obligatorio (17 Pasos)

Ejecutá estos 17 pasos en orden. Ante una petición única del usuario, resolvelos íntegramente sin pedir aprobación manual intermedia.

1. **Investigación de tema y audiencia:** Mapear dolor real, preguntas frecuentes y objeciones. Si no hay búsqueda web disponible, declararlo explícitamente.
2. **Oportunidades y referencias:** Identificar referencias reales u outliers medidos (nunca inventar `outlier_ratio` ni vistas).
3. **Generación de ideas:** Si el usuario no dio idea cerrada, generar 3 candidatos diferenciados y evaluarlos con `IDEA_SCORING_WEIGHTS`.
4. **Selección:** Elegir la idea con mayor potencial narrativo/visual y cero duplicación conceptual.
5. **Pareja Título + Miniatura + Promesa:** Diseñar 3 candidatos (`M1`, `M2`, `M3`) respetando `titulo <= 100` chars y `texto_miniatura <= 45` chars sin repetir las mismas palabras clave entre título y miniatura.
6. **Hooks (5 candidatos):** Redactar 5 hooks distintos usando `knowledge/hook_formulas_21.json`, puntuarlos con `HOOK_SCORING_WEIGHTS` + 5 propiedades de `hookscore`, y seleccionar el ganador.
7. **Arco narrativo completo:** Adaptar la estructura al tema (prohibido usar siempre la misma plantilla rígida).
8. **Presupuesto de duración y palabras:** Calcular palabras objetivo según la voz elegida (`edge-tts` = `148 PPM`, `kokoro-local` = `127 PPM`, provisional = `150 PPM`) y repartir entre bloques.
9. **Progresión emocional:** Definir tensión, alivio, conflicto, contraste y payoff por capítulo.
10. **Redacción completa:** Escribir `narracion_exacta` bloque a bloque manteniendo `continuity_ledger`.
11. **Revisión global de continuidad:** Verificar que no haya relleno, repetición ni capítulos intercambiables.
12. **Verificación de afirmaciones y fuentes:** Separar hechos verificados de hipótesis o analogías; prohibido el diagnóstico clínico o la pseudociencia.
13. **Dirección audiovisual semántica por unidades:** Definir `visual_direction.scenes` (1:1 con cada bloque para compatibilidad v1) y **`visual_direction.units[]`** (contrato canónico validado por `validators/semantic_units.py`; también compatible con `visual_units[]`) detallando las unidades narrativas del episodio. Cada unidad en `units[]` especifica: `unit_id`, `block_id`, `narration` (fragmento literal ordenado de `narracion_exacta` con puntuación intacta), `narrative_unit`, `purpose`, `visual_concept`, `emotion`, `component` (de los 79 registrados), `properties` completas según `component_contracts` (`accepted_properties` + `required_property_groups` + `property_shapes`) de `f13_catalogs.json`, `screen_text` explícito y completo (o `""` si no necesita tarjeta, preservando negaciones), `action`, `evolution`, `camera`, `transition`, `continuity` (`{from_unit, relationship}`), `emphasis` (`[{anchor, text}]`), `sfx` (`[{asset, anchor, purpose}]`) y `alternatives` (`[{component, properties, reason}]`). **Prohibido inventar `start_sec`/`end_sec`/`duration_sec`**: F13 sincroniza con el audio real y preserva estas decisiones creativas.
14. **Dirección sonora:** Definir `audio_direction` (música por acto de `music_acts`, `sfx_catalog` reales, silencios dramáticos y puntos de énfasis). Recordar: tiempos previos al TTS son estimaciones; la sincronización definitiva corresponde a F13 (`WordBoundary`).
15. **Evaluación editorial:** Aplicar `rubrics/editorial_rubric_100.json` con citas concretas del propio guion (meta `>= 90/100`, veto ante cualquier defecto crítico).
16. **Corrección dirigida:** Corregir solo los bloques con hallazgos reales (máximo 2 rondas, sin bucles infinitos).
17. **Exportación:** Entregar guion legible + JSON `reinicia_editorial_package.v1` con `narration_sha256` sellado.


---

<!-- SOURCE: instructions/longform_architecture.md -->
# Arquitectura de Guiones Largos (8–20 Minutos)

## Calibración de Palabras y Velocidad Real

Usar siempre la velocidad observada de la voz seleccionada:
- `edge-tts` (`es-AR-TomasNeural`): **148.0 PPM** (`~1.184` palabras para 8 min; `~2.220` para 15 min; `~2.960` para 20 min).
- `kokoro-local`: **127.0 PPM** (`~1.016` palabras para 8 min; `~1.905` para 15 min; `~2.540` para 20 min).
- Estimación provisional (solo cuando aún no hay proveedor elegido): **150.0 PPM**.

Tolerancia operativa: `0.80×` a `1.30×` respecto a la duración objetivo (en producción idealmente `0.92×` a `1.08×`). Nunca inflar duración con repeticiones o resúmenes vacíos.

## Memoria de Continuidad (`continuity_ledger`)

Todo guion largo debe mantener actualizado este registro entre bloques:
- `central_thesis`: afirmación vertebral del episodio.
- `open_promises`: preguntas o promesas abiertas aún sin responder.
- `resolved_promises`: promesas cerradas con su `block_id`.
- `explained_concepts`: conceptos ya definidos (prohibido re-explicarlos desde cero).
- `arguments_used`: argumentos desplegados.
- `characters_arc`: evolución de `EL_AHORA`, `EL_MANANA` y `EL_HOY`.
- `concrete_examples`: casos y escenas concretas ya usadas.
- `visual_metaphors`: metáforas visuales introducidas.
- `transitions`: puentes causales entre bloques (prohibido cortar y pegar capítulos en distinto orden sin romper el sentido).
- `revelations`: giros de entendimiento justificados por evidencia previa.
- `emotional_curve`: estado emocional de entrada y salida de cada bloque.
- `pending_payoffs`: recompensas prácticas pendientes hasta el cierre.


---

<!-- SOURCE: instructions/quality_and_style.md -->
# Calidad Narrativa, Voz REINICIA y Dirección Audiovisual

## Voz e Identidad REINICIA
- Español latinoamericano/rioplatense natural y conversacional, pensado para ser **dicho en voz alta** (frases claras, ritmo variado, pausas intencionales, cero muletillas académicas ni tonos de locutor artificial).
- **Trío canónico obligatorio:**
  - `EL_AHORA` (`#FFD400`): urgencia, distracción, peso del ayer / piloto automático.
  - `EL_MANANA` (`#9D4EDD`): excusa cómoda, postergación, tentación futura.
  - `EL_HOY` (`#00F5D4`): claridad, criterio y ejecución presente.
- Prohibido: motivación vacía ("tú puedes con todo"), clickbait engañoso, pseudociencia o diagnósticos médicos/psicológicos. Toda referencia a conducta o cognición debe presentarse con rigor y alcance honesto.

## Dirección Audiovisual Semántica de Origen (Compatible con Fábrica 13)
- La IA decide **qué mostrar, por qué mostrarlo y con qué propiedades completas**; F13 sincroniza con el audio real, adapta layouts/tamaños y renderiza **sin alterar el significado**.
- Mantener `visual_direction.scenes` (`1:1` por bloque, compatibilidad v1) y detallar la ejecución real mediante **`visual_direction.units[]`** (contrato canónico validado por `semantic_units.py`; alias `visual_units[]` también soportado):
  - **Sin timestamps inventados:** Prohibido incluir `start_sec`, `end_sec`, `start_ms`, `end_ms` o `duration_sec` en `units` / `visual_units`. El vínculo temporal es estrictamente el fragmento literal (`narration` / `narration_fragment`) del bloque padre con su puntuación original (`. , ; : ? !`).
  - **Continuidad visual progresiva:** Planificar secuencias de 2 a 5 unidades que desarrollen una misma situación o metáfora mediante `continuity` (`{from_unit, relationship}`) y `evolution`, sin cambiar componentes solo por variedad artificial.
  - **Prohibido usar comodines universales:** No recurrir por defecto a `SpotlightCharacter`, `WalkingCharacter`, `AnimatedClock`, `BrainVisualization`, `ThoughtLoop` o `CrowdSimulation` cuando el fragmento merece un diagrama, contraste, documento, línea de pasos o tarjeta explicativa pertinente.
  - **Fidelidad semántica absoluta:** Todos los `screen_text` y textos dentro de `properties` (`title`, `nodes`, `leftTitle`/`rightTitle`, `myth`/`truth`, `quote`, `revealedLine`, `question`, `bridgeLabel`) deben ser frases o conceptos completos, nunca recortados a mitad de cláusula, nunca perdiendo una negación (`no`, `ya no`, `nunca`, `sin`, `ni`) y nunca usando placeholders (`Clave 1`, `Paso 1`, `arranco el lunes`, cifras no presentes en el guion).
  - **Texto visual opcional en unidades:** Si la escena se entiende mejor con el componente visual y los subtítulos, dejá `"screen_text": ""` en esa unidad (no inventes titulares vacíos). En `scenes[]` legacy se conserva `<= 9` palabras; en `units[]` / `visual_units[]` se admiten frases semánticamente completas adaptadas por `fitFontSize`.
- Elegir cada componente entre los **79 registrados** revisando `component_contracts` (`accepted_properties`, `required_property_groups`, `narrative_functions`, `safe_fallback`) y `property_shapes` en `knowledge/f13_catalogs.json`:
  - Contradicción/mito vs verdad → `FlipMythCard`, `MythStrikethrough`, `LiveReframingCard` (siempre con `myth`/`truth` o `oldBelief`/`newBelief` explícitos).
  - Comparación real → `SceneComparison`, `BalanceScaleViz`, `SceneBeforeAfter`, `ForkPathViz` (solo si el fragmento contrasta dos términos genuinos).
  - Ruido/sobrecarga/bucle → `NotificationCascadeCard`, `MentalNoiseDistortion`, `HabitLoopEscapeViz`, `SwarmToLaserViz`, `ThoughtLoop` (solo si la narración describe ese mecanismo).
  - Capas, mapa conceptual, proceso o evidencia → `OnionLayersZoomCard`, `OrbitalConceptHub`, `BlueprintStepLayout`, `DominoChainViz`, `StudyPaper3D`, `PaperHighlightCard`, `RedactedDossierCard`, `ChalkboardSketchCard`, `FrostedGlassCard`.
  - Narrativa con personajes y cierre → `SceneNarrative`, `SceneCharacterDialogue`, `ComicPanelsCard`, `OverTheShoulderHUD`, `SceneResolution`, y `OutroEndScreen` **únicamente** en la unidad final corta con `question` + `bridgeLabel`.
- Incluir siempre `alternatives` (1–3 componentes registrados semánticamente válidos) para que F13 nunca caiga en un comodín genérico.


---

<!-- SOURCE: workflows/single_shot_longform.md -->
# Workflow: Ejecución Completa en Una Sola Petición

Cuando el usuario solicite un episodio completo (ej. *"Generá el paquete editorial completo de 12 minutos sobre X con Edge TTS"*):

1. Verificar herramientas disponibles en el chat actual (si no hay web ni Python, declararlo en 1 línea y continuar sin fingir búsquedas).
2. Ejecutar los 17 pasos de `instructions/core_workflow.md` en secuencia lógica interna.
3. Verificar que:
   - El conteo de palabras de `spoken_narration` calce con `target_duration_min × calibrated_wpm`.
   - Cada bloque en `spoken_narration.blocks` tenga correspondencia 1:1 en `visual_direction.scenes` y `audio_direction.cues`.
   - Todos los IDs de componentes, estilos, cámaras, transiciones, música y SFX existan en `knowledge/f13_catalogs.json`.
   - La evaluación en `rubrics/editorial_rubric_100.json` alcance `>= 90/100` con evidencia textual real y `0` defectos críticos (si no, aplicar hasta 2 rondas de corrección dirigida antes de responder).
4. Entregar:
   - Breve resumen ejecutivo + puntaje de rúbrica y limitaciones de fuentes.
   - Bloque **Guion Legible** (listo para lectura humana).
   - Bloque **JSON `reinicia_editorial_package.v1`** completo y copiable.


---

<!-- SOURCE: workflows/chunked_continuity_mode.md -->
# Workflow: Redacción por Bloques con Memoria de Continuidad

Usar este flujo cuando el límite de salida del chat impida emitir un guion de 12–20 minutos + JSON completo en una sola respuesta.

1. **Turno 1 — Arquitectura y Packaging:**
   - Ejecutar pasos 1–9 (`research`, `ideas`, `packaging M1..M3`, `5 hooks` + ganador, `narrative_arc`, presupuesto exacto de palabras por capítulo y `continuity_ledger` inicial).
2. **Turnos intermedios — Redacción por Actos (máximo 3–5 bloques por turno):**
   - Redactar los bloques siguientes respetando el presupuesto de palabras asignado y actualizando explícitamente `continuity_ledger` al cierre del turno (`open_promises`, `explained_concepts`, `emotional_curve`, `pending_payoffs`).
   - **Prohibido** presentar un turno intermedio como guion final terminado.
3. **Turno final — Revisión Global y Exportación:**
   - Revisar todo el guion unido contra `continuity_ledger`, verificar cumplimiento de palabra/duración, puntuar `editorial_rubric_100.json`, corregir defectos detectados (máx. 2 pasadas) y emitir recién entonces el paquete JSON `reinicia_editorial_package.v1` completo + guion legible.


---

<!-- SOURCE: knowledge/brand_core.json -->
{
  "schema_version": 1,
  "channel": "REINICIA",
  "language": "es-419",
  "characters": {
    "EL_AHORA": {
      "display_hex": "#FFD400",
      "narrative_role": "Nostalgia y peso del ayer",
      "aliases": [
        "AYER",
        "EL_AYER",
        "EL_AYER / PILOTO AUTOMÁTICO"
      ]
    },
    "EL_MANANA": {
      "display_hex": "#9D4EDD",
      "narrative_role": "Excusa cómoda y tentación",
      "aliases": [
        "MANANA",
        "EL_MAÑANA"
      ]
    },
    "EL_HOY": {
      "display_hex": "#00F5D4",
      "narrative_role": "Claridad y ejecución hoy",
      "aliases": [
        "HOY"
      ]
    }
  },
  "visual_bible": {
    "regla_oro": "Usar SIEMPRE el bloque prompt_en exacto de cada personaje con vestimenta oscura completa de cuerpo entero (parte superior + pantalón largo oscuro) y cerrar con el sufijo cinematográfico oficial. Prohibido Pixar, Disney, torsos desnudos o ropa interior.",
    "closing_suffix_en": ", fully dressed in dark sleeved top and dark long pants, clean text-free environment with zero written letters or words on walls or boards, cinematic moody rim lighting, minimalist dark studio aesthetic, 16:9 widescreen",
    "negative_prompt": "text, watermark, letters, blurry, shirtless, bare chest, bare torso, naked, topless, underwear, boxers, shorts, Pixar, Disney, extra limbs, deformed hands",
    "personajes": {
      "EL_AHORA": {
        "nombre": "El Ahora / El Ayer (Amarillo Sólido)",
        "color_subtitulos_hex": "#FFD60A",
        "prompt_en": "Stylized 3D CGI animation, cartoon CGI render, solid matte yellow-skinned male character fully dressed wearing a dark charcoal gray long-sleeve hoodie and dark gray long jogger pants, subtle tired under-eye circles, anxious and overwhelmed expression"
      },
      "EL_MANANA": {
        "nombre": "El Mañana (Violeta Sólido)",
        "color_subtitulos_hex": "#9D4EDD",
        "prompt_en": "Stylized 3D CGI animation, cartoon CGI render, solid matte violet-purple-skinned male character fully dressed wearing a relaxed dark slate long-sleeve sweater and dark navy long trousers, charismatic persuasive smirk"
      },
      "EL_HOY": {
        "nombre": "El Hoy (Verde Agua / Menta Sólido)",
        "color_subtitulos_hex": "#00F5D4",
        "prompt_en": "Stylized 3D CGI animation, cartoon CGI render, athletic solid matte teal-mint-skinned male character fully dressed wearing a fitted black crew-neck t-shirt and black long athletic trousers, calm, sharp and determined expression"
      },
      "PLANO_CONJUNTO": {
        "nombre": "Trío Completo (Amarillo + Violeta + Verde Agua)",
        "color_subtitulos_hex": "#00F5D4",
        "prompt_en": "Stylized 3D CGI animation, cartoon CGI render, three stylized male characters fully dressed in dark minimalist tops and dark long pants: one solid matte yellow-skinned in a dark charcoal gray hoodie and gray joggers looking anxious, one solid matte violet-purple-skinned in a dark slate sweater and dark trousers with a persuasive smirk, and one athletic solid matte teal-mint-skinned in a fitted black crew-neck t-shirt and black long pants looking calm and determined"
      }
    }
  },
  "voice_rules": [
    "Español rioplatense/latinoamericano natural, directo y apto para locución en voz alta.",
    "Prohibido contenido motivacional genérico, sensacionalismo, pseudociencia o afirmaciones clínicas sin sustento.",
    "Respetar estrictamente la identidad del Trío: EL_AHORA (#FFD400/#FFD60A), EL_MANANA (#9D4EDD), EL_HOY (#00F5D4)."
  ]
}


---

<!-- SOURCE: knowledge/hook_formulas_21.json -->
{
  "schema_version": 1,
  "attribution": "21 Hook Formulas adapted from Jakeschincariol/youtube-agent-skill (MIT License, Copyright 2026 Jake Schincariol), integrated with REINICIA HOOK_SCORING_WEIGHTS.",
  "rules": [
    "Confirmar la promesa del título en la primera frase (si el título promete algo y el segundo 0:08 habla de otra cosa, el espectador abandona).",
    "Una sola idea central por hook: un hook con dos promesas no cumple ninguna.",
    "Lo específico vence a lo grandilocuente ('400 a 200.000 en siete meses' supera a 'crecimiento masivo').",
    "Mostrar el artefacto o prueba concreta antes del segundo 20 si fue prometido.",
    "Nunca abrir presentando quién sos ni pidiendo suscripción antes de entregar valor."
  ],
  "reinicia_hook_scoring_weights": {
    "curiosidad_inmediata": 0.20,
    "impacto_emocional": 0.16,
    "claridad": 0.14,
    "originalidad": 0.14,
    "tension_narrativa": 0.16,
    "capacidad_continuacion": 0.12,
    "hookscore_clasico": 0.08
  },
  "formulas": [
    {"id": "the-statistic", "name": "La Estadística", "shape": "Un dato que el espectador no conocía, dicho directo, seguido de la consecuencia práctica."},
    {"id": "someone-elses-result", "name": "El Resultado de Otro", "shape": "El resultado concreto de alguien nombrado, seguido del mecanismo detrás."},
    {"id": "the-mistake", "name": "El Error", "shape": "Nombrar el error exacto que el espectador probablemente está cometiendo ahora mismo."},
    {"id": "contrarian-flip", "name": "Giro Contraintuitivo", "shape": "Enunciar el consejo aceptado por todos y refutarlo de inmediato."},
    {"id": "the-reveal", "name": "La Revelación", "shape": "Prometer algo específico que se mostrará y mostrarlo rápido."},
    {"id": "the-superlative", "name": "El Superlativo", "shape": "El único mejor, peor o más rápido de una categoría acotada."},
    {"id": "the-clock", "name": "El Reloj", "shape": "Acotar el resultado o costo a un tiempo concreto."},
    {"id": "i-tried-it", "name": "Lo Probé", "shape": "Experimento en primera persona con un costo o restricción real declarada."},
    {"id": "the-question", "name": "La Pregunta Exacta", "shape": "Formular la pregunta exacta que el espectador ya se hace o buscó."},
    {"id": "the-before-after", "name": "Antes y Después", "shape": "Dos estados contrastantes separados por un único corte o mecanismo."},
    {"id": "the-teardown", "name": "El Despiece", "shape": "Desarmar en público una pieza, sistema o hábito real."},
    {"id": "the-stack", "name": "La Combinación", "shape": "Dos herramientas o reglas simples combinadas en un único resultado."},
    {"id": "the-warning", "name": "La Advertencia", "shape": "Un costo concreto que el espectador está por pagar si sigue igual."},
    {"id": "the-list", "name": "La Lista Contada", "shape": "Un conjunto numerado anunciando el número en la primera línea."},
    {"id": "the-receipt", "name": "La Prueba Primero", "shape": "Mostrar primero el artefacto o evidencia y explicar después."},
    {"id": "the-insider", "name": "Desde Adentro", "shape": "Información o patrón observado desde dentro de un sistema."},
    {"id": "the-impossible", "name": "Afirmación Increíble", "shape": "Enunciar algo que suena falso a primera vista y demostrarlo."},
    {"id": "the-comparison", "name": "La Comparación", "shape": "Dos opciones concretas frente a frente y un ganador claro."},
    {"id": "the-origin", "name": "El Origen", "shape": "De dónde salió realmente un resultado o conducta."},
    {"id": "the-deadline", "name": "La Fecha Límite", "shape": "Algo cambia en una fecha o punto de quiebre específico."},
    {"id": "the-direct-address", "name": "Llamado Directo", "shape": "Nombrar al espectador exacto dentro de las primeras seis palabras."}
  ]
}


---

<!-- SOURCE: rubrics/editorial_rubric_100.json -->
{
  "schema_version": 1,
  "total_max_points": 100,
  "target_score": 90,
  "max_revision_rounds": 2,
  "veto_rule": "Un puntaje >= 90/100 NO aprueba la entrega si existe cualquier defecto crítico abierto (critical_defects_count > 0).",
  "f13_upstream_alignment": {
    "idea_weights_ref": "creative_intelligence.IDEA_SCORING_WEIGHTS",
    "hook_weights_ref": "creative_intelligence.HOOK_SCORING_WEIGHTS + hookscore.py",
    "script_weights_ref": "creative_intelligence.SCRIPT_SCORING_WEIGHTS"
  },
  "criteria": [
    {
      "id": "potencial_idea",
      "label": "Potencial de la idea",
      "max_points": 7,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["interes_audiencia", "potencial_narrativo"],
      "evidence_rule": "Citar ángulo diferencial, conflicto central y por qué importa a la audiencia REINICIA."
    },
    {
      "id": "titulo_miniatura_promesa",
      "label": "Título, miniatura y promesa",
      "max_points": 7,
      "kind": "hybrid_executable_and_subjective",
      "maps_to_f13": ["yt-package", "packaging"],
      "evidence_rule": "Pareja complementaria sin duplicar palabras; titulo <= 100 chars y texto_miniatura <= 45 chars."
    },
    {
      "id": "hook_inicial",
      "label": "Hook inicial",
      "max_points": 10,
      "kind": "hybrid_executable_and_subjective",
      "maps_to_f13": ["HOOK_SCORING_WEIGHTS", "hookscore_clasico"],
      "evidence_rule": "Citar fórmula de las 21 usadas, confirmación del título en la primera frase y 1 sola promesa."
    },
    {
      "id": "retencion_narrativa",
      "label": "Retención narrativa",
      "max_points": 13,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["retencion_potencial"],
      "evidence_rule": "Citar bucles abiertos, re-enganches por capítulo y cero caídas de interés."
    },
    {
      "id": "storytelling",
      "label": "Storytelling",
      "max_points": 9,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["calidad_narrativa"],
      "evidence_rule": "Citar escenas concretas, conflicto vivo y evolución del Trío (EL_AHORA, EL_MANANA, EL_HOY)."
    },
    {
      "id": "progresion_emocional",
      "label": "Progresión emocional",
      "max_points": 8,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["emotional_curve"],
      "evidence_rule": "Citar transiciones tensión → comprensión → alivio → agencia sin tono plano."
    },
    {
      "id": "coherencia_continuidad",
      "label": "Coherencia y continuidad",
      "max_points": 10,
      "kind": "hybrid_executable_and_subjective",
      "maps_to_f13": ["coherencia", "continuity_ledger"],
      "evidence_rule": "Cero capítulos intercambiables, cero contradicciones, cero re-explicación de conceptos cerrados."
    },
    {
      "id": "originalidad",
      "label": "Originalidad",
      "max_points": 8,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["originalidad"],
      "evidence_rule": "Citar metáforas propias y ausencia de clichés motivacionales."
    },
    {
      "id": "rigor_veracidad",
      "label": "Rigor y veracidad",
      "max_points": 8,
      "kind": "hybrid_executable_and_subjective",
      "maps_to_f13": ["mental_health_compliance", "sources"],
      "evidence_rule": "Cero afirmaciones clínicas/pseudociencia; fuentes no verificadas marcadas explícitamente."
    },
    {
      "id": "valor_practico",
      "label": "Valor práctico",
      "max_points": 5,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["claridad"],
      "evidence_rule": "Citar mecanismo o paso concreto accionable por el espectador hoy."
    },
    {
      "id": "duracion_ritmo",
      "label": "Duración y ritmo",
      "max_points": 5,
      "kind": "executable_deterministic",
      "maps_to_f13": ["duracion_estimada", "no_redundancia"],
      "evidence_rule": "Conteo real de palabras dentro de 0.80x–1.30x del objetivo según WPM calibrado, sin relleno."
    },
    {
      "id": "direccion_audiovisual",
      "label": "Dirección audiovisual",
      "max_points": 5,
      "kind": "executable_deterministic",
      "maps_to_f13": ["f13_visual_contract", "f13_audio_execution"],
      "evidence_rule": "100% de IDs válidos en f13_catalogs.json, screen_text <= 9 palabras, contraste narración/estado."
    },
    {
      "id": "payoff_cierre",
      "label": "Payoff y cierre",
      "max_points": 5,
      "kind": "subjective_evidence_required",
      "maps_to_f13": ["calidad_cierre"],
      "evidence_rule": "Todas las promesas abiertas resueltas y cierre memorable coherente con REINICIA."
    }
  ],
  "critical_defects_veto_list": [
    "Duración estimada fuera de rango 8–20 min o fuera de 0.80x–1.30x del objetivo.",
    "Narración modificada respecto a narration_sha256.",
    "Identificador inexistente de componente, personaje, estilo, transición o SFX.",
    "Métricas, fuentes o estudios inventados o afirmación clínica prohibida.",
    "Promesas abiertas sin resolución al cierre o contradicción semántica narración/escena."
  ]
}


---

<!-- SOURCE: schemas/editorial_package.v1.schema.json -->
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "REINICIA Editorial Package V1",
  "type": "object",
  "required": [
    "contract_version",
    "metadata",
    "target_duration",
    "sources",
    "packaging",
    "continuity_ledger",
    "spoken_narration",
    "visual_direction",
    "audio_direction",
    "evaluations",
    "readable_script"
  ],
  "properties": {
    "contract_version": {
      "const": "reinicia_editorial_package.v1"
    },
    "metadata": {
      "type": "object",
      "required": [
        "episode_slug",
        "tema",
        "language",
        "channel",
        "created_at",
        "generated_with",
        "tool_capabilities"
      ],
      "properties": {
        "episode_slug": {
          "type": "string",
          "minLength": 3
        },
        "tema": {
          "type": "string",
          "minLength": 5
        },
        "language": {
          "const": "es-419"
        },
        "channel": {
          "const": "REINICIA"
        },
        "created_at": {
          "type": "string"
        },
        "generated_with": {
          "type": "string"
        },
        "tool_capabilities": {
          "type": "object",
          "required": [
            "web_search_used",
            "python_validator_executed",
            "limitations_declared"
          ],
          "properties": {
            "web_search_used": {
              "type": "boolean"
            },
            "python_validator_executed": {
              "type": "boolean"
            },
            "limitations_declared": {
              "type": "string"
            }
          }
        }
      }
    },
    "target_duration": {
      "type": "object",
      "required": [
        "target_duration_min",
        "voice_provider",
        "calibrated_wpm",
        "wpm_source",
        "target_words",
        "min_words",
        "max_words",
        "estimated_duration_sec"
      ],
      "properties": {
        "target_duration_min": {
          "type": "number",
          "minimum": 8.0,
          "maximum": 20.0
        },
        "voice_provider": {
          "type": "string",
          "enum": [
            "edge-tts",
            "kokoro-local",
            "provisional"
          ]
        },
        "calibrated_wpm": {
          "type": "number",
          "minimum": 100,
          "maximum": 190
        },
        "wpm_source": {
          "type": "string"
        },
        "target_words": {
          "type": "integer",
          "minimum": 800
        },
        "min_words": {
          "type": "integer",
          "minimum": 640
        },
        "max_words": {
          "type": "integer",
          "maximum": 4500
        },
        "estimated_duration_sec": {
          "type": "number",
          "minimum": 384.0,
          "maximum": 1560.0
        }
      }
    },
    "sources": {
      "type": "object",
      "required": [
        "verified_sources",
        "unverified_or_pending",
        "audience_questions"
      ],
      "properties": {
        "verified_sources": {
          "type": "array"
        },
        "unverified_or_pending": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "audience_questions": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "minItems": 1
        }
      }
    },
    "packaging": {
      "type": "object",
      "required": [
        "selected_id",
        "selection_reason",
        "description",
        "tags",
        "candidates",
        "hook_candidates",
        "selected_hook_id"
      ],
      "properties": {
        "selected_id": {
          "type": "string",
          "enum": [
            "M1",
            "M2",
            "M3"
          ]
        },
        "selection_reason": {
          "type": "string",
          "minLength": 10
        },
        "description": {
          "type": "string",
          "minLength": 20
        },
        "tags": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "minItems": 3,
          "maxItems": 20
        },
        "selected_hook_id": {
          "type": "string"
        },
        "hook_candidates": {
          "type": "array",
          "minItems": 3,
          "maxItems": 10
        },
        "candidates": {
          "type": "array",
          "minItems": 3,
          "maxItems": 3,
          "items": {
            "type": "object",
            "required": [
              "id",
              "title",
              "text",
              "concept",
              "action",
              "composition",
              "emotion",
              "characters",
              "reason",
              "evidence_ids",
              "hypothesis"
            ]
          }
        }
      }
    },
    "continuity_ledger": {
      "type": "object",
      "required": [
        "central_thesis",
        "open_promises",
        "resolved_promises",
        "explained_concepts",
        "characters_arc",
        "visual_metaphors",
        "pending_payoffs"
      ]
    },
    "spoken_narration": {
      "type": "object",
      "required": [
        "structure_name",
        "narration_locked",
        "narration_sha256",
        "total_words",
        "blocks"
      ],
      "properties": {
        "structure_name": {
          "type": "string"
        },
        "narration_locked": {
          "const": true
        },
        "narration_sha256": {
          "type": "string",
          "pattern": "^[a-f0-9]{64}$"
        },
        "total_words": {
          "type": "integer",
          "minimum": 800
        },
        "blocks": {
          "type": "array",
          "minItems": 4,
          "maxItems": 60,
          "items": {
            "type": "object",
            "required": [
              "block_id",
              "beat_type",
              "personaje",
              "narracion_exacta",
              "proposito_narrativo",
              "objetivo_emocional",
              "texto_pantalla",
              "transicion"
            ]
          }
        }
      }
    },
    "visual_direction": {
      "type": "object",
      "required": [
        "style_id",
        "timing_note",
        "scenes"
      ],
      "properties": {
        "style_id": {
          "type": "string"
        },
        "timing_note": {
          "type": "string"
        },
        "scenes": {
          "type": "array",
          "minItems": 4,
          "maxItems": 60,
          "items": {
            "type": "object",
            "required": [
              "block_id",
              "narrative_unit",
              "characters",
              "component",
              "engine",
              "camera",
              "transition",
              "element_animation",
              "screen_text",
              "visual_concept",
              "metaphor",
              "properties"
            ]
          }
        },
        "sequences": {
          "type": "array",
          "maxItems": 60,
          "description": "Secuencias opcionales de continuidad visual que agrupan múltiples unidades narrativas relacionadas.",
          "items": {
            "type": "object",
            "required": [
              "sequence_id",
              "unit_ids",
              "visual_arc"
            ],
            "properties": {
              "sequence_id": {
                "type": "string",
                "minLength": 2
              },
              "unit_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                },
                "minItems": 2
              },
              "metaphor": {
                "type": "string"
              },
              "visual_arc": {
                "type": "string",
                "minLength": 5
              }
            }
          }
        },
        "visual_units": {
          "type": "array",
          "minItems": 1,
          "maxItems": 240,
          "description": "Dirección audiovisual semántica por unidades narrativas (compatible con v1). No incluir timestamps definitivos: F13 resuelve start/end desde el audio real y word_timestamps.",
          "items": {
            "type": "object",
            "required": [
              "unit_id",
              "block_id",
              "narration_fragment",
              "narrative_intent",
              "concept",
              "emotion",
              "component",
              "properties",
              "screen_text",
              "visual_action",
              "camera",
              "transition",
              "continuity_with_prev",
              "emphasis",
              "sfx",
              "alternatives"
            ],
            "properties": {
              "unit_id": {
                "type": "string",
                "minLength": 2
              },
              "block_id": {
                "type": "string",
                "minLength": 2
              },
              "narration_fragment": {
                "type": "string",
                "minLength": 4
              },
              "narrative_intent": {
                "type": "string",
                "minLength": 3
              },
              "narrative_unit": {
                "type": "string",
                "enum": [
                  "HOOK",
                  "CONTEXTO",
                  "PROBLEMA",
                  "EXPLICACION",
                  "CONTRASTE",
                  "METAFORA",
                  "DESCUBRIMIENTO",
                  "CONSECUENCIA",
                  "RESOLUCION",
                  "PAYOFF"
                ]
              },
              "concept": {
                "type": "string",
                "minLength": 3
              },
              "emotion": {
                "type": "string",
                "minLength": 2
              },
              "component": {
                "type": "string",
                "minLength": 3
              },
              "properties": {
                "type": "object"
              },
              "screen_text": {
                "type": "string"
              },
              "visual_action": {
                "type": "string",
                "minLength": 3
              },
              "visual_evolution": {
                "type": "string"
              },
              "camera": {
                "type": "string",
                "enum": [
                  "static",
                  "push_in",
                  "pull_out",
                  "pan_left",
                  "pan_right",
                  "zoom_pulse",
                  "handheld_subtle"
                ]
              },
              "transition": {
                "type": "string",
                "minLength": 2
              },
              "continuity_with_prev": {
                "type": "string"
              },
              "emphasis": {
                "oneOf": [
                  {
                    "type": "string",
                    "enum": [
                      "static",
                      "low",
                      "medium",
                      "high",
                      "peak"
                    ]
                  },
                  {
                    "type": "object",
                    "properties": {
                      "level": {
                        "type": "string",
                        "enum": [
                          "static",
                          "low",
                          "medium",
                          "high",
                          "peak"
                        ]
                      },
                      "word": {
                        "type": "string"
                      },
                      "subtext": {
                        "type": "string"
                      }
                    }
                  }
                ]
              },
              "sfx": {
                "oneOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "array",
                    "items": {
                      "type": "string"
                    },
                    "maxItems": 4
                  }
                ]
              },
              "alternatives": {
                "type": "array",
                "items": {
                  "type": "string"
                },
                "maxItems": 4
              },
              "characters": {
                "type": "array",
                "items": {
                  "type": "string",
                  "enum": [
                    "EL_AHORA",
                    "EL_MANANA",
                    "EL_HOY"
                  ]
                },
                "minItems": 1,
                "maxItems": 3
              },
              "engine": {
                "type": "string",
                "enum": [
                  "auto",
                  "remotion",
                  "hyperframes"
                ]
              },
              "element_animation": {
                "type": "string",
                "enum": [
                  "none",
                  "fade",
                  "raise",
                  "mask"
                ]
              },
              "shot": {
                "type": "string"
              },
              "composition": {
                "type": "string"
              },
              "metaphor": {
                "type": "string"
              },
              "sequence_id": {
                "type": "string"
              }
            },
            "not": {
              "anyOf": [
                {
                  "required": [
                    "start_sec"
                  ]
                },
                {
                  "required": [
                    "end_sec"
                  ]
                },
                {
                  "required": [
                    "start_ms"
                  ]
                },
                {
                  "required": [
                    "end_ms"
                  ]
                },
                {
                  "required": [
                    "duration_sec"
                  ]
                },
                {
                  "required": [
                    "start_frame"
                  ]
                },
                {
                  "required": [
                    "end_frame"
                  ]
                },
                {
                  "required": [
                    "duration_frames"
                  ]
                }
              ]
            }
          }
        },
        "units": {
          "type": "array",
          "minItems": 1,
          "maxItems": 600,
          "description": "Ordered literal fragments covering each referenced block, without final timestamps. Uncovered blocks retain legacy scenes.",
          "items": {
            "type": "object",
            "required": [
              "action",
              "alternatives",
              "block_id",
              "camera",
              "component",
              "continuity",
              "emotion",
              "emphasis",
              "evolution",
              "narration",
              "narrative_unit",
              "properties",
              "purpose",
              "screen_text",
              "sfx",
              "transition",
              "unit_id",
              "visual_concept"
            ],
            "additionalProperties": false,
            "properties": {
              "narrative_unit": {
                "enum": [
                  "HOOK",
                  "CONTEXTO",
                  "PROBLEMA",
                  "EXPLICACION",
                  "CONTRASTE",
                  "METAFORA",
                  "DESCUBRIMIENTO",
                  "CONSECUENCIA",
                  "RESOLUCION",
                  "PAYOFF"
                ]
              },
              "camera": {
                "enum": [
                  "static",
                  "push_in",
                  "pull_out",
                  "pan_left",
                  "pan_right",
                  "zoom_pulse",
                  "handheld_subtle"
                ]
              },
              "visual_concept": {
                "type": "string"
              },
              "unit_id": {
                "type": "string"
              },
              "component": {
                "enum": [
                  "AnimatedClock",
                  "AnimatedCurveGauge",
                  "AnimatedGlobe",
                  "BalanceScaleViz",
                  "BioBatteryPulseCard",
                  "BlueprintStepLayout",
                  "BrainVisualization",
                  "CardCarousel3D",
                  "ChalkboardSketchCard",
                  "ChapterChecklistCard",
                  "CheatSheetSummaryCard",
                  "ChecklistTerminalCard",
                  "ComicPanelsCard",
                  "CoverDepthTitle",
                  "CrowdSimulation",
                  "DailyTimelineCard",
                  "Day16HoursBarCard",
                  "DistributionCurve",
                  "DominoChainViz",
                  "EnergyBudgetBars",
                  "FlashRecapCard",
                  "FlipMythCard",
                  "ForkPathViz",
                  "FreezeFrameAnnotation",
                  "FrostedGlassCard",
                  "HabitLoopEscapeViz",
                  "IconGrid100Card",
                  "InfiniteMindWall",
                  "InternalChatUI",
                  "IsometricBentoWall",
                  "KineticPunchline",
                  "LineChart",
                  "LiveDopamineLedger",
                  "LiveReframingCard",
                  "LockedCardsDeckCard",
                  "Matrix2x2Card",
                  "MementoMoriDotsCard",
                  "MentalNoiseDistortion",
                  "MentalSliderControl",
                  "MiroPostItBoard",
                  "MythStrikethrough",
                  "NeuroToggleSwitch",
                  "NotificationCascadeCard",
                  "OdometerMetricCard",
                  "OnionLayersZoomCard",
                  "OrbitalConceptHub",
                  "OutroEndScreen",
                  "OverTheShoulderHUD",
                  "PaperHighlightCard",
                  "ProgressStairs",
                  "QuickQuizCard",
                  "RadarSkillsCard",
                  "RadialProgress",
                  "RedactedDossierCard",
                  "SceneBeforeAfter",
                  "SceneCharacterDialogue",
                  "SceneComparison",
                  "SceneExplanation",
                  "SceneImpact",
                  "SceneInfographic",
                  "SceneKineticTitle",
                  "SceneMetaphor",
                  "SceneNarrative",
                  "SceneQuote",
                  "SceneResolution",
                  "SceneTimeline",
                  "ScrambleRevealCard",
                  "SearchAndTimerCard",
                  "SplitShadowMetaphor",
                  "SplitTypography",
                  "SpotlightCharacter",
                  "StreakHeatmapCard",
                  "StudyPaper3D",
                  "SwarmToLaserViz",
                  "ThoughtLoop",
                  "TopoJourneyMap",
                  "WalkingCharacter",
                  "XRayLoupeCard",
                  "YoutubeCommentCard"
                ]
              },
              "action": {
                "type": "string"
              },
              "emotion": {
                "type": "string"
              },
              "purpose": {
                "type": "string"
              },
              "transition": {
                "enum": [
                  "cut",
                  "none",
                  "fade",
                  "dissolve",
                  "slide",
                  "wipe",
                  "push",
                  "zoom",
                  "cross_zoom",
                  "zoom_blur",
                  "blur_slide",
                  "film_burn",
                  "light_leak",
                  "whip_pan",
                  "impact_cut",
                  "iris",
                  "mask_reveal",
                  "match_cut",
                  "flip",
                  "clockWipe"
                ]
              },
              "block_id": {
                "type": "string"
              },
              "narration": {
                "type": "string"
              },
              "evolution": {
                "type": "string"
              },
              "screen_text": {
                "type": "string"
              },
              "properties": {
                "type": "object"
              },
              "continuity": {
                "type": "object",
                "required": [
                  "from_unit",
                  "relationship"
                ],
                "additionalProperties": false,
                "properties": {
                  "from_unit": {
                    "type": "string"
                  },
                  "relationship": {
                    "type": "string"
                  }
                }
              },
              "emphasis": {
                "type": "array",
                "items": {
                  "type": "object",
                  "required": [
                    "anchor",
                    "text"
                  ],
                  "additionalProperties": false,
                  "properties": {
                    "anchor": {
                      "type": "string"
                    },
                    "text": {
                      "type": "string"
                    }
                  }
                }
              },
              "sfx": {
                "type": "array",
                "items": {
                  "type": "object",
                  "required": [
                    "asset",
                    "anchor",
                    "purpose"
                  ],
                  "additionalProperties": false,
                  "properties": {
                    "asset": {
                      "type": "string"
                    },
                    "anchor": {
                      "type": "string"
                    },
                    "purpose": {
                      "type": "string"
                    }
                  }
                }
              },
              "alternatives": {
                "type": "array",
                "items": {
                  "type": "object",
                  "required": [
                    "component",
                    "properties",
                    "reason"
                  ],
                  "additionalProperties": false,
                  "properties": {
                    "component": {
                      "enum": [
                        "AnimatedClock",
                        "AnimatedCurveGauge",
                        "AnimatedGlobe",
                        "BalanceScaleViz",
                        "BioBatteryPulseCard",
                        "BlueprintStepLayout",
                        "BrainVisualization",
                        "CardCarousel3D",
                        "ChalkboardSketchCard",
                        "ChapterChecklistCard",
                        "CheatSheetSummaryCard",
                        "ChecklistTerminalCard",
                        "ComicPanelsCard",
                        "CoverDepthTitle",
                        "CrowdSimulation",
                        "DailyTimelineCard",
                        "Day16HoursBarCard",
                        "DistributionCurve",
                        "DominoChainViz",
                        "EnergyBudgetBars",
                        "FlashRecapCard",
                        "FlipMythCard",
                        "ForkPathViz",
                        "FreezeFrameAnnotation",
                        "FrostedGlassCard",
                        "HabitLoopEscapeViz",
                        "IconGrid100Card",
                        "InfiniteMindWall",
                        "InternalChatUI",
                        "IsometricBentoWall",
                        "KineticPunchline",
                        "LineChart",
                        "LiveDopamineLedger",
                        "LiveReframingCard",
                        "LockedCardsDeckCard",
                        "Matrix2x2Card",
                        "MementoMoriDotsCard",
                        "MentalNoiseDistortion",
                        "MentalSliderControl",
                        "MiroPostItBoard",
                        "MythStrikethrough",
                        "NeuroToggleSwitch",
                        "NotificationCascadeCard",
                        "OdometerMetricCard",
                        "OnionLayersZoomCard",
                        "OrbitalConceptHub",
                        "OutroEndScreen",
                        "OverTheShoulderHUD",
                        "PaperHighlightCard",
                        "ProgressStairs",
                        "QuickQuizCard",
                        "RadarSkillsCard",
                        "RadialProgress",
                        "RedactedDossierCard",
                        "SceneBeforeAfter",
                        "SceneCharacterDialogue",
                        "SceneComparison",
                        "SceneExplanation",
                        "SceneImpact",
                        "SceneInfographic",
                        "SceneKineticTitle",
                        "SceneMetaphor",
                        "SceneNarrative",
                        "SceneQuote",
                        "SceneResolution",
                        "SceneTimeline",
                        "ScrambleRevealCard",
                        "SearchAndTimerCard",
                        "SplitShadowMetaphor",
                        "SplitTypography",
                        "SpotlightCharacter",
                        "StreakHeatmapCard",
                        "StudyPaper3D",
                        "SwarmToLaserViz",
                        "ThoughtLoop",
                        "TopoJourneyMap",
                        "WalkingCharacter",
                        "XRayLoupeCard",
                        "YoutubeCommentCard"
                      ]
                    },
                    "properties": {
                      "type": "object"
                    },
                    "reason": {
                      "type": "string"
                    }
                  }
                }
              },
              "characters": {
                "type": "array",
                "items": {
                  "enum": [
                    "EL_AHORA",
                    "EL_MANANA",
                    "EL_HOY"
                  ]
                }
              },
              "shot": {
                "type": "string"
              },
              "composition": {
                "type": "string"
              },
              "element_animation": {
                "enum": [
                  "none",
                  "fade",
                  "raise",
                  "mask"
                ]
              },
              "engine": {
                "enum": [
                  "auto",
                  "remotion",
                  "hyperframes"
                ]
              }
            }
          }
        }
      }
    },
    "audio_direction": {
      "type": "object",
      "required": [
        "voice_provider",
        "timing_is_provisional_until_f13_tts",
        "music_acts",
        "cues"
      ],
      "properties": {
        "voice_provider": {
          "type": "string"
        },
        "timing_is_provisional_until_f13_tts": {
          "const": true
        },
        "music_acts": {
          "type": "object"
        },
        "cues": {
          "type": "array"
        }
      }
    },
    "evaluations": {
      "type": "object",
      "required": [
        "rubric_version",
        "total_score",
        "target_score",
        "approved",
        "critical_defects",
        "criteria_scores",
        "revision_rounds"
      ],
      "properties": {
        "rubric_version": {
          "type": "integer"
        },
        "total_score": {
          "type": "number",
          "minimum": 0,
          "maximum": 100
        },
        "target_score": {
          "type": "number"
        },
        "approved": {
          "type": "boolean"
        },
        "critical_defects": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "criteria_scores": {
          "type": "object"
        },
        "revision_rounds": {
          "type": "integer",
          "minimum": 0,
          "maximum": 2
        }
      }
    },
    "readable_script": {
      "type": "string",
      "minLength": 200
    }
  }
}
