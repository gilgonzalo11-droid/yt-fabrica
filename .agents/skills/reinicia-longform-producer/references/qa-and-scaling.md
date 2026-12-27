# QA Liviano, Escalabilidad por Capítulos y Recuperación

## 1. Higiene de Contexto (Conversación Limpia y Lecturas Acotadas)
- **Contexto acotado:** para producciones nuevas, preferir un chat limpio y consultar solo los archivos pertinentes.
- **Sin acumulación multimodal innecesaria:** no cargar en contexto decenas de PNGs sueltos `1920×1080` ni múltiples WAVs pesados repetidamente. Priorizar los contact sheets (`chXX_contact_sheet.png`, `final_contact_sheet.png`, `preview_legibilidad_movil.png`) y abrir PNGs individuales únicamente ante dudas o defectos concretos.
- **Ejecución paralela segura:** mientras `render-chapter` renderiza `ch01` en segundo plano, podés escribir `audio_mix_plan.json`, correr `mix-audio --target-duration <seg>` o programar `ch02`. No lanzar dos renders de video simultáneos.


## 2. Comprobaciones funcionales de render y entrega

**Compuerta de capítulo 1.** Recomendada en largos de al menos 8 minutos. Si el encargo indica `GATE_CH01`, validar el plan completo con `validate-plan`, producir y alinear toda la voz con `voice` y `align-audio`, y programar y renderizar en modo rápido solo `ch01`. Entregar `chapters/ch01_video.mp4` y una vista previa corta sincronizada con el audio de `ch01`. Esperar aprobación humana del ritmo y la propuesta visual antes de programar o renderizar `ch02`–`ch06` o cualquier capítulo restante.


- **Muestras previas y ráfagas en movimiento (`check-chapter`):** usá `check-chapter --burst 0:15:1.5 --transitions <seg> --check-plan` para revisar el hook, giros y transiciones antes de renderizar. Además del contact sheet, `check-chapter` analiza cambios píxel a píxel (`snapshot_motion`) y detecta fotogramas negros/vacíos o pares congelados.
- **QA funcional sobre composición o MP4 (`qa-check`):** ejecutá `f13_tool.py qa-check --episode <dir> [--video <mp4>] [--preview-mp4]` para generar `qa/qa_report.json` (y opcionalmente `qa/preview_480p.mp4`), detectando automáticamente:
  1. Planificación vacía o incompleta (`art_bible.json`, `storyboard.json`).
  2. Desvíos entre storyboard y composición (escenas/herramientas declaradas ausentes, assets rotos, dependencia excesiva de `drawMediaShot`).
  3. Inmovilidad prolongada no marcada como intencional (`>= 3.5 s` con MAD bajo), frames negros/vacíos y cortes defectuosos en uniones.
  4. Música de fondo casi inaudible o compitiendo con la voz (`music_audibility` en `audio_mix_report.json`) y silencios vocales anormales.
- **Complemento, nunca burocracia ni juez de entretenimiento:** las hojas de contacto siguen disponibles como inspección rápida complementaria y las métricas automáticas ayudan a cazar defectos reales, pero **no** miden por sí solas el entretenimiento ni reemplazan la reproducción continua y escucha humana.
- **Estado de entrega:** reutilizá `technical_report.json`, `qa/qa_report.json`, `qa/final_contact_sheet.png` y `rights_report.json`. Separá claramente la validación técnica/visual parcial de la reproducción continua, la escucha y la aprobación humana.

## 3. Composición Continua vs. Capítulos (`8–20 min`) y Checkpoints
- **Composición continua modular (`scaffold-composition`):** preferible en piezas cortas/medias o cuando la narrativa exige continuidad fluida sin costuras (`compositions/main/` con `scenes/*.js`, `film.js` liviano y `subtitles_data.js` desde `episode_words.json`). `mix-audio` y `assemble` reconocen `chapters/main_video.mp4` automáticamente aunque la locución se haya sintetizado en múltiples bloques.
- **Capítulos independientes (`scaffold-chapter --all`):** útiles en largos extensos (`8–20 min`), producción con motores mixtos o recuperación parcial con checkpoints SHA-256 (`reused_checkpoint: true`) y `continuity_ledger.json` compartido.
- **Resiliencia y disk guard:** usar `render-preflight --duration <seg>` para el tramo activo. `F13_RENDER_TEMP_DIR` puede apuntar a otro volumen. Ante interrupción usar `scripts/f13_tool.py resume --episode <ep>`.
- **Ensamblado (`assemble`):** unifica el video final (continuo o por capítulos) con `output/audio_master.wav`, verifica `h264`/`yuv420p`/`30 fps`/`aac 48 kHz`, decodificación (`-xerror`), sonoridad EBU R128 y genera `qa/final_contact_sheet.png`.
