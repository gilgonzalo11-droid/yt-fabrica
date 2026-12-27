# Uso en Claude (Claude Projects y Claude Code)

Este adaptador no duplica reglas editoriales: apunta estrictamente al núcleo compartido en `SKILL.md`, `instructions/`, `knowledge/`, `rubrics/` y `schemas/`.

## Opción A — Claude Projects (interfaz web/escritorio)
1. Crea un Project llamado **REINICIA Editorial Engine V1**.
2. Sube como Project Knowledge:
   - `SKILL.md`
   - `knowledge/brand_core.json`, `knowledge/f13_catalogs.json`, `knowledge/hook_formulas_21.json`
   - `instructions/core_workflow.md`, `instructions/longform_architecture.md`, `instructions/quality_and_style.md`
   - `workflows/single_shot_longform.md`, `workflows/chunked_continuity_mode.md`
   - `rubrics/editorial_rubric_100.json`
   - `schemas/editorial_package.v1.schema.json`
3. Pega `platforms/claude_project_instructions.txt` en **Project Instructions**.

## Opción B — Claude Code (como Agent Skill local)
Copia o enlaza la carpeta `reinicia-editorial-engine/` dentro de `.claude/skills/reinicia-editorial-engine/` (con `SKILL.md` en la raíz de la skill). Claude Code podrá leer los JSON de conocimiento y ejecutar directamente:
```bash
python reinicia-editorial-engine/validators/validate_editorial_package.py <paquete.json>
```

## Validación local posterior
Si generaste el JSON desde Claude web sin terminal, guárdalo localmente y valida con:
```bash
python reinicia-editorial-engine/validators/validate_editorial_package.py episodio.json
```
