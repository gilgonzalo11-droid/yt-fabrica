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
