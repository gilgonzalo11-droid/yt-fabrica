> Documento histórico. Para la ruta de producción actual, consultá [AGENTS.md](../AGENTS.md).

## Arranque y uso al momento de este informe

Desde C:\Users\Usuario\yt-fabrica, iniciar los servicios existentes en observación:

    .venv\Scripts\python.exe -B scripts\f13_services.py start

Abrir http://127.0.0.1:5055. Comprobar servicios con:

    .venv\Scripts\python.exe -B scripts\f13_services.py status

El arranque de observación no inicia trabajos ni recupera colas. A está preparado para revisión humana; no ejecutar aprobación o publicación por inferencia. B está en videos/f13_pilot_b_9min_nota_de_rescate. Tras autorización externa y comprobación de coste cero, usar las etapas existentes de producción y detener antes de la puerta humana. En el runtime existente, run_project_pipeline(project_B, stop_before_human_gate=True) limita el flujo a etapas 1–10; no necesita publicar A. No lanzar el pipeline completo antes de revisar los topes autorizados y sus entradas. No usar drivers históricos de A para B: llevan rutas y operaciones de A fijadas.

Render obligatorio CRF22/concurrency2; QA del MP4 real, revisión semántica ligada a su SHA y regresión completa al cierre. Un estado 10/13 describe entrega audiovisual revisable, no publicación ni aprendizaje. El MP4 largo y su duración sólo se informarán después de producirlos y medirlos.

---
Registro anterior:

## Estado vigente — cierre local verificado, 30/11/2026

**Piloto A: 10/13; QA aprobado para revisión humana.** MP4 1080p/30, 1611 frames, 53,7 s. SHA256 `cdf9cac3ffe87a5dd57a5d1b0b8982f3817036bce0f8941b76d446c96f728718`. No quedan hallazgos obligatorios abiertos en QA. No se declara A 13/13 ni certificación de toda la fábrica.

Se corrigieron desplazamientos interpretados como fracciones cuando el renderer usa puntos porcentuales. El contrato ahora documenta unidades y límites. El preflight rechaza propiedades del director sin compilar y el compilador elimina callbacks retirados. B03 conserva el orden «antes de cerrar, anotá»; se retiraron dos callbacks que tapaban títulos. Render local de las escenas afectadas, detector original sin relajar: cero congelamientos. Audio AAC idéntico por hash de paquetes; M1, investigación y packaging intactos.

Revisiones visual, narrativa, editorial e identidad realizadas por Codex Work sobre este SHA, 55 cuadros decodificados distribuidos por todo el video, escaneo temporal completo y geometría medida del renderer. Alcance explícito: no escucha perceptual continua, no revisión humana, no certificación de los 79 componentes ni nuevo fact-check científico. Advertencias editoriales/de identidad detalladas en qa_creative_reviews.json; no son aprobaciones universales. Derechos esenciales PASS.

Validación de cierre (el primer intento quedó rechazado por intentos de caché del intérprete; evidencia conservada; ejecución posterior con -B, sin relajar la guardia): 228 pruebas + 6 regresiones clásicas + 3 comprobaciones SDK, cero fallos/errores; snapshot productivo intacto. 111 hashes, 79 componentes y 115 SFX preservados. Presupuesto y archivo qa_recovery_state.json originales intactos; la reparación manual autorizada se registra aparte. Proveedores externos nuevos: 0; Flow: 0; coste adicional USD 0. No se activó facturación. No se cambió el modelo de esta sesión.

Pendientes reales: aprobación humana ligada a este MP4, publicación y aprendizaje. Publicación excluida por el usuario. Piloto B 8–10 min no iniciado: depende de controles de A y de guion, dirección y voz propios; no existen esos artefactos aprobados en caché y no hay autorización para nuevas operaciones de proveedor ni para reiniciar presupuestos. No se sustituyó B por un bucle del clip corto.

Evidencia principal: `backups/f13_phase7_20261130/narrative-contract/work-local-completion/final-summary.json`, `promotion.json`, `candidate-signals.json`, `semantic-review.json`; QA actual en el expediente. Los datos inferiores son históricos, no estados actuales.

