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
