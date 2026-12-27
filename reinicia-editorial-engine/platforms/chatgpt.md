# Uso en ChatGPT (Custom GPT o ChatGPT Project)

Este adaptador no duplica reglas editoriales: apunta estrictamente al núcleo compartido en `SKILL.md`, `instructions/`, `knowledge/`, `rubrics/` y `schemas/`.

## Archivos a subir como Knowledge
1. `SKILL.md`
2. `knowledge/brand_core.json`
3. `knowledge/f13_catalogs.json`
4. `knowledge/hook_formulas_21.json`
5. `instructions/core_workflow.md`
6. `instructions/longform_architecture.md`
7. `instructions/quality_and_style.md`
8. `workflows/single_shot_longform.md`
9. `workflows/chunked_continuity_mode.md`
10. `rubrics/editorial_rubric_100.json`
11. `schemas/editorial_package.v1.schema.json`

## Configuración recomendada
- **Instrucciones del Custom GPT / Project:** pegar exactamente el contenido de `platforms/chatgpt_instructions.txt`.
- **Capacidades:** Web Search activado (si está disponible en tu plan) para investigar tendencias y preguntas reales; Code Interpreter opcional para contar palabras/calcular `narration_sha256`.
- **Honestidad de herramientas:** si Web Search o Python no están habilitados en la sesión, el asistente debe declararlo en `metadata.tool_capabilities` y registrar en `sources.unverified_or_pending` todo dato no verificado.

## Validación local posterior
Copia el JSON final generado por ChatGPT a un archivo local (por ejemplo `episodio.json`) y ejecuta:
```bash
python reinicia-editorial-engine/validators/validate_editorial_package.py episodio.json
```