---
## Histórico conservado (no vigente)

## Bloqueo de autocorrecci?n vigente

QA conserva 18 hallazgos/revisiones requeridas registrados por intervalo, escena y componente en `backups/f13_phase7_20261130/narrative-contract/remaining-defects.json` y CSV. El ciclo devolvi? `BLOCKED: Correction cycle detected; safe strategies exhausted`. No se reinici? ni se ampli? su presupuesto. Los derechos esenciales pasan; las alertas de congelamiento y las revisiones sem?nticas requeridas siguen abiertas. Cuatro servicios HTTP200 en observaci?n, Flow cola0 sin despacho. Hashes de M1 y las tres fuentes originales nuevamente verificados; 111/79/115 intactos. No certificaci?n ni pilotoB.

## Estado vigente — continuación expresamente autorizada

Piloto A **9/13**. Empaque Gemini real validado: SEO y miniatura completos. Se retiraron analíticas privadas innecesarias antes del envío y se escanearon claves sensibles. La autorización de packaging ya está concedida; las menciones anteriores a permiso pendiente son históricas.

MP4 reparado: 1920×1080@30,1611 frames,53,7s; decodificación completa PASS, SHA256 `cdb0ba80aca8ca7df76246907b3787d25741a0285262467681c33e19f7edf3df`. Audio reutilizado, M1 intacto. Primera reparación rerenderizó frames234–1611; el cambio de fondo afectó todas las imágenes, por eso el siguiente render cubrió0–1611. Originales preservados. No se alteró ningún componente protegido.

| Defecto | Causa y responsable | Corrección / estado |
|---|---|---|
| B02 texto de demostración | LiveReframingCard lee nodes, no beforeText/afterText | Propiedades reales; después sustitución Gemini por SceneComparison para evitar prefijo fijo semánticamente incorrecto |
| B03 promesa30s | screen_text creativo heredaba una promesa no respaldada por M1 | Gemini retiró30s; guion sin cambios |
| CTA vacío | OutroEndScreen exige bridgeLabel explícito | Gemini proveyó CTA; chequeo sistémico revalidado |
| Movimientos rechazados | Modelo dio−15 fuera de rango; reconstrucción de duración previa a cola rechazó end_frame | Rechazo preservado; rangos explícitos y reutilización de frames centrales medidos |
| Fondo sin derechos | bg_dopamine sin prueba aplicable | Retirado de timeline; bg_focus VERIFIED con SHA y concesión existente; sin aprobar activos nuevos |
| Encabezado B02 | El productor permit?a16 palabras pero QA admite9 | Encabezado opcional redundante retirado; t?tulos comparativos Gemini conservados; s?lo frames234?516 rerenderizados; productor exige9 palabras |
| Congelamientos/revisiones | QA real conserva defectos y revisiones faltantes | Estado actual por dominio: `{"technical": "PASS", "visual": "NOT_EVALUATED", "animation": "CORRECTABLE", "sound": "PASS", "subtitles": "PASS", "narrative": "NOT_EVALUATED", "editorial": "NOT_EVALUATED", "identity": "NOT_EVALUATED", "resources": "WARN", "provenance": "PASS", "multimotor": "PASS", "final": "PASS"}`; no se ocultan ni se rebajan controles |

Derechos esenciales pendientes: 0. La resolución específica se conserva en licensed-background-proof.json y final-heading-qa.json; no equivale a autorización H4. QA actual **CORRECTABLE**. Pruebas 226+6 regresiones+3SDK sin fallos; 111 hashes/79 componentes/115SFX comprobados. USD0, sin Flow, sin publicación, sin certificación ni pilotoB.

| Etapa | Estado |
|---|---|
| descubrimiento | completado |
| seleccion | completado |
| preproduccion | completado |
| direccion_visual | completado |
| produccion | completado |
| audio | completado |
| sincronizacion | completado |
| montaje | completado |
| control_calidad | requiere_correccion |
| empaquetado | completado |
| aprobacion | pendiente |
| publicacion | pendiente |
| aprendizaje | pendiente |

