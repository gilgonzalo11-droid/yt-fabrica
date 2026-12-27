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
