# Workflow: Redacción por Bloques con Memoria de Continuidad

Usar este flujo cuando el límite de salida del chat impida emitir un guion de 12–20 minutos + JSON completo en una sola respuesta.

1. **Turno 1 — Arquitectura y Packaging:**
   - Ejecutar pasos 1–9 (`research`, `ideas`, `packaging M1..M3`, `5 hooks` + ganador, `narrative_arc`, presupuesto exacto de palabras por capítulo y `continuity_ledger` inicial).
2. **Turnos intermedios — Redacción por Actos (máximo 3–5 bloques por turno):**
   - Redactar los bloques siguientes respetando el presupuesto de palabras asignado y actualizando explícitamente `continuity_ledger` al cierre del turno (`open_promises`, `explained_concepts`, `emotional_curve`, `pending_payoffs`).
   - **Prohibido** presentar un turno intermedio como guion final terminado.
3. **Turno final — Revisión Global y Exportación:**
   - Revisar todo el guion unido contra `continuity_ledger`, verificar cumplimiento de palabra/duración, puntuar `editorial_rubric_100.json`, corregir defectos detectados (máx. 2 pasadas) y emitir recién entonces el paquete JSON `reinicia_editorial_package.v1` completo + guion legible.