Siguiente acción: revisar los defectos exactos de final-heading-qa.json; continuar sólo correcciones acreditadas y revisiones semánticas ligadas al SHA del nuevo MP4. No repetir investigación, selección, M1 ni voz. No aprobar congelamientos por una captura aislada. M3/H4 y certificación siguen independientes.

Evidencia: backups/f13_phase7_20261130/narrative-contract/authorized-followup-summary.json. Payload autorizado minimizado, respuestas reales, renders previos y rechazos conservados.

---
Registro histórico anterior:

## Estado vigente — continuación expresamente autorizada

Piloto A **9/13**. Empaque Gemini real validado: SEO y miniatura completos. Se retiraron analíticas privadas innecesarias antes del envío y se escanearon claves sensibles. La autorización de packaging ya está concedida; las menciones anteriores a permiso pendiente son históricas.

MP4 reparado: 1920×1080@30,1611 frames,53,7s; decodificación completa PASS, SHA256 `fe83d636079d1f0f47f7f1145ae3042454460f67a5570e34cd8e6749561f3bb2`. Audio reutilizado, M1 intacto. Primera reparación rerenderizó frames234–1611; el cambio de fondo afectó todas las imágenes, por eso el siguiente render cubrió0–1611. Originales preservados. No se alteró ningún componente protegido.

| Defecto | Causa y responsable | Corrección / estado |
|---|---|---|
| B02 texto de demostración | LiveReframingCard lee nodes, no beforeText/afterText | Propiedades reales; después sustitución Gemini por SceneComparison para evitar prefijo fijo semánticamente incorrecto |
| B03 promesa30s | screen_text creativo heredaba una promesa no respaldada por M1 | Gemini retiró30s; guion sin cambios |
| CTA vacío | OutroEndScreen exige bridgeLabel explícito | Gemini proveyó CTA; chequeo sistémico revalidado |
| Movimientos rechazados | Modelo dio−15 fuera de rango; reconstrucción de duración previa a cola rechazó end_frame | Rechazo preservado; rangos explícitos y reutilización de frames centrales medidos |
| Fondo sin derechos | bg_dopamine sin prueba aplicable | Retirado de timeline; bg_focus VERIFIED con SHA y concesión existente; sin aprobar activos nuevos |
| Congelamientos/revisiones | QA real conserva defectos y revisiones faltantes | Estado actual por dominio: `{"technical": "PASS", "visual": "NOT_EVALUATED", "animation": "CORRECTABLE", "sound": "PASS", "subtitles": "PASS", "narrative": "NOT_EVALUATED", "editorial": "NOT_EVALUATED", "identity": "NOT_EVALUATED", "resources": "CRITICAL", "provenance": "PASS", "multimotor": "PASS", "final": "PASS"}`; no se ocultan ni se rebajan controles |

Derechos esenciales pendientes: 0. La resolución específica se conserva en licensed-background-proof.json y licensed-followup-qa.json; no equivale a autorización H4. QA actual **CRITICAL**. Pruebas 225+6 regresiones+3SDK sin fallos; 111 hashes/79 componentes/115SFX comprobados. USD0, sin Flow, sin publicación, sin certificación ni pilotoB.

| Etapa | Estado |
|---|---|
| descubrimiento | completado |
| seleccion | completado |
| preproduccion | completado |
| direccion_visual | completado |
| produccion | completado |
| audio | completado |
| sincronizacion | completado |
| montaje | completado |
| control_calidad | requiere_correccion |
| empaquetado | completado |
| aprobacion | pendiente |
| publicacion | pendiente |
| aprendizaje | pendiente |

Siguiente acción: revisar los defectos exactos de licensed-followup-qa.json; continuar sólo correcciones acreditadas y revisiones semánticas ligadas al SHA del nuevo MP4. No repetir investigación, selección, M1 ni voz. No aprobar congelamientos por una captura aislada. M3/H4 y certificación siguen independientes.

