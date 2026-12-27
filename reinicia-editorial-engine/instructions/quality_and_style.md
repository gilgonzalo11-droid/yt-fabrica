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
