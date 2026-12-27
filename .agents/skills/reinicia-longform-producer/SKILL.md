---
name: reinicia-longform-producer
description: Ejecuta técnicamente videos de Fábrica 13 con las herramientas instaladas. Consulta esta skill para comandos, voz y tiempos, mezcla, QA funcional, render, recuperación y entrega del MP4.
---

# REINICIA Long-Form Producer

[AGENTS.md](../../../AGENTS.md) gobierna esta ejecución y [reinicia-f13-director](../reinicia-f13-director/SKILL.md) guía las decisiones creativas. Abrí solo la referencia que resuelva el paso actual.

1. **Planificación y contexto para subagentes:** completá `art_bible.json` y `storyboard.json` con decisiones reales y verificálos con `f13_tool.py validate-plan --episode <dir>`. Antes de delegar escenas a subagentes, generá su paquete de contexto con `f13_tool.py plan-brief --episode <dir> [--chapter <cid>] [--scenes s1,s2]`.
2. **Recursos y scaffold (continuo o por capítulos):** explorá implementaciones ejecutables con `f13_tool.py catalog --kind resources|demos|libs|registry|components --query "<tema>"`. Elegí la estructura que sirva a la pieza:
   - **Composición continua modular:** `scaffold-composition --episode <dir> [--lib three --lib rough --gsap-plugin SplitText]` crea `compositions/main/` con `scenes/*.js`, `assets/f13_craft.js`, `assets/plan_context.js` y subtítulos completos de `episode_words.json`.
   - **Capítulos independientes (largos o motores mixtos):** `scaffold-chapter --episode <dir> --all [--lib ...] [--gsap-plugin ...]`.
   - Ver [contracts-and-tools.md](./references/contracts-and-tools.md) y [REUSABLE_CATALOG.md](../../../knowledge/audiovisual/REUSABLE_CATALOG.md) para APIs (`F13Cinema`, `F13Motion`, `F13Craft`), esquemas y hardlinks en solo lectura.
3. **Voz y mezcla calibrada:** sintetizá primero la locución definitiva con Gemini TTS multiparte (`voice`, manteniendo fluidez y recortando silencios excesivos con `align-audio`). En `mix-audio`, omití `gain_db` (o usá `"auto"`) en `music_tracks` para calibrar automáticamente frente al *sidechain* y verificá `music_audibility` en `output/audio_mix_report.json`. Ver [voice-and-sound.md](./references/voice-and-sound.md).
4. **QA funcional, render y entrega:** usá `check-chapter --burst 0:15:1.5 --check-plan` antes de renderizar y `qa-check --episode <dir> [--preview-mp4]` sobre el render para detectar planificación vacía, desvíos storyboard↔código, inmovilidad prolongada, saltos/frames negros y música inaudible (como complemento de las hojas de contacto). Corré `render-preflight`, un solo render a la vez (`render-chapter` con HyperFrames nativo en [hyperframes-f13](../hyperframes-f13/SKILL.md) o Remotion), `assemble` (compatible con modo continuo y por capítulos) y `package` / `thumbnails-free` solo si se pidieron. Ver [qa-and-scaling.md](./references/qa-and-scaling.md), [flow-and-assets.md](./references/flow-and-assets.md) y [thumbnails-and-seo.md](./references/thumbnails-and-seo.md).