Evidencia: backups/f13_phase7_20261130/narrative-contract/authorized-followup-summary.json. Payload autorizado minimizado, respuestas reales, renders previos y rechazos conservados.

---
Registro histórico anterior:

<!-- F13_NARRATIVE_CURRENT -->
## Estado vigente — contratos narrativos, 30/11/2026

**Piloto A: 8/13. Fase 7 parcial, sin certificación productiva. Piloto B no iniciado.**

El guion M1 v2 conserva literalmente sus 120 palabras y cuatro hashes canónicos originales. Gemini genera decisiones y referencias; Python recupera texto, orden, personaje, versión y hashes, y conserva el contrato interno estricto. La comprobación real aceptó el esquema externo y produjo un storyboard trazable. El guion/investigación/selección no se regeneraron.

Audio Gemini TTS real: cinco bloques, originales/checkpoints conservados. La toma de 43,37 s incumplía el mínimo vigente de 48 s. Su velocidad ~166 palabras/min excedía la ficha vocal preexistente (138, rango 122–154); procesamiento local acotado de tempo produjo 52.1 s y duración PASS, sin cambiar texto ni añadir silencio. Las marcas remapeadas siguen siendo estimadas, no alineación exacta. Sin fallback de proveedor.

Segundo defecto comprobado: Flow obligatorio dentro de motion-only, antes ocultado por el override de medio. Montaje lo rechazó. Se reforzó el productor/adaptador y se intentó una reparación Gemini limitada a campos visuales incompatibles, conservando el resto de decisiones y estilo mediante validación. Sus resultados reales y fallos quedan en `narrative-contract/`; no se promueve ninguna respuesta rechazada.

También la corrección usa un contrato externo de parche: sólo referencias y campos visuales autorizados con propiedades explícitas. Python conserva motor, estilo y decisiones congeladas y luego valida el contrato completo. Así no se exige al modelo que copie datos inmutables durante una reparación. El primer intento de reparación completa se conserva como fallo, no como evidencia aprobada.

**Verificación:** 224 pruebas + 6 regresiones + 3 SDK; fallos 0, errores 0. Snapshot productivo intacto: True. Inventario: 111 hashes protegidos, 79 componentes y 115 SFX; cambios protegidos 0, componentes 0, SFX 0. No se modificó `fabrica.py`, no instalaciones, no publicación, coste adicional USD 0.

MP4 en disco: True; QA report: True; SEO: False; miniatura: False. La existencia por sí sola no acredita calidad ni aprobación comercial.

**Primer MP4 real verificado:** `videos/20261130_130809_concentraci_n_c_mo_dejar_una_nota_para_ret/video_final_1080p.mp4`, 1920×1080@30, H.264/AAC, 1611 frames,53,7s de video,6.295.955 bytes. Decodificación completa PASS. Flags reales en `render-process.json`: CRF22/concurrency2. Temporales del job eliminados tras verificación. Evidencia `media-audit.json`, seis frames y 15 capturas geométricas del mismo renderer. Son muestras; no equivalen a revisión continua completa.

QA actual **CRITICAL**: técnica, sonido, subtítulos y contrato multimotor PASS; congelamientos CORRECTABLE; revisiones semánticas requeridas pendientes; derechos BLOCKED. La inspección de muestras confirmó texto de demostración ajeno en B02 y cabecera30s sin respaldo en B03 (`media-review/observations.json`). El chequeo sistémico exige CTA explícito ausente. El ciclo existente bloqueó regeneración automática por defectos permanentes; no se cambió esa política. El adaptador QA ahora expone `QA_BLOCKED` y razones concretas; ya no pierde el diagnóstico con 'no produjo salida válida'.

