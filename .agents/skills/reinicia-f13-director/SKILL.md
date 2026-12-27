---
name: reinicia-f13-director
description: Guía la dirección creativa, el guion, las referencias, la puesta en escena y los criterios artísticos de videos largos originales de REINICIA en Fábrica 13.
---

# REINICIA · Dirección audiovisual para Fábrica 13

[AGENTS.md](../../../AGENTS.md) gobierna la operación, autorizaciones y entrega. Esta skill guía historia, arte, puesta en escena y criterio visual. Para comandos técnicos, render y mezcla, consultá [reinicia-longform-producer](../reinicia-longform-producer/SKILL.md).

## 1. Conocimiento consultable (a demanda)

- **Referentes y retención:** [investigacion_audiovisual_reinicia.md](../../../knowledge/audiovisual/sources/investigacion_audiovisual_reinicia.md) (10 largos EN/ES observados), [corpus de 35 referencias](references/corpus.md), [inventario](references/inventario.csv) y [análisis temporal](references/analisis-temporal.md). Extraé mecanismos observables sin copiar identidades; distinguí siempre observación de inferencia.
- **Oficio y revisión:** [direccion.md](references/direccion.md), [voz-y-qa.md](references/voz-y-qa.md) y [revision-perceptiva.md](references/revision-perceptiva.md) (este último solo en auditorías profundas).
- **Memoria y recursos ejecutables:** [REUSABLE_CATALOG.md](../../../knowledge/audiovisual/REUSABLE_CATALOG.md), [CREATIVE_MEMORY.md](../../../knowledge/audiovisual/CREATIVE_MEMORY.md), [creative_history.json](../../../config/creative_history.json) y [lemo-opuscar-catalog.md](../../../knowledge/audiovisual/lemo-opuscar-catalog.md).

## 2. Traducir investigación y concepto en decisiones ejecutables

- **Audiencia y temas.** La audiencia principal son adultos de **25–54 años**. Los tres pilares son disciplina práctica sin motivación, control de la procrastinación y del uso del celular, y calma mental bajo presión.
- **Duración.** Cada video largo nuevo apunta a **8:30 a 11:00 minutos**, salvo indicación explícita del usuario. Evitar prototipos de 1 a 4 minutos como videos largos.
- **Idioma.** Usar **español latinoamericano neutro natural** en guiones, títulos, locución, `style_prompt`, utilería y subtítulos. Usar «tú» en lugar de «vos», sin modismos regionales ni acartonamiento de doblaje. Toda la utilería y todo texto en pantalla deben estar **100 % en español**.
- **Modo de producción.** El **Modo Libre** es el predeterminado para toda producción nueva. Usar **100 % animación en código** con 2D editorial, motion design o 3D procedural (HyperFrames, GSAP, F13Craft, Canvas, Three.js, etc.), sin Google Flow ni el trío 3D. Reservar el **Modo Híbrido** (Google Flow vía Browser + animación en código + `EL_HOY`, `EL_AHORA`, `EL_MANANA`) únicamente para encargos en los que el usuario lo solicite explícitamente.

Antes de programar, completar `art_bible.json` y `storyboard.json` con las siguientes decisiones y validar ambos con `f13_tool.py validate-plan`.

1. **Promesa y gancho (`0–15 s`):** definí la pregunta central y cómo la apertura valida **título + miniatura** entrando *in media res* (`in_media_res`, `character_conflict`, `experimental_paradox` o `perceptual_contrast` según [investigacion_audiovisual_reinicia.md](../../../knowledge/audiovisual/sources/investigacion_audiovisual_reinicia.md)). Evitá logos previos, placas estáticas expositivas o revelar la tesis en la primera frase.
2. **Estructura causal y ritmo:** encadená escenas con **"pero / por lo tanto"**, planificá **rehooks** en valles naturales de atención y cerrá con un **callback visual** transformado por una acción real. Elegí **composición continua modular** o **capítulos** según la historia y duración, nunca por fragmentación mecánica de la voz.
3. **Cohesión de arte (`art_bible.json`):** fijá paleta, tipografía, mundo visual, materiales, iluminación, gramática de cámara y estrategia de capas Flow (`flow_layering_strategy`) según el modo elegido. Revisá `creative_history.json`. Mantener una **familia visual editorial coherente y reconocible de canal** entre episodios. Variar metáforas, composiciones, escenas y recursos narrativos en cada episodio para evitar el aspecto de plantilla sin cambiar radicalmente de género gráfico cada semana. Evitá choques bruscos entre placas 3D ricas y dibujos geométricos rudimentarios sin textura. Localizá al **100 % en español** toda utilería y rótulo en pantalla.
4. **Storyboard accionable (`storyboard.json`):** para cada escena/beat especificá tiempo o ancla de voz, **estado inicial → acción visible → estado final**, encuadre/cámara, modo de capas (`layering_mode`), herramientas concretas elegidas y diseño sonoro. Aplicá la **Prueba del Silencio**: si al mutear el relato no se entiende qué ocurre ni qué cambia, reescribí la puesta en escena antes de programar.

