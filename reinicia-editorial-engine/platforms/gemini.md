# Uso en Gemini (Gems o chats reutilizables)

Este adaptador no duplica reglas editoriales: apunta estrictamente al núcleo compartido en `SKILL.md`, `instructions/`, `knowledge/`, `rubrics/` y `schemas/`.

## Configuración en Gemini Gem
1. Crea un Gem llamado **REINICIA Editorial Engine V1**.
2. En **Instrucciones**, pega exactamente el texto de `platforms/gemini_gem_instructions.txt`.
3. En **Archivos / Conocimiento**, adjunta:
   - `SKILL.md`
   - `knowledge/brand_core.json`
   - `knowledge/f13_catalogs.json`
   - `knowledge/hook_formulas_21.json`
   - `instructions/core_workflow.md`
   - `instructions/longform_architecture.md`
   - `instructions/quality_and_style.md`
   - `workflows/single_shot_longform.md`
   - `workflows/chunked_continuity_mode.md`
   - `rubrics/editorial_rubric_100.json`
   - `schemas/editorial_package.v1.schema.json`
   *(Nota: si tu interfaz de Gem limita a 10 archivos, fusiona los 3 archivos de `instructions/` en uno solo o prioriza `SKILL.md`, `knowledge/*`, `rubrics/*`, `schemas/*` y `instructions/core_workflow.md` + `workflows/chunked_continuity_mode.md` sin alterar su contenido).*

## Validación local posterior
Copia el JSON generado por Gemini a un archivo local y ejecuta:
```bash
python reinicia-editorial-engine/validators/validate_editorial_package.py episodio.json
```
