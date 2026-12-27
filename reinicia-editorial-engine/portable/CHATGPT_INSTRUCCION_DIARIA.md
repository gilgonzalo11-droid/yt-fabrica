# ChatGPT — Procedimiento exacto e instrucción diaria (REINICIA V1)

## Archivos a subir (solo 2 archivos)
1. `reinicia-editorial-engine/portable/REINICIA_EDITORIAL_KNOWLEDGE_V1.md`
2. `reinicia-editorial-engine/knowledge/f13_catalogs.json`

## Configuración única (Custom GPT o ChatGPT Project)
1. Creá un **Project** o **Custom GPT** llamado `REINICIA Editorial V1`.
2. Subí únicamente los 2 archivos indicados arriba.
3. Pegá `reinicia-editorial-engine/platforms/chatgpt_instructions.txt` en las instrucciones del proyecto/GPT.
4. No necesitás calcular `narration_sha256` manualmente: si dejás `"narration_sha256": "PENDING_LOCAL_HASH"`, Fábrica 13 lo calcula automáticamente en Python al importar.

## Instrucción diaria breve (copiar y pegar en cada episodio)
```text
Tema: [ESCRIBÍ EL TEMA AQUÍ]
Duración objetivo: [9.5] minutos | Voz: [edge-tts (148 WPM) o kokoro-local (127 WPM)] | Estilo: [08_hybrid_signature]
Aplicá REINICIA Editorial Engine V1. Entregá primero el guion legible y luego el JSON completo `reinicia_editorial_package.v1` dentro de un bloque ```json. Si no tenés búsqueda web o Python activos, declaralo en `tool_capabilities` y usá `"narration_sha256": "PENDING_LOCAL_HASH"`.
```