**Bloqueo adicional de empaque:** una primera respuesta Gemini dio1 candidato frente a3 exigidos. Reproducción aislada y esquema nativo min/maxItems=3 implementados; validador interno intacto. La revisión automática rechazó el siguiente envío porque la autorización registrada no incluía el payload específico de packaging. No hubo solicitud posterior al rechazo ni marcador de ejecución del comando rechazado. Payload exacto preparado localmente: `narrative-contract/gemini-packaging-payload.json`, SHA256 `8a5adcd38c4ddd86f03d6c8ac51b5050f02756913e76a5752fac1f6cfe061c52`. Contiene tema, investigación, guion, identidad REINICIA, métricas heredadas, extractos de skills y contrato; sin credenciales. Requiere autorización explícita antes del egress a Gemini.

Servicios: cuatro HTTP200; dashboard recargado propio/ocioso en observación, sin despacho automático, API coherente con disco. Flow puente conectado según estado actual, cola0; no se generaron recursos de Flow. El campo ui_mode=edge-tts es UI histórica y no representa el proveedor real del episodio (Gemini TTS).

| Nº | Etapa | Estado real |
|---|---|---|
| 1 | descubrimiento | completado |
| 2 | seleccion | completado |
| 3 | preproduccion | completado |
| 4 | direccion_visual | completado |
| 5 | produccion | completado |
| 6 | audio | completado |
| 7 | sincronizacion | completado |
| 8 | montaje | completado |
| 9 | control_calidad | requiere_correccion |
| 10 | empaquetado | requiere_correccion |
| 11 | aprobacion | pendiente |
| 12 | publicacion | pendiente |
| 13 | aprendizaje | pendiente |

Bloqueos actuales: control_calidad: animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; animation/unexpected_freeze: CORRECTABLE; resources/existing_systemic_qa: CRITICAL; visual/semantic_review: NOT_EVALUATED; narra; empaquetado: Lista fuera del contrato.

**Siguiente acción:** Obtener autorización explícita para el payload gemini-packaging-payload.json (SHA256 8a5adcd38c4ddd86f03d6c8ac51b5050f02756913e76a5752fac1f6cfe061c52); después reanudar sólo empaque, comparando system/prompt/schema con ese payload antes de cualquier envío. QA sigue crítico: corregir texto de demostración B02, promesa 30s B03 y CTA, revalidar congelamientos y revisiones semánticas ligadas al MP4; acreditar derechos sin inventar aprobación. Leer el fallo actual y su candidato íntegro; corregir sólo la incompatibilidad acreditada, conservar M1/voz/checkpoints y presupuestos, probar antes de una nueva operación con etiqueta exclusiva. No repetir etapas válidas ni limpiar marcas .started; no iniciar B ni publicar.

Evidencia principal: `backups/f13_phase7_20261130/narrative-contract/final-summary.json`, `diagnosis.json`, `downstream-audit.json`, operaciones inmutables y `live-audit.json`. Backups previos: 33 archivos, hashes comprobados. Fuentes y pruebas modificadas inventariadas en `changed-files.json`.

### Recuperación operativa

Leer primero `final-summary.json`, el expediente real y cada `.started.json`. Las etiquetas consumidas no se reejecutan ni se eliminan para abrir cuota. `scripts/f13_phase7_narrative.py` conserva entradas y verifica proveedores; la política sigue Gemini-only, cero reintentos técnicos textuales, USD 0 y facturación deshabilitada. No ejecutar `fabrica.py` ni el reporter anterior que fija 195 pruebas/3 de 13. Validación aislada: `.\.venv\Scripts\python.exe -B tests/run_f13_phase7_validation.py`; no ejecutarla simultáneamente con mutaciones productivas.

El pacing local sólo corrige tomas fuera del rango de la ficha vocal y falla si exige un factor fuera de 0,8–1,25. Guarda originales/checkpoints, derivados medidos y procedencia; no se usa para rebajar el mínimo de duración. El render conserva CRF22/concurrency2. No instalar ASR, cambiar voz/proveedor, aprobar QA ni publicar para sortear un gate.

<!-- F13_NARRATIVE_HISTORY -->

---
Registro histórico conservado; los estados vigentes son los de arriba.

# Fábrica 13 — Manual operativo

