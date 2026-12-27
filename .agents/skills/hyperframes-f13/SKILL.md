---
name: hyperframes-f13
description: Invariantes técnicos locales y gratuitos de HyperFrames 0.9.104 (Apache-2.0) en Fábrica 13 para composición determinista, linting, snapshots y renderizado sin servicios pagos.
---

# HyperFrames F13 — Invariantes Técnicos Locales (0 USD · Apache-2.0)

Complementa `hyperframes` / `hyperframes-cli` / `reinicia-longform-producer` con los requisitos específicos del entorno Windows de Fábrica 13 (sin imponer plantillas visuales ni tarjetas):

1. **Subtítulos seguros (prohibido `.clip` en `#sub-layer`):** `#sub-layer` va en capa independiente (`position: absolute; inset: 0; display: flex; justify-content: flex-end; align-items: center; padding: 0 120px 58px; z-index: 60; pointer-events: none;`) ya provista por `scaffold-chapter` / `f13_base.css`.
2. **Determinismo offline:** el contenedor raíz declara `data-composition-id="main"`, `data-width="1920"`, `data-height="1080"`, `data-fps="30"`; prohibido `Math.random()`, `Date.now()`, `fetch()` o CDNs externos (`gsap.min.js` y `@fontsource/*` se enlazan localmente).
3. **Render local:** ejecutar directamente la CLI instalada con los binarios locales. Si los binarios no arrancan juntos en Windows, el shim existente de hyperframes_backend.py sigue disponible mediante render-chapter. Remotion también puede usarse directamente si encaja en la composición.
4. **Funciones excluidas:** `hyperframes publish`, telemetría externa y servicios cloud pagos de HyperFrames permanecen deshabilitados. (Para voz local existe `kokoro-local` vía `scripts/f13_tool.py voice`, independiente de HyperFrames.)

## Invocación nativa desde la raíz

Configurar el entorno en la misma sesión que llama a Bun. Ejecutar `render-preflight --duration <seg>` desde la raíz. En `render-chapter`, `--browser-gpu auto|hardware|software` elige el modo; la CLI nativa admite `--browser-gpu` o `--no-browser-gpu` para forzarlo. Reservar cuatro workers para 2D cuando una muestra local los justifique. El proyecto contiene index.html y sus fuentes locales. Usar rutas absolutas de proyecto y salida y crear el directorio de salida si hace falta.

```powershell
$env:HYPERFRAMES_FFMPEG_PATH = & .\.venv\Scripts\python.exe -B -c 'from media_tools import ffmpeg_executable; print(ffmpeg_executable())'
$env:HYPERFRAMES_FFPROBE_PATH = (Resolve-Path .\node_modules\@remotion\compositor-win32-x64-msvc\ffprobe.exe).Path
$env:HYPERFRAMES_BROWSER_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$env:HYPERFRAMES_NO_TELEMETRY = '1'
$env:HYPERFRAMES_TELEMETRY_DISABLED = '1'
$env:DO_NOT_TRACK = '1'
$env:HYPERFRAMES_NO_UPDATE_CHECK = '1'
$env:HYPERFRAMES_NO_AUTO_INSTALL = '1'
$env:HYPERFRAMES_SKIP_SKILLS = '1'
$env:HYPERFRAMES_CACHE_DIR = Join-Path $PWD 'work/hyperframes_cache'
if ($env:F13_RENDER_TEMP_DIR) { $env:TEMP = $env:TMP = $env:TMPDIR = $env:F13_RENDER_TEMP_DIR }
$framesCache = 'off' # Usar una carpeta local con espacio si se reutilizan videos de entrada.
bun .\node_modules\hyperframes\dist\cli.js render "$projectDir" -o "$outputMp4" -f 30 -q standard --crf=22 --workers=2 --frames-cache-dir="$framesCache"
```
