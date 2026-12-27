# Google Flow y Gestión de Assets Externos

## Ruta principal: Google Flow mediante Browser integrado
- Cuando la producción use Google Flow, operá directamente desde el **Browser integrado** sin instalar nuevas extensiones ni puentes:
  1. Reutilizá la sesión activa y las referencias canónicas ya cargadas en el proyecto de Flow (`EL_HOY`, `EL_AHORA`, `EL_MANANA`).
  2. Agrupá prompts por personaje o combinación de personajes, encolá generaciones en ráfaga cuando la interfaz lo permita y descargá por lotes.
  3. Paralelizá tareas independientes (animación, mezcla, storyboard, empaquetado) mientras Flow genera.
  4. Inspeccioná cada resultado antes de incorporarlo y nunca consumas créditos de video sin autorización expresa.
- **Combinación con código:** integrá las placas de Flow con cámara, capas animadas, iluminación, metáforas físicas, tipografía y subtítulos sincronizados.

## Opción heredada (solo si se requiere): puente `:5050` (`scripts/f13_tool.py`)
El puente `:5050` (`servidor_ia_flow.py`) es **opcional** (no obligatorio para operar Flow por Browser) y funciona sin iniciar `dashboard.py` (`:5055`), `opencode` (`:5056`) ni `remotion` (`:5058`):

1. **Iniciar puente aislado y comprobar extensión Chrome:**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-start --wait-extension 5
   .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-status
   ```
2. **Sondeo UI de solo lectura (0 generaciones, 0 clics en Submit):**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-probe --open-panel
   ```
   Verifica el botón real `flow-prompt-box button.settings-trigger-button` (evitando el botón `settings_2` de la grilla superior), lee el resumen actual del pill y comprueba controles de modo, relación de aspecto, conteo `x1` y selector de modelo.
3. **Planificación en lotes (máximo 23 prompts — NUNCA `>= 24`) y reutilización automática:**
   - Agrupa prompts independientes con configuración compatible en lotes de hasta **23 prompts** (`23 -> [23]`, `40 -> [23, 17]`, `60 -> [23, 23, 14]`).
   - Separa únicamente prompts con configuración incompatible (`asset_type`, `mode`, `model`, `aspect_ratio`, `outputs`, `quality`, `reference_images`) o dependencias secuenciales explícitas (`depends_on`).
   - Reutiliza automáticamente assets ya verificados en `flow_assets/`, `media/` o `flow_f13_checkpoints/` (usar `--no-reuse` solo si se desea regenerar explícitamente) y **nunca reenvía ciegamente** escenas con un lote pendiente de reconciliación (`noAutoRetry: true`).
   - Plan local en seco (sin enviar ni gastar):
     ```powershell
     .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-queue --episode <dir> --requests <json>
     ```
   - Despacho controlado (por defecto envía solo la primera oleada para validar antes de continuar; `--auto-start` levanta `:5050` si está detenido):
     ```powershell
     .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-queue --episode <dir> --requests <json> --auto-start --submit
     ```
4. **Recuperación, verificación e inspección visual:**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-results --episode <dir> --recover
   ```
   Recupera descargas verificadas por `F13REQ` + SHA-256 + dimensiones sin duplicar ni mezclar escenas. Inspeccioná siempre cada imagen con `read_file` antes de incorporarla al capítulo.
5. **Apagado limpio del puente standalone al terminar:**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/f13_tool.py flow-stop
   ```

## Verificación Real de Configuración e Identidad (`F13REQ`)
- La extensión reporta 5 estados explícitos por control: `VERIFIED`, `ALREADY_CORRECT`, `UNVERIFIED`, `FAILED`, `NOT_APPLICABLE`. Si un ajuste requerido falla o queda `UNVERIFIED`, **aborta antes de pulsar Submit** (cero confirmaciones falsas, cero gasto en configuración errónea).
- Si la UI ya está configurada igual a lo pedido, el atajo rápido por el pill `settings-trigger-button` marca `ALREADY_CORRECT` en milisegundos sin abrir el panel innecesariamente.
- Cada solicitud en `flow_f13_checkpoints/f13id-*.json` y `flow_assets/flow_queue.json` registra: `request_id`, `episode`, `scene`, `asset_type`, `model`, `requested_config`, `generation_status`, `downloaded_file` y `verification_status`.

## Identidad Visual Oficial de los 3 Personajes de REINICIA (`assets/references/index.json`)
- **Protagonista habitual:** **`EL_HOY`** — piel verde agua/turquesa (`#00F5D4`), acabado 3D estilizado, complexión atlética y postura decidida, shorts oscuros (`ref_03_20261116_025802_f8f968dc.webp`).
- **Personajes complementarios del trío 3D:**
  - **`EL_AHORA`** — piel amarillo cálido (`#FFD60A`), complexión delgada y expresión ansiosa/melancólica, shorts oscuros (`ref_01_20261116_025802_e5aa3b64.webp`).
  - **`EL_MANANA`** — piel violeta/púrpura vibrante (`#9D4EDD`), complexión musculosa y sonrisa confiada, shorts oscuros (`ref_02_20261116_025802_5c6c24c0.webp`).
- **Reglas obligatorias en Google Flow:**
  - En escenas de REINICIA con personajes del canal, especificar explícitamente `personaje_id` (`"EL_HOY"`, `"EL_AHORA"`, `"EL_MANANA"`, `"PLANO_CONJUNTO"` o arreglo `"personajes": [...]`) para que `f13_tool.py flow-queue`, `servidor_ia_flow.py` y `ai-bridge.js` adjunten automáticamente las hojas originales con nombre determinista SHA-256 (`el_hoy_<sha20>.jpg`, etc.).
  - En video con personaje usar modo `componentsToVideo` (o `imageToVideo`), nunca degradarlo a `imageToImage` ni generar humanos genéricos en lugar del personaje oficial.
  - Usar `personaje_id: "NONE"` solo en planos de entorno/objetos sin personajes (adjunta `0` referencias; nunca sustituye un rol desconocido por otro personaje).

## Bloqueos y Contingencia
- **Nunca evadir CAPTCHAs, límites de cuota ni autenticación.**
- Si `:5050` o la extensión Chrome no responden, o Flow presenta bloqueo/cuota agotada, registrá el estado, conservá `flow_assets/flow_queue.json` e informá el bloqueo. Mantené el modo solicitado y aplicá las alternativas ya autorizadas cuando el alcance lo permita.
- No duplicar archivos pesados entre capítulos: reutilizar desde `<episodio>/flow_assets/` o `<episodio>/media/` (los archivos enlazados por hardlink mediante `scaffold-chapter` son de **solo lectura**; si un capítulo necesita editar un asset, crear primero una copia independiente).