<!-- F13_PHASE7_CONTINUATION_CURRENT -->
## Operación vigente tras la continuación

A conserva el mismo expediente, guion versión 2 y tres etapas completas. Dirección queda requiere_correccion porque Gemini sigue alterando B02 después de una reparación acotada. La ruta Gemini está autorizada/acreditada; no confundir ese defecto con falta de consentimiento. No ejecutar producción/audio/render ni iniciar B hasta resolver la dependencia.

Comprobaciones locales sin generación:

```powershell
.\.venv\Scripts\python.exe -B scripts/f13_services.py status
.\.venv\Scripts\python.exe -B scripts/f13_phase7_continuation_audit.py
.\.venv\Scripts\python.exe -B scripts/f13_phase7_integrity.py
.\.venv\Scripts\python.exe -B tests/run_f13_phase7_validation.py
```

Los MP3 protegidos pueden requerir lectura ampliada del entorno; no excluirlos del hash. Arranque/apagado se conserva en el manual histórico siguiente: usar sólo el lifecycle fijo en modo observación, comprobar job.running=false y propiedad del PID antes de parar. En esta continuación sólo se recargó el dashboard propio ocioso. No usar arranque normal para recuperar colas antiguas.

`scripts/f13_phase7_resume.py` es un driver acotado del mismo expediente: sus operaciones consumidas tienen marcas `.started.json` exclusivas y no se repiten. El script original `f13_phase7_pilot.py` sigue con su límite anterior; no borrar marcas, backoffs ni historial. Las etiquetas direction-v1/v2/v4 no representan solicitudes creativas: fueron errores/relectura locales.

Recuperación: comparar direction-events.json con el guion canónico; probar una restricción de eco exacto compatible con el proveedor antes de una nueva operación identificada y limitada. `_retry_ai` es una intención explícita del orquestador, se retira antes de llamar al handler y no evita el presupuesto/cooldown del router. La caché exige contrato/esquema/fuentes/ruta; recuperaciones exigen SHA y STOP. Una respuesta inválida nunca se presenta como storyboard utilizable.

El campo llm_allowed_providers del expediente contiene sólo google_gemini; se aplica también al editor M1. llm_max_technical_retries=0 reduce el presupuesto técnico. No retirar restricciones para producir. El target Nano Banana de prompts no autoriza generar con Flow, que además informa extensión desconectada. OpenCode tiene catálogo, pero no listas comerciales autorizadas; VoiceStudio anuncia retirada. Reutilizar probes Gemini/Kokoro y su evidencia, sin síntesis repetidas.

Revertir sólo fuentes verificadas contra continuation/manifest.json, con servicios propios ociosos. Restaurar el código no autoriza sobreescribir expediente/DB/memoria/colas. Revisar cambios y reconciliar esos estados por separado. El guion original y todos los rechazos se preservan. No hay assets temporales nuevos de render para limpiar.

<!-- F13_PHASE7_PREVIOUS_RECORD -->

---

Registro anterior conservado. Sus estados y cifras describen los bloques anteriores; el estado vigente es el de la continuación de arriba.

# Fábrica 13 — Manual operativo

Fecha de verificación: 30 de noviembre de 2026. Estado: activación local de observación; producción integral todavía bloqueada. Consultar `FASE7_CHECKPOINT.md`, `F13_PENDIENTES_Y_BLOQUEOS.md` y la matriz antes de reanudar.

## Arranque y apagado controlados

En PowerShell, desde `C:\Users\Usuario\yt-fabrica`:

```powershell
.\.venv\Scripts\python.exe -B scripts/f13_services.py status
.\.venv\Scripts\python.exe -B scripts/f13_services.py start
```

El comando reutiliza Bun, Python, el bridge Flow y los servidores existentes. No instala paquetes. Usa el token local existente sin imprimirlo ni sustituirlo. Abre servicios en segundo plano sin ventanas. El dashboard queda en `http://127.0.0.1:5055`; los otros puertos son 5050 Flow, 5056 OpenCode y 5058 render.

