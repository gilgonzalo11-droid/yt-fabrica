# Paso A2.1 — Auditoría Completa de Seguridad de Reinicia Studio

> [!IMPORTANT]
> **Modo de trabajo estrictamente respetado:** Auditoría exhaustiva en **solo lectura** sobre `C:\Users\Usuario\yt-fabrica` y la extensión externa integrada en `C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension`. **No se modificó ningún archivo existente, no se instalaron dependencias, no se tocaron backups (`20261123_baseline` ni `20261123_restore_test`), no se usó Git, no se modificaron variables de entorno y no se iniciaron ni detuvieron servicios.** Este informe únicamente documenta hallazgos verificados y propone soluciones técnicas para fases posteriores previa autorización.

- **Fecha de auditoría:** `2026-11-23`
- **Alcance auditado:** `dashboard.py` (88 rutas + SPA JS), `opencode_host.mjs`, `opencode_integration.py`, `server.js`, `voicestudio_panel.js`, `flow_integration.py`, `veo-automation-extension/` (`manifest.json`, `servidor_ia_flow.py`, `assets/ai-bridge.js`, `assets/ai-autopilot.js`), `bridge_extension.py`, `servidor.py`, `youtube_oauth.py`, `voz_engine.py`, `voces.py`, `reference_assets.py`, `motion_engine.py`, `seo_packaging.py`, `supervisor_orquestador.py` y escaneo de patrones sensibles en logs de `work/`.

---

## 1. Resumen Ejecutivo y Matriz de Severidad

| Severidad | Cantidad | IDs de Hallazgos |
| :--- | :---: | :--- |
| **CRÍTICO** | **4** | `SEC-01`, `SEC-02`, `SEC-03`, `SEC-04` |
| **ALTO** | **5** | `SEC-05`, `SEC-06`, `SEC-07`, `SEC-08`, `SEC-09` |
| **MEDIO** | **5** | `SEC-10`, `SEC-11`, `SEC-12`, `SEC-13`, `SEC-14` |
| **BAJO** | **3** | `SEC-15`, `SEC-16`, `SEC-17` |
| **Total** | **17** | **0 soluciones aplicadas aún (pendiente autorización A2.2)** |

