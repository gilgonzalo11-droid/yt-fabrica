# Instalación como Agent Skill Nativa (`reinicia-editorial-engine`)

`reinicia-editorial-engine` cumple con el estándar abierto **Agent Skills (`agentskills.io`)**:
- `name: reinicia-editorial-engine` (coincide exactamente con la carpeta raíz).
- `description` define la activación automática cuando el usuario solicita ideas, investigación, guiones, hooks o planificación editorial para REINICIA (8–20 minutos, salida `reinicia_editorial_package.v1`).
- Carga progresiva: el modelo lee primero solo `name` y `description` (~100 tokens) y carga bajo demanda `instructions/`, `workflows/`, `knowledge/`, `rubrics/` y `schemas/`.

---

## 1. Claude (Web / Desktop / Claude Code)
- **Paquete ZIP instalable:** `dist/reinicia-editorial-engine-claude.zip`
- **Instalación en Claude Web / Desktop:**
  1. Ir a **Settings / Customize → Skills → Add / Upload a Skill**.
  2. Seleccionar `reinicia-editorial-engine/dist/reinicia-editorial-engine-claude.zip`.
  3. Una vez instalada, queda persistente: en cualquier chat nuevo basta pedir un guion de 8–20 min para REINICIA.
- **Instalación en Claude Code (CLI/IDE):** copiar `dist/gemini-skill/reinicia-editorial-engine/` a `~/.claude/skills/reinicia-editorial-engine/` (o `.claude/skills/reinicia-editorial-engine/`).
- **Limitaciones reales:** en cuentas web sin ejecución de código habilitada, Claude no puede ejecutar `validators/validate_editorial_package.py` ni calcular SHA-256 en Python; debe dejar `"narration_sha256": "PENDING_LOCAL_HASH"` para que Fábrica 13 lo calcule localmente al importar.

## 2. Gemini Skills (Gemini CLI / Antigravity / entornos compatibles con `SKILL.md`)
- **Carpeta instalable:** `dist/gemini-skill/reinicia-editorial-engine/`
- **Instalación en Gemini CLI / Agent Skills:** copiar la carpeta `reinicia-editorial-engine/` dentro del directorio de skills de usuario o workspace (por ejemplo `~/.gemini/skills/reinicia-editorial-engine/` o `.agents/skills/reinicia-editorial-engine/`).
- **Limitaciones reales:** la app web estándar de Gemini para consumidores (Gems) **no** instala paquetes `.zip` de Agent Skills nativas con carga progresiva de subcarpetas. Si usás Gemini exclusivamente en la web sin Gemini CLI, usá la alternativa explícita de `portable/` (solo para cuentas incompatibles).

## 3. ChatGPT Skills
- **Paquete compatible:** `dist/reinicia-editorial-engine-chatgpt.zip`
- **Instalación cuando la cuenta/workspace habilita Skills nativas:**
  1. Ir a **Profile → Skills → New skill → Upload from your computer**.
  2. Subir `reinicia-editorial-engine/dist/reinicia-editorial-engine-chatgpt.zip`.
  3. Queda persistente y se activa automáticamente ante pedidos editoriales de REINICIA (o invocando `@reinicia-editorial-engine`).
- **Limitaciones reales:** la pestaña nativa de **Skills** depende del despliegue/plan de ChatGPT de la cuenta. Si tu cuenta aún no tiene Skills nativas habilitadas, usá la alternativa explícita de **ChatGPT Projects / Custom GPT** con los 2 archivos de `portable/`. Si Code Interpreter o Web Search no están activos en el chat, no inventará métricas ni hashes (`"narration_sha256": "PENDING_LOCAL_HASH"`).

---

## Uso diario en cualquier chat nuevo (sin volver a pegar instrucciones)
> *"Creá un guion completo de REINICIA de 9.5 minutos con Edge TTS sobre [TU TEMA] usando reinicia-editorial-engine y exportá el JSON `reinicia_editorial_package.v1`."*