`start` aplica `F13_OBSERVE_ONLY=1`: el supervisor mide conectividad y mantiene su heartbeat, sin reparar proyectos, recuperar colas, despachar renders/Flow, invocar AI Doctor ni actualizar tendencias automáticamente. Las etapas lanzadas explícitamente por el operador conservan sus propios controles y pueden llamar a sus proveedores autorizados. Este modo no es una autorización general para producir.

```powershell
.\.venv\Scripts\python.exe -B scripts/f13_services.py stop --service dashboard
.\.venv\Scripts\python.exe -B scripts/f13_services.py stop
```

Antes de detener un servicio, comprobar que no tenga trabajos activos. El registro `work/f13_service_activation.json` identifica procesos propios por PID, línea de comando y fecha de creación. El apagado rechaza procesos ajenos o identidad incierta. No usar `taskkill /IM`, cerrar todos los Chrome ni borrar colas para diagnosticar. El arranque clásico sigue teniendo su comportamiento anterior y puede recuperar trabajos; no usarlo como sustituto del arranque de observación durante esta validación.

## Uso del dashboard existente

Conservar sus tres secciones y diez perfiles especialistas. Crear un expediente F13, indicar tema, duración y opciones existentes; revisar el modo de operación y la política USD 0 antes de iniciar. Consultar etapa, errores, progreso real y controles de pausa/cancelación/reanudación del propio expediente. No interpretar «servicio conectado», «modelo gratuito descubierto» ni «render terminado» como aprobación del video.

La creación del piloto A mediante la API del dashboard fue real. La navegación visual por botones no pudo verificarse porque el host de acceso al navegador estaba indisponible. La validación de interfaz completa sigue pendiente. La API impone un mínimo de un minuto al crear: el piloto usa 60 segundos objetivo, no un video final medido.

Los artefactos canónicos son `expediente.json`, `proyecto.json`, `f13_context.json`, investigación, idea, guion, storyboard, timeline, ledger de motores, audio, subtítulos y reportes QA. El índice permite localizar expedientes; no debe reemplazar su contenido ni inventar etapas completas. Un expediente bloqueado puede conservar etapas previas válidas.

## Proveedores y presupuesto

Gemini textual: autorizado para el tema, fuentes públicas y guion del nuevo piloto A. El adaptador comprueba proyecto/clave y `billingEnabled=False` antes de generar. Si la comprobación falla, la cuota está en espera o no existe una ruta elegible, mantener el bloqueo. La autorización no elimina contexto mínimo, JSON, razonamiento, uso comercial ni presupuesto del router. No introducir claves en URLs o logs.

Gemini TTS y Kokoro produjeron muestras reales guardadas en `backups/f13_phase7_20261130/providers/`. Reutilizarlas para comprobaciones; no regenerarlas. VoiceStudio no está instalado y los endpoints del servidor anuncian su retirada: conservarlo como bloqueado hasta restauración explícita del adaptador. No descargar modelos para conseguir una prueba favorable.

OpenCode tiene SDK y descubrimiento real, pero faltan listas comerciales/razonamiento autorizadas. No rellenarlas con modelos elegidos por su precio mostrado. Flow está conectado; Nano Banana/Veo permanecen sin pruebas de generación porque no se acreditó que los créditos fueran gratuitos. No ejecutar su producción hasta comprobar coste cero para la operación concreta.

## Render y QA

Usar los motores y contratos ya presentes. Respetar CRF 22, concurrencia 2, un único conjunto de dependencias raíz y el límite de escenas existente. Comprobar disco/RAM antes del render largo y ejecutar un solo lote pesado a la vez. No crear otro `node_modules` ni forzar un motor sin necesidad narrativa.

La ruta clásica de ensamblaje descrita en `AGENTS.md` utiliza `build_video.py --job <job> --voice reinicia`; no confundirla con completar un expediente F13. Para F13, seguir las etapas existentes del supervisor y el ledger solicitado/seleccionado/ejecutado. Un fallback debe quedar visible.

