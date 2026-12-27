# REINICIA Editorial Engine — Super-Skill Portable V1

Super-skill editorial independiente para producir paquetes completos de episodios largos de YouTube (**8–20 minutos**) para **REINICIA**, exportables en formato JSON versionado (`reinicia_editorial_package.v1`) compatible con **Fábrica 13** y utilizables desde **ChatGPT**, **Claude**, **Gemini** o **OpenCode Brain**.

> **Estado de integración productiva:** V1 es un paquete portable independiente + validador local. **No modifica** el pipeline productivo actual ni altera expedientes existentes (`A180`, pilotos o fábrica clásica).

## Estructura

- `SKILL.md` — Definición principal de la Agent Skill.
- `instructions/` — Núcleo metodológico compartido (`core_workflow.md`, `longform_architecture.md`, `quality_and_style.md`).
- `knowledge/` — `brand_core.json` (Trío canónico), `f13_catalogs.json` (79 componentes, 8 estilos, 129 archivos SFX en disco / 115 entradas de librería, 11 pistas `music_acts`, 6 `bg_loops`, WPM calibrados) y `hook_formulas_21.json`.
- `rubrics/` — `editorial_rubric_100.json` (rúbrica 100 pts integrada con pesos F13 y veto de defectos críticos).
- `schemas/` — `editorial_package.v1.schema.json`.
- `validators/` — `validate_editorial_package.py` (Python 3 estándar, cero dependencias).
- `workflows/` — Ejecución en 1 petición (`single_shot_longform.md`) o por bloques (`chunked_continuity_mode.md`).
- `platforms/` — Adaptaciones para ChatGPT, Claude y Gemini compartiendo el mismo núcleo.
- `references/` — Mapa de correspondencia 1:1 con F13 (`f13_contract_mapping.md`) y atribuciones MIT (`upstream_repos_attribution.md`).
- `examples/` — Paquete completo de ejemplo (`8.5 min`, `sample_editorial_package.v1.json` + `sample_script_readable.md`).
- `tests/` — Suite focalizada (`test_editorial_engine.py`).

## Capacidades según entorno

| Entorno | Investigación web / repos | Validador Python local | Exportación JSON F13 |
| --- | --- | --- | --- |
| ChatGPT / Claude / Gemini (chat puro) | Solo si el chat tiene navegación activa; si no, debe declararlo | No (usar guía + copiar JSON y validar local) | Sí |
| Claude Code / Codex / OpenCode Brain | Según permisos del entorno | Sí (`python validators/validate_editorial_package.py`) | Sí |

## Validación rápida local

```bash
python reinicia-editorial-engine/validators/validate_editorial_package.py reinicia-editorial-engine/examples/sample_editorial_package.v1.json
```
