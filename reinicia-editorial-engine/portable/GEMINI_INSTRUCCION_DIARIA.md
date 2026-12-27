# Gemini — Procedimiento exacto e instrucción diaria (REINICIA V1)

## Archivos a subir (solo 2 archivos — respeta el límite de Gems)
1. `reinicia-editorial-engine/portable/REINICIA_EDITORIAL_KNOWLEDGE_V1.md`
2. `reinicia-editorial-engine/knowledge/f13_catalogs.json`

## Configuración única (Gemini Gem)
1. Creá un **Gem** llamado `REINICIA Editorial V1`.
2. Adjuntá únicamente los 2 archivos indicados arriba (evita superar el límite de adjuntos de Gemini).
3. Pegá `reinicia-editorial-engine/platforms/gemini_gem_instructions.txt` en **Instrucciones**.

## Instrucción diaria breve (copiar y pegar en cada episodio)
```text
Tema: [ESCRIBÍ EL TEMA AQUÍ]
Duración objetivo: [9.5] minutos | Voz: [edge-tts (148 WPM) o kokoro-local (127 WPM)] | Estilo: [08_hybrid_signature]
Usá REINICIA Editorial Engine V1 de los archivos adjuntos. Devolvé el guion legible y el JSON completo `reinicia_editorial_package.v1` en un bloque ```json. No inventes fuentes ni hashes: si no tenés Python, poné `"narration_sha256": "PENDING_LOCAL_HASH"` y declaralo en `tool_capabilities`.
```