Verificar MP4 con decodificación, dimensiones, reloj, duración, audio, subtítulos, recursos y hashes. La QA geométrica mide glifos; no acredita identidad, semántica ni inteligibilidad. La alineación por energía es una estimación, aunque tenga una marca por palabra. Los controles obligatorios pendientes impiden aprobar.

La autocorrección conserva checkpoint, timeline anterior, candidato, hashes, revalidación y rollback. No cambiar umbrales ni marcar revisión humana para desbloquear. Las reparaciones seguras son un subconjunto acotado: cuando se agotan, preservar el expediente y diagnosticar.

Para assets temporales de un job Remotion clásico: tras verificar el MP4, usar el endpoint autenticado de cleanup para ese job o eliminar únicamente su directorio comprobado dentro de `remotion/public`. No borrar evidencias de QA, recursos válidos del expediente, trabajos históricos ni la biblioteca compartida.

## Diagnóstico y recuperación

1. Consultar `scripts/f13_services.py status`, logs propios en `work/f13_service_logs/` y el heartbeat del orquestador. HTTP 200 no prueba generación ni calidad.
2. Revisar el error concreto del expediente y `f13_context.json`. Nuevos rechazos de esquema conservan un preview acotado y redactado del candidato; no se promueve ni se cachea como válido.
3. Respetar `Retry-After`, presupuesto central persistente, locks y single-flight. No borrar cooldowns ni reiniciar el contador para vencer una cuota.
4. Reutilizar recursos con hashes válidos. Un cambio de entrada, guion, modelo o código debe invalidar sólo la evidencia dependiente correspondiente.
5. En interrupciones de QA, recuperar desde checkpoints dentro del propio expediente y con hashes válidos. Una revisión externa posterior impide restauración automática ciega.
6. Para revertir código, comparar `backups/f13_phase7_20261130/manifest.json` y `changes.json`, detener sólo servicios propios cuando estén libres y restaurar la fuente verificada desde `original/`. No restaurar DB, memoria, índices o colas antiguos sobre trabajo activo sin reconciliación.

Los dos SQLite iniciales tienen copia y `quick_check=ok`. Las pruebas sintéticas usan estado, memoria y DB aislados. Nunca importar ese aprendizaje como evidencia de rendimiento editorial real.

## Reanudación del piloto y validación

Piloto A: `videos/20261130_130809_concentraci_n_c_mo_dejar_una_nota_para_ret`. Descubrimiento y selección válidos estructuralmente; preproducción bloqueada por esquema. La promesa editorial elegida necesita fundamentación y revisión: no está aprobada por el mero JSON válido. No crear otro piloto para ocultar este fallo.

`scripts/f13_phase7_pilot.py` quedó limitado tras cuatro ejecuciones creativas; no seguirá consumiendo cuota al repetirse por accidente. Antes de reanudar, diagnosticar el rechazo, validar una corrección con datos aislados y planificar una nueva operación acotada preservando el historial. La dirección visual se excluyó de ese comando por revisión automática; acreditar su ruta sólo Gemini antes de ejecutarla. No iniciar B hasta que A supere sus controles obligatorios.

```powershell
.\.venv\Scripts\python.exe -B tests/run_f13_phase7_validation.py
.\.venv\Scripts\python.exe -B scripts/f13_phase7_catalog_report.py
```

La primera orden ejecuta pruebas aisladas y lee activos protegidos; el entorno puede pedir autorización para algunos MP3. La segunda revalida hashes y geometría de capturas ya existentes sin generar contenido externo. Para recuperar un catálogo interrumpido existe el runner secuencial `scripts/f13_phase7_catalog.mjs`; requiere el directorio de evidencia con inventario/props/fixtures válidos y reusa capturas verificadas.

Los MP4 cortos de catálogo y las muestras de reparación son fixtures privados. No sustituyen los pilotos ni autorizan publicación. La revisión humana final ligada al artefacto sigue siendo necesaria; no hay publicación automática ni Fase 8 iniciada.
