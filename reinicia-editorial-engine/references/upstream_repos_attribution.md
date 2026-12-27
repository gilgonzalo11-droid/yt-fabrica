# Atribuciones y Repositorios de Referencia (MIT)

1. **`mvanhorn/last30days-skill`**
   - Licencia: **MIT License** (Copyright © 2026 Matt Van Horn).
   - Metodología reutilizada en instrucciones portables: investigación multi-fuente orientada a recencia, detección de preguntas reales de audiencia y reporte honesto de fuentes faltantes/caídas.
   - Requisito si se ejecuta código original de `last30days`: requiere Python/Node y acceso web o claves de API opcionales; en chats sin navegación/bash, **no se simula ejecución**.

2. **`Jakeschincariol/youtube-agent-skill`**
   - Licencia: **MIT License** (Copyright © 2026 Jake Schincariol).
   - Metodología reutilizada en instrucciones y rúbricas portables:
     - **21 fórmulas de hooks** y 5 reglas de apertura (`skills/yt-script/hooks.json`).
     - **Pareja inseparable Título + Miniatura** (`skills/yt-package/SKILL.md`: sin duplicar texto, límites de caracteres `100` / `45`).
     - **Outliers por múltiplo sobre mediana del canal** (`skills/yt-viral`) y **lectura de caídas de retención** (`skills/yt-retention`).
   - Herramientas Python originales de `youtube-agent-skill` (`hookscore.py`, `title.py`, etc.) requieren entorno Python local; las reglas editoriales derivadas funcionan en cualquier chat.
