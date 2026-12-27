# Claude — Procedimiento exacto e instrucción diaria (REINICIA V1)

## Archivos a subir (solo 2 archivos)
1. `reinicia-editorial-engine/portable/REINICIA_EDITORIAL_KNOWLEDGE_V1.md`
2. `reinicia-editorial-engine/knowledge/f13_catalogs.json`

## Configuración única (Claude Project)
1. Creá un **Project** llamado `REINICIA Editorial V1`.
2. Subí únicamente los 2 archivos indicados arriba en **Project Knowledge**.
3. Pegá `reinicia-editorial-engine/platforms/claude_project_instructions.txt` en **Project Instructions**.
4. Si trabajás un guion de 14–20 minutos en bloques, usá el modo por tramos manteniendo `continuity_ledger` entre mensajes.

## Instrucción diaria breve (copiar y pegar en cada episodio)
```text
Tema: [ESCRIBÍ EL TEMA AQUÍ]
Duración objetivo: [9.5] minutos | Voz: [edge-tts (148 WPM) o kokoro-local (127 WPM)] | Estilo: [08_hybrid_signature]
Seguí REINICIA Editorial Engine V1. Generá el guion legible y el JSON completo `reinicia_editorial_package.v1` en bloque ```json, con conteo real dentro de 0.80x–1.30x y evaluación >= 90/100. Si no ejecutaste Python, usá `"narration_sha256": "PENDING_LOCAL_HASH"`.
```
