# Paso A2.2 — Revisión Independiente de Seguridad y Arquitectura

> [!IMPORTANT]
> **Modo estrictamente solo lectura:** Esta revisión cuestionó y verificó en el código fuente real cada afirmación, línea, riesgo y recomendación de [A2_1_auditoria_completa.md](file:///C:/Users/Usuario/yt-fabrica/docs/seguridad/A2_1_auditoria_completa.md). **No se modificó ningún archivo existente del proyecto, no se instaló nada, no se tocaron backups (`20261123_baseline`, `20261123_restore_test`), no se usó Git y no se ejecutaron servicios.**

---

## 1. Veredicto sobre Cada Hallazgo de A2.1 (Demostrados vs. Falsos Positivos / Imprecisos)

| ID A2.1 | Veredicto Independiente | Verificación directa en código |
| :--- | :--- | :--- |
| **`SEC-01`** (XSS reflejado en `/callback`) | **CONFIRMADO · CRÍTICO REAL** | Verificado en [youtube_oauth.py:L310, L320-L324, L376, L383](file:///C:/Users/Usuario/yt-fabrica/youtube_oauth.py#L295-L384) y [dashboard.py:L1087-L1099](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L1087-L1099). `GET /callback?error=<payload>` y `GET /api/youtube/oauth/callback?error=<payload>` inyectan HTML sin `html.escape()` en el origen exacto del dashboard (`:5055`). |
| **`SEC-02`** (CORS `*` + falta CSRF) | **CONFIRMADO, PERO INCOMPLETO Y CON RECOMENDACIÓN RIESGOSA** | CORS `*` confirmado en los 5 servicios, pero **A2.1 omitió** que `request.get_json(force=True)` en **35 rutas** permite CSRF vía *Simple Request* (`text/plain`) incluso sin CORS `*`, y su propuesta de whitelist fija `chrome-extension://<ID>` **rompería Google Flow** (ver Secciones 3 y 4). |
| **`SEC-03`** (`server.js` `/cleanup` y `/file`) | **CONFIRMADO · CRÍTICO Y ACTIVO EN PRODUCCIÓN** | Verificado en [server.js:L44-L64, L345-L412](file:///C:/Users/Usuario/yt-fabrica/server.js#L345-L412). Además se verificó que **`dashboard.py:L460` (`ensure_remotion_server`) y `supervisor_orquestador.py:L664` lanzan `server.js` automáticamente**, por lo que no es código muerto: es un riesgo vivo. |
| **`SEC-04`** (Path Traversal `bridge_extension.py` y `:5050` + SSRF `:5050`) | **CONFIRMADO Y SUBESTIMADO EN `:5050`** | Confirmado en [bridge_extension.py:L88-L106](file:///C:/Users/Usuario/yt-fabrica/bridge_extension.py#L88-L106) y [servidor_ia_flow.py:L382-L476](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/servidor_ia_flow.py#L382-L476). Además `:5050` tiene un segundo vector no reportado en `/v1/automaton/report` (`L737-L752`) que copia cualquier `downloadedFile` local con `shutil.copy2` hacia cualquier `project_path`, y un proxy LLM abierto en `/v1/chat/completions` (`L860`). |
| **`SEC-05`** (DOM XSS `.innerHTML`) | **PARCIALMENTE FALSO POSITIVO (CONTEO INFLADO)** | A2.1 reportó "63 sitios no escapados" en `dashboard.py` usando una heurística superficial que marcó falsamente números (`viewsFmt`, `ch.subscribers ?? 0`), booleanos y variables ya pre-escapadas (`tactics`, `avoid` L7240-7241; `srcBadge` L5830; `links` L5960; `uriHint` L6363; `topicBtn` L4462). **Los XSS reales existen, pero son quirúrgicos:** `voicestudio_panel.js:L138-L152` (0 escape total), `dashboard.py:L6585` (`p.carpeta`, `p.nombre_corto`), `L6487` (`act.carpeta`) y el **vector omitido `javascript:` en `href`** (`L5960`, `L6366`). |
| **`SEC-06`** (`X-Extension-Key` sin validar) | **CONFIRMADO, CON ACLARACIÓN DE DEPENDENCIA** | Confirmado en [dashboard.py:L361](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L361). `servidor_ia_flow.py:L290-L306` llama hoy a `:5055/api/pending-scenes` **sin enviar esa cabecera**. Exigirla sin actualizar `:5050` rompe la sincronización automática. |
| **`SEC-07`** (`.env` y token OAuth en plano) | **CONFIRMADO** | Confirmado. Verificación adicional clave: **ningún archivo fuera de `youtube_oauth.py`** lee `work/youtube_oauth_token.json`, por lo que cifrarlo con DPAPI no rompe otros módulos locales (aunque sí impacta portabilidad entre PCs). |
| **`SEC-08`** (SSRF miniaturas `flow_integration.py` / `seo_packaging.py`) | **CONFIRMADO** | Verificado en [flow_integration.py:L840-L850](file:///C:/Users/Usuario/yt-fabrica/flow_integration.py#L840-L850) y [seo_packaging.py:L505](file:///C:/Users/Usuario/yt-fabrica/seo_packaging.py#L505): sin allowlist de hosts/IPs públicas ni límite de descarga por stream. |
| **`SEC-09`** (API Key en URL `voz_engine.py`) | **CONFIRMADO, PERO INCOMPLETO** | Confirmado en [voz_engine.py:L458](file:///C:/Users/Usuario/yt-fabrica/voz_engine.py#L458), pero A2.1 **omitió otros 3 archivos** que también envían claves API por query string (`common.py:L34`, `radar.py:L130,167,198,224,246`, `video_analyzer.py:L356`). |
| **`SEC-10`** (Subidas sin magic bytes / límites) | **CONFIRMADO** | Verificado en `api_upload_scene` (`L2980-L3009`) y `api_youtube_oauth_config` (`L1055-L1060`). Confirmado también que `reference_assets.py` sí valida correctamente. |
| **`SEC-11`** (Permisos MV3 `<all_urls>` + `debugger`) | **CONFIRMADO (EXTERNO)** | Verificado en `veo-automation-extension/manifest.json`. Sin embargo, la extensión usa `chrome.scripting.executeScript` (`ai-bridge.js:L275`) y automatización DOM sobre Flow; recortar permisos sin auditar `background.js` minificado tiene alto riesgo de rotura. |
| **`SEC-12`** (Falta rate-limit endpoints IA) | **CONFIRMADO (SEVERIDAD ADECUADA: MEDIO)** | Real una vez que se mitigue CSRF (`SEC-02`); sin CSRF su riesgo principal se reduce a doble-clic o bucles del propio usuario. |
| **`SEC-13`** (Detalles de error y rutas absolutas) | **CONFIRMADO (CON RESTRICCIÓN DE CONTRATO)** | Real, pero el SPA depende hoy de `p.carpeta` como ruta completa en múltiples endpoints; cambiar rutas absolutas por slugs **requiere rediseño** (no es un parche menor). |
| **`SEC-14`** (`api_open_folder`, `api_remotion_studio`, `/api/voicestudio/open`) | **FALSO POSITIVO PARCIAL** | **`server.js /api/voicestudio/open` (`L265-L272`) YA ESTÁ RETIRADO y solo devuelve `HTTP 410 Gone`** — no ejecuta ningún proceso. Sí son reales `api_open_folder` (`dashboard.py:L2711`), `api_remotion_studio` (`L1711`) y `server.js /api/pipeline/run` (`L302`). |
| **`SEC-15`** (`postMessage(..., '*')`) | **CONFIRMADO, PERO SOLUCIÓN DE A2.1 PUEDE ROMPER `localhost`** | Ver Sección 4: usar `window.location.origin` rompe la notificación si el dashboard se abrió en `localhost:5055` y el callback vuelve a `127.0.0.1:5055`. |
| **`SEC-16`** (Cabeceras HTTP de seguridad) | **CONFIRMADO** | Seguro de añadir con `X-Frame-Options: SAMEORIGIN` y `X-Content-Type-Options: nosniff`. |
| **`SEC-17`** (`servidor.py` `:8787` y `bridge_extension.py`) | **CONFIRMADO** | Verificado: ningún archivo del flujo actual invoca `servidor.py` ni `bridge_extension.py`. |

---

## 2. Riesgos Importantes NO Detectados por A2.1

### `OM-01` [CRÍTICO] — Bypass de Preflight CORS (*Simple-Request CSRF*) vía `request.get_json(force=True)` en 35 Rutas
- **Evidencia real:** [dashboard.py](file:///C:/Users/Usuario/yt-fabrica/dashboard.py) contiene **35 llamadas a `request.get_json(force=True)`** (entre ellas `/api/project/delete`, `/api/save-api`, `/api/save-youtube-key`, `/api/open-folder`, `/api/run-action`, `/api/upload-scene`, `/api/trigger-render`).
- **Por qué A2.1 falló aquí:** si solo se elimina `Access-Control-Allow-Origin: *`, una página web atacante puede enviar un `POST` con `Content-Type: text/plain` (petición CORS *simple*, que **NO dispara preflight `OPTIONS`**) con cuerpo `{"carpeta":"C:\\Users\\Usuario\\yt-fabrica\\videos\\..."}`. Flask con `force=True` ignora el `Content-Type`, parsea el JSON y **borra el proyecto o sobrescribe `.env` antes de que el navegador evalúe la respuesta CORS**.
- **Corrección obligatoria:** validar `Origin` + `Sec-Fetch-Site` + `Content-Type: application/json` + token local en `@app.before_request` (nunca confiar solo en restringir `Access-Control-Allow-Origin`).

### `OM-02` [ALTO] — Ausencia Total de Validación de Cabecera `Host` (Vulnerable a *DNS Rebinding*)
- **Evidencia real:** ninguno de los servidores (`dashboard.py`, `opencode_host.mjs`, `server.js`, `servidor_ia_flow.py`) verifica `request.host` / `req.headers.host`.
- **Impacto:** un sitio malicioso usando *DNS Rebinding* hace resolver `attacker.tld` a `127.0.0.1`, el navegador envía peticiones **same-origin** (`Host: attacker.tld:5055`) que evaden por completo cualquier política de `Origin`/CORS y permiten incluso leer el `X-Studio-Token` desde `GET /`!
- **Corrección obligatoria (cambio pequeño):** rechazar con `403` toda petición cuyo `Host` (sin puerto o con puerto) no pertenezca exactamente a `{"127.0.0.1", "localhost"}` en todos los servidores locales.

### `OM-03` [ALTO] — Proxy LLM Abierto (`/v1/chat/completions`) y Copia Arbitraria de Archivos (`/v1/automaton/report`) en `:5050`
- **Evidencia real:** en [servidor_ia_flow.py:L737-L752](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/servidor_ia_flow.py#L737-L752), `POST /v1/automaton/report` toma `downloadedFile` y copia cualquier archivo local con `shutil.copy2` (`L406`) hacia `target_project/media/escena_XXX.png`. Además, [L860](file:///C:/Users/Usuario/OneDrive/Desktop/veo-automation-extension/servidor_ia_flow.py#L860) expone `POST /v1/chat/completions` que reenvía prompts directamente a `http://127.0.0.1:5056/generate` sin límite ni autenticación.

### `OM-04` [MEDIO-ALTO] — Inyección de Esquema `javascript:` en Atributos `href` del Dashboard
- **Evidencia real:** [dashboard.py:L5960](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L5960) construye `<a href="${escaparHTML(s.url)}" ...>` con URLs devueltas por APIs externas (Europe PMC / Crossref) y [L6366](file:///C:/Users/Usuario/yt-fabrica/dashboard.py#L6366) usa `ytOAuth.flow.auth_url`. `escaparHTML()` **no bloquea `javascript:...` ni `data:...`**; hace falta un helper `safeHttpUrl(u)` que acepte solo `^https?://`.

### `OM-05` [MEDIO] — Inyección de Flags CLI en `server.js` (`POST /api/pipeline/run` parámetro `voice`)
- **Evidencia real:** [server.js:L305](file:///C:/Users/Usuario/yt-fabrica/server.js#L305) toma `voice` sin saneamiento (`safeSegment` solo se aplicó a `job`) y lo pasa a `spawn(py, ["build_video.py", "--job", job, "--voice", voice])`. Un `voice` arbitrario o con prefijo `--` puede alterar argumentos de `build_video.py`.

### `OM-06` [MEDIO] — Más Claves API Enviadas en Query String (`?key=...`)
- **Evidencia real:** además de `voz_engine.py:L458`, envían `key` en parámetros URL [common.py:L34](file:///C:/Users/Usuario/yt-fabrica/common.py#L34), [radar.py:L130, 167, 198, 224, 246](file:///C:/Users/Usuario/yt-fabrica/radar.py#L130) y [video_analyzer.py:L356](file:///C:/Users/Usuario/yt-fabrica/video_analyzer.py#L356). Si ocurre una excepción `requests.RequestException` y se imprime `str(exc)`, la URL con `key=` puede filtrarse en logs.

### Verificación de riesgo descartado (Confirmación positiva omitida por A2.1)
- **Tools de `@opencode/sdk` en `opencode_host.mjs`:** se verificó directamente que `Tool` (`L4`) solo se consulta para `tool_helper_ready` (`L937`); `:5056` **no registra herramientas destructivas de shell ni escritura libre de archivos** accesibles por *prompt injection*.
- **`motion_engine._cleanup_render_temp_bloat` (`L762-L813`):** verificado seguro — solo elimina carpetas con prefijo explícito `job_` o `studio_` dentro de `remotion/public/` (nunca `sfx`, `bg_loops` ni `music_acts`).

---

## 3. Análisis Real de Comunicaciones: Qué Servicios y Funcionalidades Rompería A2.1

Al contrastar el código real de todos los componentes, la arquitectura de comunicaciones efectiva es **mucho más limpia y distinta** a la asumida por A2.1:

| Origen real | Destino real | Endpoints exactos verificados | Qué rompería una aplicación ingenua de A2.1 |
| :--- | :--- | :--- | :--- |
| **Navegador en `:5055`** (SPA `dashboard.py`) | `:5055` (mismo origen) | 70 `fetch('/api/...')` relativos. **Nunca llama directo por JS a `:5050`, `:5056` ni `:5058`.** | Si se añade `X-Studio-Token` sin envolver todas las llamadas `fetch` (y `FormData` uploads), fallan botones del panel. |
| **Extensión Chrome `service-worker-loader.js`** (`assets/ai-bridge.js`, Origin `chrome-extension://<ID>`) | **SOLO `:5050`** (`servidor_ia_flow.py`) | `POST /v1/automaton/{save_image,report,log,run,stop}`, `POST /bridge/poll`. **Nunca llama a `:5055` ni `:5056`.** | **`manifest.json` tiene `"key": null` (ID dinámico de extensión desempaquetada).** Fijar un `chrome-extension://<ID>` hardcodeado en `:5050` sin detectar/configurar el ID real **rompe Google Flow por completo**. |
| **Extensión Chrome `sidepanel/index.html`** (`assets/ai-autopilot.js`, Origin `chrome-extension://<ID>`) | **`:5050` y `GET :5056/status`** | `GET :5050/v1/automaton/status`, `POST :5050/v1/automaton/sync_system`, **`GET :5056/status`** (`L114`). **Nunca hace `POST` a `:5056` ni llama a `:5055`.** | Si `:5056` bloquea `chrome-extension://` en `GET /status`, el panel lateral de Flow muestra `"Brain off"` permanentemente. |
| **`servidor_ia_flow.py` (`:5050`, Python)** | **`:5055` y `:5056`** (sin `Origin`) | `GET :5055/api/pending-scenes` (`L306`), `POST :5056/generate` (`L150`). | Si `:5055` exige `X-Extension-Key` o `:5056` exige token en `/generate` sin actualizar `servidor_ia_flow.py` al unísono, **se rompe el envío automático y la generación de escenas en Flow**. |
| **`supervisor_orquestador.py`** (Python standalone, sin `Origin`) | **`:5055`, `:5058`, `:5056`, `:5050`** | `GET :5055/api/{ping,status}`, **`POST :5055/api/orquestador/event` (`L608`)**, **`POST :5055/api/run-action` (`L760`)**, **`POST :5055/api/flow/send-all` (`L769`)**, `GET :5058/health`. | **ROTURA CRÍTICA SI NO SE CORRIGE EL PLAN A2.1:** exigir un `X-Studio-Token` efímero solo en memoria de `dashboard.py` bloqueará con `403` los 3 `POST` del Supervisor 24/7 (`auto_heal`, auto-render y auto-Flow). |
| **`opencode_integration.py`** (Python, sin `Origin`) | **`:5056`** (`opencode_host.mjs`) | `GET /{status,models,chat}`, `POST /{shutdown,generate,model,models/probe,chat,chat/reset}` (`L52-L329`). | Si `:5056` exige token en `POST /shutdown` o `POST /generate` sin sincronizar `opencode_integration.py`, **se rompe toda la dirección IA y el reinicio automático del Brain**. |
| **Popup OAuth (`/api/youtube/oauth/callback` o `/callback`)** | `window.opener` (`:5055`) | `postMessage({type:'reinicia_yt_oauth',ok:true})` (`youtube_oauth.py:L298` -> `dashboard.py:L6084`). | Cambiar `'*'` por `window.location.origin` **rompe el auto-refresh** si el usuario abrió el Dashboard en `http://localhost:5055` y Google redirigió a `http://127.0.0.1:5055`. |

---

## 4. Clasificación Operativa: Cambios Pequeños vs. Rediseño

### A. Resolubles con cambios pequeños, seguros y sin riesgo de regresión
1. **`SEC-01` (Reflected XSS `/callback`):** `html.escape()` en `_render_callback_page()` (`youtube_oauth.py:L310, L324, L376, L383`) + `postMessage` a `127.0.0.1:5055` y `localhost:5055` con validación `ev.origin` en `dashboard.py:L6084`.
2. **`OM-02` (DNS Rebinding):** validar cabecera `Host` en `{"127.0.0.1:<port>", "localhost:<port>"}` en `dashboard.py`, `opencode_host.mjs`, `server.js` y `bridge_extension.py`.
3. **`SEC-03` + `OM-05` (`server.js`):** proteger `RESERVED_PUBLIC_DIRS = {"sfx", "bg_loops", "music_acts"}`, exigir prefijo `job_`/`studio_`/`tmp_` en `/cleanup` (verificando qué prefijos usa `voicestudio_panel.js`: acepta `edited_video`/`v001`, así que lo más seguro es **bloquear lista reservada + exigir existencia dentro de `PUBLIC_ROOT` sin permitir borrar la raíz ni carpetas reservadas**!), limitar `/file` a `150 MB` y `readJsonBody` a `2 MB`, y validar `voice` con regex `^[A-Za-z0-9._-]{1,64}$`.
4. **`SEC-09` + `OM-06` + `SEC-13` (Claves API y logs):** mover `GEMINI_API_KEY` a header `x-goog-api-key` en `voz_engine.py:L458` + añadir función `_redact_secrets(msg)` en `dashboard.py:add_log()`, `radar.py`, `video_analyzer.py` y manejadores de error HTTP.
5. **`SEC-05` + `OM-04` (XSS real y `javascript:` href):** escapar completamente `voicestudio_panel.js:L138-L152`, parchear los sitios reales sin escape de `dashboard.py` (`L6585`, `L6487`, `L6685`) y validar `^https?://` antes de emitir `href=` (`L5960`, `L6366`).
6. **`SEC-08` (SSRF miniaturas):** helper `safe_fetch_public_image()` en `flow_integration.py:L840` y `seo_packaging.py:L505` con allowlist de dominios YouTube/Google + bloqueo de IPs no globales + límite `10 MB`.
7. **`SEC-10` (Uploads Base64 y JSON OAuth):** validar `Image.verify()` / cabecera `ftyp` y límite por tipo en `dashboard.py:L2980` (`api_upload_scene`) y cota `64 KB` en `api_youtube_oauth_config` (`L1058`).
8. **`SEC-16` (Headers HTTP):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: no-referrer`.
9. **`SEC-04` local (`bridge_extension.py`):** alinear `api_upload_scene` con `validar_carpeta_proyecto` + allowlist de extensión de `dashboard.py` (y `servidor.py` restringir CORS).

### B. Problemas que requieren rediseño coordinado (NO parches improvisados)
1. **Arquitectura unificada de Autenticación Local y CORS (`SEC-02` + `OM-01` + `SEC-06` + `SEC-14`):**
   - **Diseño correcto sin romper ningún servicio:**
     - **Capa 1 (Bloqueo inmediato de ataques desde navegador externo, 0 riesgo de rotura):** en `dashboard.py`, `opencode_host.mjs` y `server.js`:
       - Validar `Host` (`127.0.0.1` / `localhost`).
       - Eliminar `Access-Control-Allow-Origin: *`. Permitir únicamente orígenes locales (`http://127.0.0.1:<puerto>`, `http://localhost:<puerto>`) y, **solo en `GET /status` de `:5056`**, aceptar cualquier `Origin` con prefijo `chrome-extension://` (o ID fijado en `config.json`) para que `ai-autopilot.js` nunca se rompa por `"key": null`!
       - En `before_request` para todo `POST`/`PUT`/`DELETE`: si existe `Origin` **o** `Sec-Fetch-Site == "cross-site"` fuera de la whitelist -> `403`. **Además**, rechazar `POST` con `Content-Type` distinto de `application/json` o `multipart/form-data` en rutas JSON (cerrando `OM-01` Simple-Request CSRF sin romper `supervisor_orquestador.py` ni `servidor_ia_flow.py`, porque los clientes Python envían `Content-Type: application/json` sin `Origin`!).
     - **Capa 2 (Token compartido local `work/.studio_local_token`):** generado/persistido con permisos Windows solo-usuario y leído por `dashboard.py`, SPA (vía `window.__STUDIO_TOKEN__` + wrapper `fetch`), `supervisor_orquestador.py` y `opencode_integration.py` — garantizando defensa en profundidad incluso contra procesos o scripts locales.
2. **Endurecimiento de la extensión externa Google Flow (`SEC-04` Flow + `OM-03` + `SEC-11`):**
   - Vive fuera de `yt-fabrica` (`OneDrive\Desktop\veo-automation-extension`) y su `manifest.json` no fija `"key"`. Requiere lote independiente y pruebas manuales en Chrome con Flow real.
3. **Cifrado DPAPI de `youtube_oauth_token.json` (`SEC-07`):**
   - Aunque ningún otro módulo lo lee directamente (verificado), requiere definir claramente migración automática en caliente, fallback de lectura para el token actual y compatibilidad con la Bóveda Nivel 3.
4. **Migración de rutas absolutas a IDs relativos de proyecto (`SEC-13`):**
   - Impacta ~20 rutas y el frontend completo de `dashboard.py`; debe quedar para la modularización futura (Fase P2), no mezclarse con parches urgentes de seguridad.

---

## 5. Pruebas Requeridas ANTES de Modificar el Proyecto (Línea Base Pre-Cambio)

Antes de editar un solo archivo en A2.4, se debe capturar una línea base verificable sin ejecutar renders ni subir videos:
1. **Smoke test de importación y compilación:** `py_compile` en `dashboard.py`, `youtube_oauth.py`, `voz_engine.py`, `flow_integration.py`, `seo_packaging.py`, `supervisor_orquestador.py`, `bridge_extension.py`; `bun build --no-bundle` o chequeo sintáctico en `opencode_host.mjs`, `server.js`, `voicestudio_panel.js`.
2. **Matriz de comunicación en vivo (entorno de prueba o test cliente Flask `app.test_client()`):**
   - `GET /api/ping`, `GET /api/status`, `GET /api/pending-scenes`, `GET /api/contexto-sistema`.
   - Simulación de `POST` desde `supervisor_orquestador.py` (`/api/orquestador/event` con `Content-Type: application/json`, sin `Origin`).
   - Simulación de `GET /callback?error=<script>alert(1)</script>` (evidenciar vulnerabilidad antes -> verificar escape después).
   - Simulación de ataque *Simple-Request CSRF* (`POST /api/project/delete` con `Origin: https://evil.example` y `Content-Type: text/plain`, confirmando rechazo `403` tras el parche).
   - Simulación de *DNS Rebinding* (`Host: evil.example:5055` -> rechazo `403` tras el parche).
   - Simulación en `server.js`: `POST /cleanup?job=sfx` (debe rechazarse `403` sin tocar `remotion/public/sfx/`), `POST /file` > límite y `POST /api/pipeline/run?voice=--badflag`.
   - Verificación específica de **Google Flow**: `GET :5056/status` con `Origin: chrome-extension://testlocalid` -> `200` + `ACAO` coincidente; `POST :5056/generate` con `Origin: https://evil.example` -> `403`.

---

## 6. Lista Final de Recomendaciones Corregidas y Priorizadas (Base para A2.3)

| Prioridad | ID consolidado | Corrección técnica corregida | Tipo | Archivos objetivo |
| :---: | :--- | :--- | :---: | :--- |
| **1 · P0** | `SEC-01` + `SEC-15` | Escapar con `html.escape()` todos los textos en `_render_callback_page()` y enviar `postMessage` a orígenes locales explícitos (`127.0.0.1:5055` y `localhost:5055`), validando `ev.origin` en `dashboard.py:L6084`. | Pequeño | `youtube_oauth.py`, `dashboard.py` |
| **2 · P0** | `SEC-02` + `OM-01` + `OM-02` + `SEC-14` + `SEC-16` | Validar `Host` (`127.0.0.1`/`localhost`) + reemplazar CORS `*` por whitelist por servicio (conservando `chrome-extension://` en `GET :5056/status`) + bloquear `Origin` externo / `Sec-Fetch-Site: cross-site` + rechazar `Content-Type: text/plain` en `POST` JSON + token local compartido (`work/.studio_local_token`) integrado simultáneamente en SPA, `supervisor_orquestador.py` y `opencode_integration.py` + cabeceras `nosniff`/`SAMEORIGIN`/`no-referrer`. | Rediseño coordinado (Lote 1) | `dashboard.py`, `opencode_host.mjs`, `opencode_integration.py`, `server.js`, `supervisor_orquestador.py` |
| **3 · P0** | `SEC-03` + `OM-05` + `SEC-04` (local) | En `server.js`: bloquear carpetas reservadas (`sfx`, `bg_loops`, `music_acts`) en `/cleanup` y `/file`, límite `150 MB` en `/file`, `2 MB` en `readJsonBody`, allowlist de extensiones y regex estricta en `voice`. Endurecer `bridge_extension.py` (`validar_carpeta_proyecto` + allowlist `ext`). | Pequeño | `server.js`, `bridge_extension.py` |
| **4 · P1** | `SEC-05` (quirúrgico) + `OM-04` | Escapar `voicestudio_panel.js:L138-L152`, corregir los sitios realmente sin escape en `dashboard.py` (`L6585`, `L6487`, `L6685`) y validar `^https?://` en `href` (`L5960`, `L6366`). | Pequeño | `voicestudio_panel.js`, `dashboard.py` |
| **5 · P1** | `SEC-09` + `OM-06` + `SEC-13` | Mover `GEMINI_API_KEY` al header `x-goog-api-key` en `voz_engine.py:L458` y añadir `_redact_secrets()` en `dashboard.py:add_log()`, `radar.py`, `video_analyzer.py`, `common.py` y respuestas de error. | Pequeño | `voz_engine.py`, `dashboard.py`, `common.py`, `radar.py`, `video_analyzer.py` |
| **6 · P1** | `SEC-08` + `SEC-10` | Helper anti-SSRF (`https://` + dominios Google/YouTube + IP pública + stream `<= 10 MB`) para miniaturas; validar *magic bytes* y límites en `api_upload_scene` y cota `64 KB` en `api_youtube_oauth_config`. | Pequeño | `flow_integration.py`, `seo_packaging.py`, `dashboard.py` |
| **7 · P1/P2** | `SEC-07` | Cifrado DPAPI retrocompatible en `youtube_oauth.py` para `work/youtube_oauth_token.json` + ACL Windows solo-usuario en `.env` (previa confirmación expresa). | Rediseño acotado | `youtube_oauth.py` |
| **8 · P2** | `SEC-04` (Flow) + `OM-03` + `SEC-06` | Coordinar endurecimiento de la extensión externa (`servidor_ia_flow.py`: restringir `project_path` a `videos/`, `downloadedFile` a `Downloads/`, anti-SSRF en `image_url`, proteger `/v1/chat/completions`, enviar `X-Extension-Key` compartido) — **solo con autorización explícita sobre la carpeta externa de OneDrive**. | Rediseño coordinado externo | `veo-automation-extension/servidor_ia_flow.py`, `dashboard.py` |
| **9 · P2/P3** | `SEC-12`, `SEC-11`, `SEC-17` | Rate-limit ligero en endpoints costosos de IA/TTS; evaluar permisos MV3 solo tras prueba en vivo; decidir destino de `servidor.py` (`:8787`) y `bridge_extension.py`. | Pequeño / Opcional | `opencode_host.mjs`, `dashboard.py`, `servidor.py` |

---

**Estado:** Revisión independiente **Paso A2.2** finalizada sin modificar archivos existentes ni instalar nada. **Detenido a la espera de instrucciones para proceder al Paso A2.3.**