### Controles positivos ya presentes (que deben preservarse intactos)
1. **Aislamiento de red local (`127.0.0.1`):** todos los servidores (`:5055`, `:5056`, `:5058`, `:5050`, `:8787`) enlazan exclusivamente a `127.0.0.1`, nunca a `0.0.0.0`.
2. **Defensa contra Path Traversal en `dashboard.py`:** `validar_carpeta_proyecto()` ([dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L347-L356)), `api_project_delete()` ([L2737-L2744](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2737-L2744)), `api_project_scene()` ([L2613-L2619](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2613-L2619)) y `api_seo_thumbnail_file()` ([L2624-L2630](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2624-L2630)) utilizan `os.path.realpath` + `os.path.commonpath` + `os.path.basename`.
3. **Subida segura de referencias del Trío:** [reference_assets.py](file:///C:/Users/Usuario/yt-fabrica/reference_assets.py#L55-L100) aplica límite `15 MB`, `Image.verify()`, whitelist `PNG/JPEG/WEBP`, rango `64–10000 px`, nombre UUID y apertura exclusiva `"xb"`.
4. **Invariante de seguridad YouTube OAuth:** [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L1-L5) utiliza PKCE + `state` y restringe todas las subidas API a `private` o `unlisted` (nunca `public`).
5. **Sin `shell=True` ni `eval`/`exec`:** los subprocesos en Python y Node/Bun invocan listas de argumentos explícitas (baja exposición a *command injection* clásica).
6. **Logs actuales sin fugas detectadas:** escaneo de patrones (`AIza...`, `GOCSPX-...`, `sk-...`, `ya29.`, `1//`, `Bearer `, `?key=`) sobre todos los archivos de `work/` (excluyendo `youtube_oauth_token.json`) arrojó **`0` coincidencias activas** al día de hoy.

---

## 2. Mapa Verificado de Comunicaciones y Orígenes Reales (Prerrequisito para CORS/Auth)

> [!CAUTION]
> **Por qué NO se debe aplicar un cambio ciego de CORS:** la inspección directa de `veo-automation-extension` reveló que la extensión Chrome no solo habla con `:5050`, sino también **directamente con `:5056` (`opencode_host.mjs`)** desde `assets/ai-autopilot.js`. Bloquear `chrome-extension://` o exigir cookies del dashboard en `:5056` rompería Google Flow.

```mermaid
flowchart LR
    CHROME_SPA["Navegador Usuario<br/>Origin: http://127.0.0.1:5055 o http://localhost:5055"]
    CHROME_EXT["Extensión Chrome MV3 (Veo Automation v2.0.2)<br/>Origin: chrome-extension://&lt;EXT_ID&gt;<br/>(Content scripts en flow.google.com / labs.google)"]
    DASH["dashboard.py (:5055)<br/>88 rutas Flask + SPA"]
    BRAIN["opencode_host.mjs (:5056)<br/>Bun + @opencode/sdk + SQLite"]
    FLOW["servidor_ia_flow.py (:5050)<br/>Puente Python de la extensión"]
    REMSRV["server.js (:5058)<br/>Panel Remotion/VoiceStudio"]
    SUP["supervisor_orquestador.py<br/>Cliente Python sin Origin"]
    VS["VoiceStudio (:3900)<br/>TTS / Whisper local"]
    REMST["Remotion Studio (:3000)"]

    CHROME_SPA -- "fetch() 70 llamadas (mismo origen)" --> DASH
    CHROME_SPA -- "abre pestaña / iframe" --> REMST
    CHROME_SPA -- "panel opcional" --> REMSRV
    CHROME_EXT -- "ai-bridge.js + ai-autopilot.js (Origin: chrome-extension://)" --> FLOW
    CHROME_EXT -- "ai-autopilot.js (Origin: chrome-extension://)" --> BRAIN
    FLOW -- "urllib sin Origin -> /api/pending-scenes" --> DASH
    FLOW -- "urllib sin Origin -> /generate" --> BRAIN
    DASH -- "requests sin Origin" --> BRAIN
    DASH -- "requests sin Origin" --> FLOW
    DASH -- "requests sin Origin" --> REMSRV
    SUP -- "requests sin Origin -> /api/ping, /api/status, POST" --> DASH
    SUP -- "requests sin Origin" --> REMSRV
    REMSRV -- "fetch sin Origin" --> VS
```

### Matriz de orígenes estrictamente necesarios por servicio
| Servicio / Puerto | Llamadores reales desde navegador (`Origin` presente) | Llamadores servidor-a-servidor (sin `Origin`) |
| :--- | :--- | :--- |
| **`dashboard.py` (`:5055`)** | `http://127.0.0.1:5055`, `http://localhost:5055` *(y opcional `chrome-extension://<EXT_ID>` si la extensión llama directo a `/api/upload-scene` o `/api/contexto-sistema`)* | `supervisor_orquestador.py`, `servidor_ia_flow.py` (`:5050`) |
| **`opencode_host.mjs` (`:5056`)** | `http://127.0.0.1:5055`, `http://localhost:5055`, **`chrome-extension://<EXT_ID>`** (`ai-autopilot.js`) | `opencode_integration.py` (desde `dashboard.py`/`fabrica.py`/`ai_director.py`), `servidor_ia_flow.py` |
| **`server.js` (`:5058`)** | `http://127.0.0.1:5058`, `http://localhost:5058`, `http://127.0.0.1:5055`, `http://localhost:5055` | `dashboard.py`, `supervisor_orquestador.py`, scripts CLI |
| **`servidor_ia_flow.py` (`:5050`)** | **`chrome-extension://<EXT_ID>`** (`ai-bridge.js`, `ai-autopilot.js`) y validar si `content.js` emite `https://flow.google.com` / `https://labs.google` | `flow_integration.py` (desde `dashboard.py` / `fabrica.py`) |
| **`bridge_extension.py` / `servidor.py` (`:8787`)** | **Legados / redundantes** (no requeridos por el flujo actual si corre `dashboard.py`; verificar uso antes de retirar) | Ninguno en el flujo V6 principal |

---

## 3. Hallazgos Detallados (Clasificados por Severidad)

### HALLAZGOS CRÍTICOS

---

#### `SEC-01` — XSS Reflejado en 1 Clic en el Callback OAuth de YouTube en el Origen del Dashboard (`:5055`)
- **Archivo y línea:** [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L295-L324), [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L373-L383), [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L1089-L1099).
- **Evidencia real:**
  ```python
  # dashboard.py L1089-L1099
  ok_cb, html_body = youtube_oauth.complete_oauth_callback(
      code=request.args.get("code", ""),
      state=request.args.get("state", ""),
      error=request.args.get("error", ""),
  )
  return html_body, (200 if ok_cb else 400), {"Content-Type": "text/html; charset=utf-8"}

  # youtube_oauth.py L310, L320-L324
  f"</head><body><div class='card'><h2>{title}</h2><p>{detail}</p></div>{script}</body></html>"
  ...
  if error:
      msg = f"Google OAuth cancelado/rechazado: {error}"
      return False, _render_callback_page(False, "Autorización cancelada", f"{msg}. ...")
  ```
  Ni `error` (parámetro GET sin validar), ni `ch_label` (L376, nombre del canal), ni `msg` (L383, texto de excepción) pasan por `html.escape()`.
- **Riesgo:** cualquier enlace externo tipo `http://127.0.0.1:5055/callback?error=<img src=x onerror=...>` ejecuta JavaScript arbitrario en el origen confiable `http://127.0.0.1:5055` con acceso total a las 88 rutas del dashboard (borrar proyectos, sobrescribir `.env`, subir borradores a YouTube, abrir carpetas o lanzar subprocesos).
- **Probabilidad:** Media · **Impacto:** Crítico · **Severidad:** **CRÍTICO**.
- **Funcionalidades afectadas:** flujo OAuth de YouTube (`/callback`) y todo el Dashboard `:5055` por compartir origen.
- **Dependencias entre componentes:** `dashboard.py` -> `youtube_oauth.py` -> ventana `window.opener` del SPA.
- **Solución técnica recomendada:** aplicar `html.escape(str(...), quote=True)` a `title` y `detail` dentro de `_render_callback_page()` (evitando HTML crudo en `detail`, o escapando explícitamente `error`, `ch_label` y `msg`), añadir cabecera `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'` (o nonce) y restringir `postMessage` al origen exacto `http://127.0.0.1:5055` / `http://localhost:5055` en lugar de `'*'` (L298).
- **Pruebas requeridas:** (1) `GET /callback?error=<script>alert(1)</script>` debe devolver `&lt;script&gt;` escapado y nunca ejecutar JS; (2) completar flujo OAuth real y confirmar que `window.opener` sigue recibiendo `reinicia_yt_oauth` correctamente.
- **Prioridad de implementación:** **P0 (Inmediata)**.

---

#### `SEC-02` — CORS Comodín (`*`) sin Protección CSRF ni Validación de `Origin` en los 5 Servicios Locales
- **Archivo y línea:**
  - [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L358-L363) (`:5055`, 88 rutas incluyendo `/api/project/delete` L2731, `/api/save-api` L988, `/api/open-folder` L2712, `/api/youtube/upload-draft` L1338, `/api/run-action` L2822).
  - [opencode_host.mjs](file:///C:/Users/Usuario/yt-fabrica/opencode_host.mjs#L997-L999) (`:5056`, incluyendo `POST /shutdown` L1036, `POST /generate` L1085, `POST /chat/reset` L1069, `GET /chat` L1061).
  - [server.js](file:///C:/Users/Usuario/yt-fabrica/server.js#L18-L22) (`:5058`, incluyendo `POST /cleanup` L395, `POST /file` L345, `POST /api/pipeline/run` L302, `POST /api/voicestudio/open` L265).
  - [servidor_ia_flow.py](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/servidor_ia_flow.py#L486-L488) (`:5050`).
  - [bridge_extension.py](file:///C:/Users/Usuario/yt-fabrica/bridge_extension.py#L14-L18) y [servidor.py](file:///C:/Users/Usuario/yt-fabrica/servidor.py#L10) (`:8787`).
- **Evidencia real:**
  ```python
  # dashboard.py L358-L363
  @app.after_request
  def cors(r):
      r.headers["Access-Control-Allow-Origin"] = "*"
      r.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization,X-Extension-Key"
      r.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
      return r
  ```
  ```js
  // opencode_host.mjs L997 & L1036
  "Access-Control-Allow-Origin": "*"
  if (req.method === "POST" && url.pathname === "/shutdown") { setTimeout(() => shutdown(), 30); ... }
  ```
- **Riesgo:** cualquier página web maliciosa abierta en el navegador del usuario puede: (1) leer datos privados de `/api/status`, `/api/memoria`, `/api/contexto-sistema` y `/chat` en `:5056`; (2) borrar proyectos en `videos/`, sobrescribir `.env`, apagar OpenCode (`POST :5056/shutdown`), quemar cuota de Gemini/OpenAI (`POST :5056/generate`), lanzar renders o borrar recursos en `:5058`.
- **Probabilidad:** Alta (si el usuario navega con los servicios abiertos) · **Impacto:** Crítico · **Severidad:** **CRÍTICO**.
- **Funcionalidades afectadas:** Dashboard, OpenCode Brain, Remotion server `:5058`, puente Flow `:5050` y extensión Chrome.
- **Dependencias entre componentes:** ver Matriz de Orígenes de la Sección 2 (`dashboard.py`, `opencode_host.mjs`, `server.js`, `supervisor_orquestador.py`, `flow_integration.py` y `veo-automation-extension`).
- **Solución técnica recomendada:**
  1. Reemplazar `*` por un validador estricto de `Origin` (whitelist por servicio: `http://127.0.0.1:<puerto>`, `http://localhost:<puerto>`, y únicamente en `:5050` / `:5056` / rutas puente de `:5055` el origen `chrome-extension://<ID_CONFIGURADO>` configurable en `config.json`). Responder `Vary: Origin` y omitir `Access-Control-Allow-Origin` para orígenes no autorizados.
  2. Agregar validación en `before_request` (y equivalente en Bun/Node): si llega una petición `POST`/`DELETE`/`PUT` con cabecera `Origin` o `Sec-Fetch-Site: cross-site` que **no** esté en la whitelist -> rechazar `403 Forbidden`.
  3. Implementar **token CSRF local efímero (`X-Studio-Token`)** generado por `dashboard.py` al arrancar, inyectado en el HTML de `/` y envuelto en un helper global `studioFetch()` para las 70 llamadas `fetch()` del SPA; compartir acceso para `supervisor_orquestador.py` y `servidor_ia_flow.py` mediante archivo local con permisos de usuario o cabecera `X-Extension-Key` validada.
- **Pruebas requeridas:** (1) `curl -H "Origin: https://evil.example" -X POST http://127.0.0.1:5055/api/project/delete` -> `403` y sin `ACAO`; (2) `POST :5056/shutdown` desde origen externo -> `403`; (3) prueba completa de Dashboard + botón Conectar Flow + `ai-autopilot.js` + `supervisor_orquestador.py` funcionando sin errores CORS.
- **Prioridad de implementación:** **P0 (Inmediata)**.

---

#### `SEC-03` — Destrucción de Carpetas Reservadas (`sfx`, `bg_loops`, `music_acts`) y Escritura Ilimitada en `server.js` (`:5058`)
- **Archivo y línea:** [server.js](file:///C:/Users/Usuario/yt-fabrica/server.js#L44-L64), [server.js](file:///C:/Users/Usuario/yt-fabrica/server.js#L345-L412).
- **Evidencia real:**
  ```js
  // server.js L44-L48, L395-L406
  function safeSegment(raw) {
    const cleaned = path.basename(String(raw || "").trim());
    if (!cleaned || cleaned === "." || cleaned === "..") return "";
    return cleaned.replace(/[<>:"/\\|?*\x00-\x1f]/g, "_");
  }
  ...
  if (req.method === "POST" && pathname === "/cleanup") {
    const safeJob = safeSegment(parsedUrl.searchParams.get("job") || body.job);
    const jobDir = path.join(PUBLIC_ROOT, safeJob);
    fs.rmSync(jobDir, { recursive: true, force: true });
  ```
  ```js
  // server.js L361-L391 (/file sin límite de tamaño ni filtro de carpeta reservada ni extensión)
  const destPath = path.join(jobDir, safeName);
  const outStream = fs.createWriteStream(destPath);
  req.pipe(outStream);
  ```
- **Riesgo:**
  1. `POST http://127.0.0.1:5058/cleanup?job=sfx` (o `job=bg_loops` o `job=music_acts`) **borra recursivamente los recursos permanentes de `remotion/public/`**.
  2. `POST /file?job=bg_loops&name=bg_focus.mp4` sobrescribe assets permanentes o puede escribir gigabytes sin límite llenando los `14.70 GB` libres de `C:\`.
  3. `readJsonBody(req)` (L50–64) acumula chunks en memoria sin cota (DoS de RAM).
- **Probabilidad:** Media (por error operativo o CSRF) · **Impacto:** Crítico (pérdida de assets de Remotion / llenado de disco) · **Severidad:** **CRÍTICO**.
- **Funcionalidades afectadas:** Remotion `remotion/public/` (SFX, loops de fondo, música de 3 actos), `server.js` (`:5058`) y disponibilidad del disco `C:\`.
- **Dependencias entre componentes:** `server.js` -> `remotion/public/`, usado por el panel `:5058` y flujos de `AGENTS.md`.
- **Solución técnica recomendada:**
  1. En `/cleanup` y `/file`, exigir `RESERVED_PUBLIC_DIRS = new Set(["sfx", "bg_loops", "music_acts"])` bloqueados explícitamente **y** exigir que `safeJob` coincida con `/^(?:job|studio|tmp)_[A-Za-z0-9_-]{2,48}$/` (o verificar `path.resolve(jobDir)` dentro de `PUBLIC_ROOT` y nunca en la lista reservada).
  2. En `/file`, imponer cuota máxima de stream (ej. `150 MB` por archivo) + chequeo de espacio libre en disco + lista blanca de extensiones media (`.png`, `.jpg`, `.jpeg`, `.webp`, `.mp4`, `.webm`, `.mp3`, `.wav`, `.json`).
  3. En `readJsonBody(req)`, cortar con `413 Payload Too Large` al superar `2 MB`.
- **Pruebas requeridas:** (1) `POST /cleanup?job=sfx`, `job=bg_loops`, `job=music_acts`, `job=..` -> todos `400/403` y carpetas intactas; (2) `POST /cleanup?job=job_test_01` -> `200` limpia solo `job_test_01`; (3) `POST /file` con archivo `.exe` o `> 150 MB` -> rechazado `400/413`.
- **Prioridad de implementación:** **P0 (Inmediata)**.

---

#### `SEC-04` — Escritura Arbitraria de Archivos (Path Traversal) en `bridge_extension.py` y en `servidor_ia_flow.py` (`:5050`) + SSRF en `:5050`
- **Archivo y línea:**
  - [bridge_extension.py](file:///C:/Users/Usuario/yt-fabrica/bridge_extension.py#L88-L106).
  - [servidor_ia_flow.py](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/servidor_ia_flow.py#L382-L476) (`_copy_downloaded_file_to_project`, `_decode_image_bytes`, `_save_direct_image`).
- **Evidencia real:**
  ```python
  # bridge_extension.py L88-L105 (SIN validar_carpeta_proyecto, SIN allowlist de ext, SIN cota de num)
  carp = data.get("carpeta") or obtener_ultimo_proyecto()
  num = int(data.get("escena_num", 1))
  ext = data.get("ext", "mp4").lstrip(".")
  media_dir = os.path.join(carp, "media")
  destino = os.path.join(media_dir, f"escena_{num:02d}.{ext}")
  with open(destino, "wb") as f:
      f.write(base64.b64decode(b64))
  ```
  ```python
  # servidor_ia_flow.py L418-L428 & L464-L467
  with urllib.request.urlopen(req, timeout=25) as resp:  # image_url sin validar host/IP (SSRF)
  ...
  if project_path and os.path.isdir(project_path):       # cualquier directorio del sistema Windows
      media_dir = os.path.join(project_path, "media")
  ```
- **Riesgo:** (1) si se lanza `bridge_extension.py`, un POST puede escribir archivos con cualquier extensión (`.py`, `.bat`, `.vbs`) en cualquier ruta del sistema; (2) en `:5050` (`servidor_ia_flow.py`), `project_path` no está restringido a `C:\Users\Usuario\yt-fabrica\videos\`, `downloaded_file` no está restringido a `Downloads/`, y `image_url` permite SSRF hacia puertos locales/LAN.
- **Probabilidad:** Media · **Impacto:** Crítico · **Severidad:** **CRÍTICO**.
- **Funcionalidades afectadas:** recepción de escenas Flow (`:5050` y `bridge_extension.py`).
- **Dependencias entre componentes:** `dashboard.py` ya implementa versiones endurecidas de `/api/upload-scene` (L2980), `/api/pending-scenes` y `/api/trigger-render`; `bridge_extension.py` es un servidor standalone duplicado/obsoleto. `servidor_ia_flow.py` pertenece a la extensión externa en OneDrive (requiere coordinación explícita antes de tocarla).
- **Solución técnica recomendada:**
  1. En `bridge_extension.py`: reutilizar `validar_carpeta_proyecto` y las mismas restricciones de `dashboard.py` (`ext in ("mp4","png","jpg")`, `1 <= num <= 500`, magic bytes) o deprecarlo con aviso hacia `dashboard.py`.
  2. En `servidor_ia_flow.py` (con autorización previa al estar fuera de `yt-fabrica`): validar `commonpath([YT_FABRICA_VIDEOS, realpath(project_path)])`, validar `downloaded_file` dentro de `DOWNLOADS_ROOT` y restringir `image_url` únicamente a hosts HTTPS de Google (`*.googleusercontent.com`, `*.googleapis.com`, `*.gstatic.com`) bloqueando IPs privadas/loopback.
- **Pruebas requeridas:** enviar `project_path="C:\\Windows\\Temp"` y `image_url="http://127.0.0.1:5055/api/status"` -> deben ser rechazados con `400/403`; flujo normal de descarga de escenas Flow en `videos/<slug>/media/` debe seguir pasando 100 %.
- **Prioridad de implementación:** **P0**.

---

### HALLAZGOS ALTOS

---

#### `SEC-05` — DOM XSS en `dashboard.py` (Múltiples `.innerHTML` sin Escape) y `voicestudio_panel.js`
- **Archivo y línea:**
  - [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L6585), [L6487](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L6487), [L4458](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L4458), [L5831](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L5831), [L6369-L6373](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L6369-L6373), [L6680](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L6680), [L7938](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L7938), [L8086](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L8086) (80 asignaciones `.innerHTML` totales: 6 estáticas, 11 completamente escapadas, **63 con al menos una interpolación sin `escaparHTML()`**).
  - [voicestudio_panel.js](file:///C:/Users/Usuario/yt-fabrica/voicestudio_panel.js#L138-L152) (0 escape en `f.name`, `s.tipo`, `s.text`, `s.texto`, `s.audio`).
- **Evidencia real:**
  ```js
  // dashboard.py L6585
  sel.innerHTML = listaProy.map(p => `<option value="${p.carpeta}">${p.video_listo ? '🎬 ' : ...}${p.nombre_corto} (${p.palabras} pal.)</option>`).join('');
  // voicestudio_panel.js L147-L151
  box.innerHTML = editBadge + esc.map((s, idx) =>
    '<div><b>#' + (idx + 1) + ' [' + (s.tipo || 'img') + ']</b> ' + (s.text || s.texto || '(sin texto)').slice(0, 90) + ...
  ```
- **Riesgo:** nombres de carpetas/proyectos derivados de títulos de YouTube, textos extraídos en `data.json`, mensajes de error o respuestas de APIs externas que contengan `<img src=x onerror=...>` o comillas `"` rompen atributos HTML y ejecutan JS en el origen del panel (`:5055` o `:5058`).
- **Probabilidad:** Media · **Impacto:** Alto · **Severidad:** **ALTO**.
- **Funcionalidades afectadas:** renderizado del Dashboard `:5055` y panel `:5058`.
- **Dependencias entre componentes:** frontend SPA embebido en `dashboard.py` y `voicestudio_panel.js`.
- **Solución técnica recomendada:** (1) auditar y envolver cada variable dinámica con `escaparHTML()` (y usar `escaparHTML` también dentro de atributos `value="..."`, `onclick="..."` — mejor aún, migrar manejadores `onclick` inline a `data-*` + `addEventListener` como ya hace `dashboard.py:L7255`); (2) añadir función `escapeHtml()` en `voicestudio_panel.js` o construir nodos con `document.createElement` + `textContent`.
- **Pruebas requeridas:** inyectar un proyecto/escena de prueba con título `Test"><img src=x onerror=window.__xss=1>` y confirmar que `window.__xss` permanece `undefined` tanto en `:5055` como en `:5058`.
- **Prioridad de implementación:** **P0 / P1**.

---

#### `SEC-06` — Cabecera `X-Extension-Key` Anunciada en CORS pero Nunca Validada
- **Archivo y línea:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L361) (única mención en todo el repositorio); endpoints consumidos por la extensión: `/api/contexto-sistema` (L2917), `/api/pending-scenes` (L2933), `/api/upload-scene` (L2980), `/api/enhance-prompt` (L3015), `/api/trigger-render` (L3031).
- **Evidencia real:**
  ```python
  # dashboard.py L361
  r.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization,X-Extension-Key"
  # 0 referencias a request.headers.get("X-Extension-Key") en todo dashboard.py
  ```
- **Riesgo:** falsa sensación de autenticación; cualquier cliente local o cross-origin puede invocar los endpoints del puente de extensión (incluyendo lanzar renders o quemar LLM en `/api/enhance-prompt`).
- **Probabilidad:** Media · **Impacto:** Alto · **Severidad:** **ALTO**.
- **Funcionalidades afectadas:** integración Dashboard <-> `servidor_ia_flow.py` (`:5050`) <-> extensión Chrome.
- **Dependencias entre componentes:** `servidor_ia_flow.py` (L290–306) llama a `http://127.0.0.1:5055/api/pending-scenes` **sin enviar `X-Extension-Key` hoy**. Exigirlo de golpe sin actualizar `servidor_ia_flow.py` rompería la sincronización de escenas pendientes.
- **Solución técnica recomendada:** generar un secreto local compartido (p. ej. en `.env` o archivo `work/.local_bridge_key` con permisos solo usuario) e implementarlo en **2 pasos coordinados**: primero validar `Origin` + `X-Studio-Token` para navegador permitiendo llamadas servidor-a-servidor de `127.0.0.1` sin `Origin`, y luego habilitar la comprobación estricta de `X-Extension-Key` una vez que `servidor_ia_flow.py` lo adjunte en sus peticiones.
- **Pruebas requeridas:** probar `/api/pending-scenes` y `/api/upload-scene` desde navegador externo (-> `403`) y desde `servidor_ia_flow.py` con clave (-> `200`).
- **Prioridad de implementación:** **P1 (coordinado con `SEC-02`)**.

---

#### `SEC-07` — Credenciales `.env` y Tokens OAuth (`refresh_token`) en Texto Plano + Sobrescritura sin CSRF
- **Archivo y línea:** [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L31), [L368](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L368), [L550](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L550); [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L988-L1072) (`/api/save-api`, `/api/save-youtube-key`, `/api/youtube/oauth/config`).
- **Evidencia real:** `work/youtube_oauth_token.json` (`777 B`) almacena `access_token` y `refresh_token` en JSON claro; `.env` (`944 B`) guarda todas las claves API y `YOUTUBE_OAUTH_CLIENT_SECRET` en claro; y las rutas `/api/save-api`, `/api/save-youtube-key` y `/api/youtube/oauth/config` aceptan sobrescrituras `POST` sin CSRF.
- **Riesgo:** robo directo de acceso al canal de YouTube (`youtube.upload`, `yt-analytics.readonly`) y a las cuentas facturables de Gemini/OpenAI ante malware local o secuestro de configuración vía CSRF.
- **Probabilidad:** Media · **Impacto:** Alto · **Severidad:** **ALTO**.
- **Funcionalidades afectadas:** autenticación YouTube OAuth, renovación de tokens y configuración de claves API.
- **Dependencias entre componentes:** `youtube_oauth.py`, `dashboard.py`, `fabrica.py` (`guardar_env`), `voz_engine.py`, `tendencias.py`, `seo_packaging.py`.
- **Solución técnica recomendada:** (1) proteger `/api/save-*` y `/api/youtube/oauth/*` con `X-Studio-Token` + validación de `Origin` (`SEC-02`); (2) envolver lectura/escritura de `work/youtube_oauth_token.json` en `youtube_oauth.py` con cifrado Windows DPAPI (`win32crypt.CryptProtectData`, `pywin32` ya instalado) manteniendo lectura retrocompatible del JSON plano existente para no exigir re-login; (3) aplicar ACL restrictivas de Windows (`icacls` solo usuario actual) sobre `.env` y `work/youtube_oauth_token.json`.
- **Pruebas requeridas:** leer token existente sin pedir re-login; renovar token y confirmar que en disco queda cifrado DPAPI; intentar `POST /api/save-api` sin `X-Studio-Token` -> `403`.
- **Prioridad de implementación:** **P1 (requiere autorización explícita por tocar almacenamiento OAuth)**.

---

#### `SEC-08` — SSRF en Descarga de Miniaturas desde URL Externa (`flow_integration.py` y `seo_packaging.py`)
- **Archivo y línea:** [flow_integration.py](file:///C:/Users/Usuario/yt-fabrica/flow_integration.py#L840-L850); [seo_packaging.py](file:///C:/Users/Usuario/yt-fabrica/seo_packaging.py#L505).
- **Evidencia real:**
  ```python
  # flow_integration.py L840-L848
  def _download_ref_thumb_bytes(url: str) -> bytes | None:
      clean_url = str(url or "").strip()
      if not clean_url or not clean_url.startswith(("http://", "https://")):
          return None
      r = requests.get(clean_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
  ```
- **Riesgo:** el parámetro `reference_thumb_url` proveniente de `/api/seo/flow-thumbnail/send` puede apuntar a `http://127.0.0.1:...`, `http://169.254.169.254/...` o una URL gigante (sin `stream=True` ni límite de bytes en `r.content`), provocando SSRF o agotamiento de RAM.
- **Probabilidad:** Baja-Media · **Impacto:** Alto · **Severidad:** **ALTO**.
- **Funcionalidades afectadas:** clonado visual de miniaturas hacia Google Flow y análisis visual SEO.
- **Dependencias entre componentes:** `dashboard.py` (`/api/seo/flow-thumbnail/send`, `/api/seo/flow-thumbnails-3/send`) -> `flow_integration.py` -> `seo_packaging.py`.
- **Solución técnica recomendada:** crear helper común `safe_fetch_public_image(url, max_bytes=10*1024*1024)` que: (1) exija esquema `https://` y dominio en lista blanca (`i.ytimg.com`, `i9.ytimg.com`, `yt3.ggpht.com`, `yt3.googleusercontent.com`, `lh3.googleusercontent.com`); (2) resuelva DNS y bloquee IPs privadas/loopback/link-local (`ipaddress.ip_address(ip).is_global`); (3) desactive redirecciones inseguras y descargue con `stream=True` cortando al superar `10 MB`.
- **Pruebas requeridas:** pasar `http://127.0.0.1:5055/api/status` -> rechazado; pasar `https://i.ytimg.com/vi/<id>/hqdefault.jpg` -> descargado correctamente.
- **Prioridad de implementación:** **P1**.

---

#### `SEC-09` — Exposición Potencial de `GEMINI_API_KEY` en Query String (`?key=...`) en `voz_engine.py`
- **Archivo y línea:** [voz_engine.py](file:///C:/Users/Usuario/yt-fabrica/voz_engine.py#L458), [L489-L490](file:///C:/Users/Usuario/yt-fabrica/voz_engine.py#L489-L490).
- **Evidencia real:**
  ```python
  # voz_engine.py L458 & L489-L490
  url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
  ...
  except Exception as exc:
      errors.append(f"{model_name}: {exc}")
  ```
- **Riesgo:** a diferencia de [seo_packaging.py](file:///C:/Users/Usuario/yt-fabrica/seo_packaging.py#L1990) (que correctamente envía `headers={"x-goog-api-key": api_key}`), `voz_engine.py` coloca `GEMINI_API_KEY` en la URL. Ante errores de red/proxy/TLS o logs intermedios, la URL completa con la clave puede quedar registrada en `errors` -> `RuntimeError` -> `LOG_LINES` del dashboard y `work/dashboard.stderr.log`.
- **Probabilidad:** Media · **Impacto:** Alto (compromiso de clave API facturable) · **Severidad:** **ALTO**.
- **Funcionalidades afectadas:** síntesis de voz con Gemini Emotional TTS.
- **Dependencias entre componentes:** `voz_engine.py` -> API REST de Google Generative Language.
- **Solución técnica recomendada:** mover la clave de `?key={api_key}` al header `{"Content-Type": "application/json", "x-goog-api-key": api_key}` (idéntico a `seo_packaging.py:L1990`) y agregar un sanitizador central `_redact_secrets(text)` en `dashboard.py:add_log()` y respuestas JSON de error para enmascarar cualquier patrón `key=`, `AIza...`, `GOCSPX-...`, `ya29.` o `Bearer ...`.
- **Pruebas requeridas:** generar un preview de voz con Gemini TTS usando header `x-goog-api-key` y verificar audio OK; provocar un error de red simulado y confirmar que ninguna clave aparece en logs ni en la respuesta HTTP.
- **Prioridad de implementación:** **P1**.

---

### HALLAZGOS MEDIOS

---

#### `SEC-10` — Subidas de Escenas Base64 y Credenciales JSON Sin Validación de Contenido (*Magic Bytes*) ni Límites Granulares
- **Archivo y línea:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2980-L3009) (`api_upload_scene`), [L1055-L1060](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L1055-L1060) (`api_youtube_oauth_config`), [L29](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L29) (`MAX_CONTENT_LENGTH = 500 MB`).
- **Evidencia real:** `api_upload_scene` decodifica `base64_data` (hasta el límite global de 500 MB) y escribe directamente en `media/escena_XXX.{mp4,png,jpg}` sin verificar que los bytes correspondan realmente a PNG/JPG (`Image.verify()`) o MP4 (`ftyp`). `api_youtube_oauth_config` ejecuta `request.files["file"].read()` sin cota específica (un JSON de cliente OAuth pesa `< 4 KB`, no 500 MB).
- **Riesgo:** subida de archivos corruptos/malformados que rompen FFmpeg/Remotion o picos de memoria en Flask.
- **Probabilidad:** Media · **Impacto:** Medio · **Severidad:** **MEDIO**.
- **Funcionalidades afectadas:** carga de escenas desde extensión y carga de `client_secret.json`.
- **Dependencias entre componentes:** `dashboard.py` -> `media/` -> `motion_engine.py` / `youtube_oauth.py`.
- **Solución técnica recomendada:** en `api_upload_scene`, limitar Base64 a `25 MB` para PNG/JPG (`Image.verify()`) y `120 MB` para MP4 (verificando cabecera `ftyp` en los primeros 32 bytes); en `api_youtube_oauth_config`, leer máximo `64 * 1024` bytes (`read(65537)`).
- **Pruebas requeridas:** subir texto renombrado `.png` vía `/api/upload-scene` -> `400`; subir PNG y MP4 reales -> `200`; subir archivo `> 64 KB` a `/api/youtube/oauth/config` -> `400`.
- **Prioridad de implementación:** **P2**.

---

#### `SEC-11` — Permisos Excesivos en la Extensión Chrome (`<all_urls>` + `debugger`)
- **Archivo y línea:** [manifest.json](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/manifest.json) (verificado en Fase 0C y A2.1: `"permissions": [..., "debugger", "downloads", "scripting", "tabs"]`, `"host_permissions": ["<all_urls>", "*://flow.google.com/*", "*://labs.google/*"]`).
- **Evidencia real:** la extensión solicita control total sobre todos los sitios web (`<all_urls>`) y el permiso privilegiado Chrome DevTools Protocol (`debugger`), mientras se comunica por HTTP local sin autenticación con `:5050` y `:5056`.
- **Riesgo:** amplía la superficie de ataque del navegador completo si la extensión o su puente local `:5050` se ven comprometidos.
- **Probabilidad:** Baja · **Impacto:** Alto · **Severidad:** **MEDIO**.
- **Funcionalidades afectadas:** automatización de Google Flow en Chrome.
- **Dependencias entre componentes:** extensión externa en OneDrive (fuera de `yt-fabrica`, mantenida por separado).
- **Solución técnica recomendada:** documentar y verificar antes de tocar qué hosts reales requiere la extensión (probablemente `flow.google.com`, `labs.google`, `*.googleusercontent.com`, `http://127.0.0.1:5050/*` y `http://127.0.0.1:5056/*`) para reducir `<all_urls>` únicamente si no rompe descargas ni scripts internos.
- **Pruebas requeridas:** prueba manual completa de envío y descarga de 1 lote en Google Flow tras cualquier ajuste del `manifest.json` (solo si el usuario decide modificar la extensión externa).
- **Prioridad de implementación:** **P2 (Opcional / Extensión externa)**.

---

#### `SEC-12` — Ausencia de Límites de Tasa y Concurrencia en Endpoints Costosos de IA y TTS
- **Archivo y línea:** [opencode_host.mjs](file:///C:/Users/Usuario/yt-fabrica/opencode_host.mjs#L1057-L1096) (`/generate`, `/chat`, `/models/probe`), [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L3015) (`/api/enhance-prompt`), `/api/voice-preview`, `/api/seo/generate-thumbnail`, `/api/trends/extract`.
- **Evidencia real:** estos endpoints ejecutan llamadas a LLMs, Gemini TTS, generación de imágenes o `yt-dlp` sin un rate-limit por segundo ni semáforo global en `:5056` / `:5055` (excepto el lock de job único en `run_bg_process` y el throttle de 3.5s recién añadido en `video_analyzer.py`).
- **Riesgo:** doble-clic repetido, bucle de frontend o petición automatizada puede disparar múltiples llamadas concurrentes consumiendo cuota de Gemini/OpenAI/YouTube API v3.
- **Probabilidad:** Media · **Impacto:** Medio (coste / bloqueo HTTP 429) · **Severidad:** **MEDIO**.
- **Funcionalidades afectadas:** generación de prompts, previews de voz, chat OpenCode y generación de miniaturas.
- **Dependencias entre componentes:** `dashboard.py`, `opencode_host.mjs`, `voz_engine.py`, `seo_packaging.py`.
- **Solución técnica recomendada:** agregar semáforo simple en memoria en endpoints de generación (máx. 2–3 en vuelo) + cooldown por endpoint (ej. 1 petición/2s para `/api/voice-preview` y `/api/enhance-prompt`).
- **Pruebas requeridas:** disparar 5 peticiones paralelas a `/api/voice-preview` -> las excedentes devuelven `429 Too Many Requests` sin tumbar el servidor.
- **Prioridad de implementación:** **P2**.

---

#### `SEC-13` — Filtración de Detalles Internos y Rutas Absolutas en Respuestas de Error y Status
- **Archivo y línea:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L1271), [L2933-L3010](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2933-L3010), [voces.py](file:///C:/Users/Usuario/yt-fabrica/voces.py#L356-L360), [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L383), [L1186](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L1186), [L1213](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L1213), [opencode_host.mjs](file:///C:/Users/Usuario/yt-fabrica/opencode_host.mjs#L1102).
- **Evidencia real:** respuestas HTTP devuelven `resp.text[:320]` crudo o `str(exc)` directamente al cliente y rutas absolutas del equipo (`C:\Users\Usuario\yt-fabrica\videos\...`).
- **Riesgo:** exposición de estructura del sistema de archivos y cuerpos de error crudos de APIs externas (potencial fuga de cabeceras/parámetros si una API hace echo de la solicitud).
- **Probabilidad:** Media · **Impacto:** Bajo-Medio · **Severidad:** **MEDIO**.
- **Funcionalidades afectadas:** mensajes de diagnóstico en el Dashboard.
- **Dependencias entre componentes:** `dashboard.py` (necesita `carpeta` en el SPA actual — no romper el contrato JSON de `/api/status` sin migrar el selector de proyectos a IDs relativos).
- **Solución técnica recomendada:** aplicar `_redact_secrets()` a todo mensaje de error enviado a logs o respuestas JSON; mantener nombres de proyecto relativos (`slug`) en futuras rutas en lugar de rutas absolutas Windows.
- **Pruebas requeridas:** simular excepción conteniendo `AIzaSyTEST1234567890123456789012345` -> la respuesta JSON y `LOG_LINES` deben mostrar `[REDACTED]`.
- **Prioridad de implementación:** **P2**.

---

#### `SEC-14` — Endpoints de Ejecución Local sin Autenticación Reforzada (`api_open_folder`, `api_remotion_studio`, `server.js /api/voicestudio/open`)
- **Archivo y línea:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L2711-L2728) (`os.startfile`), [L1711-L1735](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L1711-L1735) (lanza Remotion Studio en `:3000`); [server.js](file:///C:/Users/Usuario/yt-fabrica/server.js#L265-L315) (`/api/voicestudio/open`, `/api/pipeline/run`).
- **Evidencia real:** invocables por cualquier POST local (y cross-origin mientras persista `SEC-02`). `api_open_folder` sí valida `validar_carpeta_proyecto` cuando recibe `carpeta`, pero abre la raíz `D` o `ext_dir` ante cualquier POST vacío.
- **Riesgo:** apertura forzada de aplicaciones de escritorio, ventanas del explorador o lanzamiento de procesos pesados (Remotion Studio / VoiceStudio / pipelines).
- **Probabilidad:** Media (con `SEC-02`) / Baja (tras `SEC-02`) · **Impacto:** Medio · **Severidad:** **MEDIO**.
- **Funcionalidades afectadas:** botones de abrir carpeta, abrir Remotion Studio y panel VoiceStudio.
- **Dependencias entre componentes:** `dashboard.py` SPA y `voicestudio_panel.js`.
- **Solución técnica recomendada:** quedan cubiertos primariamente al exigir `Origin` permitido + `X-Studio-Token` (`SEC-02`); adicionalmente añadir bloqueo de re-entrada (cooldown 3s) en `api_open_folder` y `api_remotion_studio`.
- **Pruebas requeridas:** botón "Abrir Carpeta" y "Remotion Studio" funcionan desde el Dashboard con token; rechazados (`403`) sin token o desde otro origen.
- **Prioridad de implementación:** **P1 (junto con `SEC-02`)**.

---

### HALLAZGOS BAJOS

---

#### `SEC-15` — `window.opener.postMessage(..., '*')` en el Callback OAuth
- **Archivo y línea:** [youtube_oauth.py](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L298).
- **Evidencia real:** `window.opener.postMessage({type:'reinicia_yt_oauth',ok:true},'*')`.
- **Riesgo:** notifica el éxito de OAuth a cualquier origen que hubiera abierto `/callback` en popup (no filtra tokens, pero viola principio de mínimo privilegio).
- **Probabilidad:** Baja · **Impacto:** Bajo · **Severidad:** **BAJO**.
- **Funcionalidades afectadas:** cierre/actualización automática tras conectar YouTube OAuth.
- **Dependencias entre componentes:** listener `message` en `dashboard.py`.
- **Solución técnica recomendada:** fijar `targetOrigin` a `window.location.origin` (ya que `/callback` y Dashboard corren en `:5055`) y verificar `event.origin === window.location.origin` en el listener de `dashboard.py`.
- **Pruebas requeridas:** verificar que el listener del dashboard sigue actualizando el estado OAuth al finalizar el popup.
- **Prioridad de implementación:** **P2 (junto con `SEC-01`)**.

---

#### `SEC-16` — Ausencia de Cabeceras de Seguridad HTTP en `dashboard.py` y `server.js`
- **Archivo y línea:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L358-L363), [server.js](file:///C:/Users/Usuario/yt-fabrica/server.js#L27-L42).
- **Evidencia real:** las respuestas HTML/API no envían `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` (o `SAMEORIGIN`), ni `Referrer-Policy: no-referrer`.
- **Riesgo:** permite *clickjacking* (embeber `http://127.0.0.1:5055` en un `<iframe>` invisible desde una web externa para que el usuario haga clic sin saberlo en botones destructivos) y *MIME sniffing*.
- **Probabilidad:** Baja · **Impacto:** Medio · **Severidad:** **BAJO**.
- **Funcionalidades afectadas:** interfaz web `:5055` y `:5058`.
- **Dependencias entre componentes:** comprobar si `voicestudio_panel.js` embebe `:3900` en `<iframe>` (en ese caso usar `X-Frame-Options: SAMEORIGIN` para no romper nada).
- **Solución técnica recomendada:** añadir en `after_request` de Flask y en `server.js`: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: no-referrer`.
- **Pruebas requeridas:** inspeccionar cabeceras con `curl -I http://127.0.0.1:5055/` y confirmar que vistas de audio/video/panel siguen cargando normalmente.
- **Prioridad de implementación:** **P2**.

---

#### `SEC-17` — Servidores Legados Redundantes (`servidor.py` `:8787` y `bridge_extension.py`) con Superficie Insegura
- **Archivo y línea:** [servidor.py](file:///C:/Users/Usuario/yt-fabrica/servidor.py#L1-L26), [bridge_extension.py](file:///C:/Users/Usuario/yt-fabrica/bridge_extension.py#L1-L126).
- **Evidencia real:** `servidor.py` expone cola `cola.json` en `:8787` con `Access-Control-Allow-Origin: *` y sin validación; `bridge_extension.py` duplica en `:5055` las 5 rutas de extensión ya incorporadas y mejoradas en `dashboard.py` (pero sin `validar_carpeta_proyecto`).
- **Riesgo:** si alguien los ejecuta accidentalmente, reabren vulnerabilidades ya parcheadas en `dashboard.py`.
- **Probabilidad:** Baja · **Impacto:** Medio · **Severidad:** **BAJO**.
- **Funcionalidades afectadas:** ninguna en el flujo normal de `INICIAR_SISTEMA.bat` (que ejecuta `dashboard.py`).
- **Dependencias entre componentes:** verificar con el usuario si algún script externo suyo todavía usa `:8787` o `bridge_extension.py` antes de archivarlos o endurecerlos.
- **Solución técnica recomendada:** NO eliminar sin autorización; como mínimo endurecer `bridge_extension.py` (`SEC-04`) o marcarlos explícitamente como deprecados con guard de arranque.
- **Pruebas requeridas:** confirmar arranque normal de `INICIAR_SISTEMA.bat` + Flow + Remotion sin depender de `servidor.py` ni `bridge_extension.py`.
- **Prioridad de implementación:** **P3**.

---

## 4. Hoja de Ruta Sugerida para Implementación (Solo Referencia — NO Ejecutada)

| Orden | Paquete de correcciones | Hallazgos cubiertos | Criterio de cero regresiones |
| :---: | :--- | :--- | :--- |
| **1 (P0)** | Escape HTML en `/callback` OAuth + `postMessage` restringido + protección de `/cleanup` y `/file` en `server.js` + parcheo `bridge_extension.py` | `SEC-01`, `SEC-03`, `SEC-04` (local), `SEC-15` | `remotion/public/{sfx,bg_loops,music_acts}` inmunes a borrado; `/callback` seguro sin romper OAuth. |
| **2 (P0)** | Política CORS por servicio (respetando `127.0.0.1`, `localhost` y `chrome-extension://`) + `X-Studio-Token` en `dashboard.py` + cabeceras HTTP de seguridad | `SEC-02`, `SEC-14`, `SEC-16` | Dashboard (70 `fetch`), `supervisor_orquestador.py`, `opencode_host.mjs`, `server.js` y `veo-automation-extension` probados en vivo sin bloqueos. |
| **3 (P1)** | Saneamiento XSS en `dashboard.py` y `voicestudio_panel.js` + mover `GEMINI_API_KEY` a header en `voz_engine.py` + `_redact_secrets()` + anti-SSRF en `flow_integration.py`/`seo_packaging.py` | `SEC-05`, `SEC-08`, `SEC-09`, `SEC-13` | 0 XSS en payloads de prueba; Gemini TTS y miniaturas Flow operativos; 0 claves en logs de error. |
| **4 (P1)** | Coordinación `X-Extension-Key` + endurecimiento de `servidor_ia_flow.py` (`:5050`) + cifrado DPAPI retrocompatible de `youtube_oauth_token.json` | `SEC-04` (Flow), `SEC-06`, `SEC-07` | Requiere autorización específica para tocar la extensión externa en OneDrive y almacenamiento OAuth. |
| **5 (P2–P3)** | Validación *magic bytes* / límites por endpoint en uploads + rate-limit en endpoints costosos + evaluación de permisos MV3 y servidores legados | `SEC-10`, `SEC-11`, `SEC-12`, `SEC-17` | Validación integral de flujo largo completo 16:9 sin degradar UX. |

---

**Estado:** Auditoría **Paso A2.1** finalizada en modo estrictamente lectura. **Detenido a la espera de instrucciones y autorización antes de implementar cualquier solución.**