## 3. Libertad tecnológica y calidad de ejecución

- **Lista negra de clichés «PowerPoint».** En largos se prohíben por defecto las listas de tareas o libretas repetidas, los círculos numerados 1-2-3, los engranajes genéricos girando, los relojes circulares de relleno y los bustos quietos hablando sobre fondos planos.
- **Casting obligatorio de herramientas en `storyboard.json`.** Desde 8 minutos, consultar `f13_tool.py catalog` y declarar por capítulo y secuencia las herramientas ejecutables (`tools` o `tech_family`) y su función narrativa. Usar al menos **tres familias técnicas distintas** por episodio de 8–11 minutos, sin cuotas por escena. Elegir según la acción entre Three.js (`--browser-gpu hardware`), Matter.js, Rough.js, GSAP (MorphSVG, DrawSVG, MotionPath o Physics2D), bloques de HyperFrames Registry (`camera-dolly-zoom`, `match-cut`, `beat-freeze-cut`), demos ejecutables de Lemo-Opuscar o actuación multiplano con F13Craft. Canvas 2D plano por sí solo es insuficiente.
- **Ritmo y continuidad.** En `ch01`, de 0 a 30 s, mantener acción narrativa continua con al menos cuatro cambios de plano, escala o transformación real. Prohibidos los cortes a diagramas o relojes planos expositivos. Registrar tiempos y cambios visibles. Alternar detalle, plano medio, abierto y metáfora física animada cada 4–7 s aproximadamente. No repetir motivo ni encuadre en escenas consecutivas salvo retorno deliberado marcado con `"intentional_callback": true`.
- Cada recurso debe servir a la narrativa y la calidad visual. Evitar librerías o efectos añadidos solo para cubrir el mínimo.
- **Consultá implementaciones reales antes de improvisar:** ejecutá `f13_tool.py catalog --kind resources|demos|libs|registry|components` para inspeccionar demos ejecutables de Lemo-Opuscar (`styles/*/demo/`), bloques de HyperFrames Registry, componentes en `remotion/src/`, plugins de GSAP, Three.js, Matter.js, Rough.js, D3, p5, `f13_raster.py` y la capa artesanal **`F13Craft`** (`assets/f13_kit/f13_craft.js`).
- **Imágenes estáticas con intención, nunca como muleta:** `drawMediaShot` sirve para planos pictóricos o pausas deliberadas, **no** para sustituir actuación, diálogo ni acontecimientos que piden movimiento independiente. Cuando una escena requiera personajes actuando, diálogo o profundidad, usá capas separadas (`F13Craft.drawFlowLayer` / `drawParallaxScene`), personajes articulados/expresivos (`F13Craft.drawCharacter` / `drawHand`), 2.5D/3D (`createStage3D` / Three.js), ráfagas de poses o clips animados.
- **Actuación y explicación reales:**
  - *Actuación:* bloqueá intención, mirada, anticipación, contacto y reacción; aprovechá el diálogo multi-hablante (hasta 2 voces en Gemini TTS) cuando el conflicto sea interno. Solo en Modo Híbrido, aprovechá la química del trío (`EL_HOY`, `EL_AHORA`, `EL_MANANA`).
  - *Explicación:* construí demostraciones visuales y metáforas físicas habitables que se transformen en pantalla; evitá tarjetas/diapositivas que repiten lo que ya dice la voz.

## 4. Criterio artístico en QA y aprendizaje

- Cada ID de escena de `storyboard.json` debe aparecer explícitamente en el código de composición para que `qa-check` lo detecte.
- Aplicá **3 niveles de QA** sobre previews y muestras representativas (hook `0–15 s`, giros, transiciones y cierre):
  - **Graves (corregir siempre):** audio roto, música enterrada o desincronización, texto ilegible o en otro idioma, fotogramas negros/rotos, aperturas estáticas sin acontecimiento, fallos graves de la Prueba del Silencio o errores informativos.
  - **Perceptibles (corregir si compensa):** inmovilidad prolongada no intencional, choques estéticos entre capas, pausas muertas que frenan la narración o desvíos frente al storyboard.
  - **Menores (aceptar y cerrar):** detalles que no afectan comprensión ni experiencia.
- La validación técnica y las métricas automáticas ayudan a detectar defectos, pero **no** prueban calidad artística ni reemplazan la reproducción continua humana. Registrá aprendizajes relevantes en `CREATIVE_MEMORY.md` diferenciando `[VERIFICADO]`, `[HIPÓTESIS]` y `[PENDIENTE]`.
