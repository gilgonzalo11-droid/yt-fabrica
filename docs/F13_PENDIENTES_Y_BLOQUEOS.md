> Documento histórico. Para la ruta de producción actual, consultá [AGENTS.md](../AGENTS.md).

## Estado al cierre local del 30/11/2026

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

### Pendientes que siguen abiertos

Resolver el fallo actual con su evidencia real; completar montaje/QA/empaque sólo si pasan dependencias. No certificar alineación exacta a partir de timestamps estimados. Mantener revisión visual exhaustiva del catálogo, riesgos H/V históricos, derechos M3 y autorización H4 independientes. El objetivo es el primer MP4 real, pero su existencia no equivale a delivery_ready, aprobación comercial ni permiso de publicación. B depende de las condiciones originales de A.

<!-- F13_NARRATIVE_HISTORY -->

---
Registro histórico conservado; los estados vigentes son los de arriba.

# Fábrica 13 — Pendientes y bloqueos

<!-- F13_PHASE7_CONTINUATION_CURRENT -->
## Bloqueos vigentes tras la continuación

| Prioridad | Estado | Acción necesaria |
|---|---|---|
| Crítica A | Dirección Gemini altera una palabra de B02; el esquema restringido a los cinco textos exactos recibe HTTP400 por complejidad. AI_SCHEMA_UNSUPPORTED, sin storyboard promovido | Resolver copia exacta con esquema más compacto y compatible, reproducción real sanitizada y operación acotada; no sustituir texto manualmente ni desactivar gate |
| Obligatoria | A sigue 3/13, sin producción/audio/render/QA/exportación; B no iniciado | Cerrar A antes de evaluar B |
| Editorial | Crítico real omitió garantías; M1 las corrigió en B01/B04, pero selección original conserva promesa de 30 s no acreditada | Packaging/revisión fiel al guion; no reinterpretar metadatos preliminares como evidencia aprobada |
| Proveedor | Flow API viva pero extensión desconectada; Nano Banana/Veo sin coste gratuito acreditado | Restablecer conexión y acreditar coste de la operación antes de generar; no despachar ahora |
| Proveedor | OpenCode discovery real sin allowlist comercial/razonamiento; VoiceStudio retirado | Autorización/documentación por modelo o restauración explícita; no elegir modelos por precio mostrado ni instalar |
| QA | Revisión completa de 79 animaciones/semántica pendiente; dos componentes ampliados por muestreo, cuatro riesgos visuales confirmados | Continuar lotes pequeños, resolución final/entrada/salida/legibilidad, sin aprobar por render exitoso |
| Sonido | Sin mezcla/escucha/voces de episodio; alineación por energía sigue estimada | Verificación real del episodio y marcas exactas acreditadas cuando se exijan |
| Operación | Cuatro servicios en observación; UI visual y estabilidad prolongada sin validar | No equiparar health con producción; conservar modo observación |
| Final | Sin QA del MP4 ni revisión humana del artefacto | Certificación productiva NO; sin publicación |

Resueltos: envoltura del guion reproducida/reparada sin contenido inventado; recuperación del escritor sin regeneración; esquema nativo/STOP/JSON estricto; M1 real PASS; ruta Gemini de dirección acreditada sin fallback; exceso de contexto por metadatos; esquema simple de cinco escenas aceptado; reanudación explícita de dirección y next_stage; h4_approved en recuperación sin cola. 195 + 6 + 3 aprobadas, 111/79/115 intactos. Ninguno de estos resultados cierra el eco B02 ni la complejidad del esquema de literales; el piloto no está certificado.

La autorización adicional requerida por revisión automática fue concedida expresamente para el payload y sus derivados, sólo Gemini y USD 0. No queda una aprobación de egress pendiente dentro de ese alcance. El límite de reparación usado se conserva; nueva ejecución debe responder a un diagnóstico/corrección probados, no a repetición ciega. Evidencias y siguiente acción exacta en FASE7_CHECKPOINT.md.

<!-- F13_PHASE7_PREVIOUS_RECORD -->

---

Registro anterior conservado. Sus estados y cifras describen los bloques anteriores; el estado vigente es el de la continuación de arriba.

# Fábrica 13 — Pendientes y bloqueos consolidados de Fases 0–7

30 de noviembre de 2026. **No certificada para producción ni autonomía integral.** Servicios activos en observación; piloto A parcial; B no iniciado por dependencia. Los bloqueos se conservan aunque otras pruebas pasen. No se inició Fase 8.

| Prioridad | Capacidad / pendiente | Evidencia y condición para continuar |
|---|---|---|
| Obligatoria | Piloto A: guion | `pilot-a.json`: `AI_SCHEMA_INVALID`, faltan `structure_name, blocks`. Descubrimiento y selección conservados, 2/13 etapas. Diagnosticar el contrato con fixtures y validar una corrección antes de otra operación real acotada. El driver agotó su límite local; no resetearlo para llamar a ciegas. |
| Obligatoria | Fundamentación de la idea elegida | La promesa «retomar cualquier tarea en menos de treinta segundos» no está acreditada por las fuentes suministradas. JSON válido no implica aprobación editorial. Revisar promesa, evidencia y crítica antes de producir. |
| Obligatoria | Investigación editorial suficiente | Se consumió un radar cacheado, sin actualización viva. Una entrada heredada declara outlier verificado pese a mediana ausente; revisar la procedencia antes de dar esa métrica por validada. Los dos estudios primarios guardados son investigación preliminar, no una etapa de fact-check completada. |
| Obligatoria | Dirección visual sólo al destino autorizado | La revisión automática rechazó la invocación conjunta porque `direccion_visual` conserva un parámetro Nano Banana. Se excluyó de la ejecución. Demostrar que el adaptador de planificación sólo invoca Gemini elegible y que ninguna producción Flow se despacha al planificar; validar por separado antes de reintentar. |
| Obligatoria | Piloto A completo y revisable | Faltan guion aprobado, dirección, recursos, voz del episodio, sincronización, edición, MP4, QA y paquete. No hay resultado final de 60 s ni intervención humana final aprobada. |
| Condicional | Piloto B de 8–10 minutos | No iniciar hasta que A supere controles obligatorios y exista margen de cuota, RAM y disco. No sustituirlo por fixtures o muestras cortas. |
| Obligatoria para afirmar OpenCode operativo | Modelo comercial/razonamiento autorizado | SDK 2.3.0 vivo; catálogo real 100 entradas, 13 con metadatos gratuitos. Faltan allowlists autorizadas. No se ejecutó generación/rotación real con OpenCode. No ampliar las listas por inferencia ni confundir `free_ready` con autorización comercial. |
| Dependiente del recurso elegido | Flow / Nano Banana / Veo | Bridge conectado, protocolo de identidad vigente y cola vacía. No se acreditó el carácter gratuito de los créditos de generación; llamadas bloqueadas. Pendientes identidad completa, descarga/recuperación reales, referencias maestras y secuencias de hasta 24 escenas. |
| Capacidad declarada bloqueada | VoiceStudio | Ejecutable no encontrado, backend vacío, endpoints del servidor anuncian retirada. Falta un adaptador operativo coherente. No se instaló ni descargó nada. |
| Pendiente | Otros proveedores gratuitos / failover vivo | Groq/OpenRouter y modelos OpenCode no se activaron ni autorizaron mediante suposición. El failover multi proveedor está probado con transporte simulado; no se acredita disponibilidad real de todos. |
| Obligatoria para afirmar precisión por palabra | Alineación automática exacta | La función instalada reparte palabras por energía/duración y pesos de caracteres. Prueba sobre WAV real: diez marcas estimadas, gate exacto las rechaza. No hay reconocimiento ni WordBoundary real validado en esta fase; no llamar exactas a esas marcas. |
| Obligatoria | Revisión visual y animación completa | 474 frames reales H/V y 12 clips de 2,5 s; 350 señales geométricas en 21 componentes. Triage visual grueso de 14 planchas, sin aprobación exhaustiva. Corregir/verificar recortes de YoutubeCommentCard, notas fuera de MiroPostItBoard, anotación XRayLoupeCard y texto central ilegible de OrbitalConceptHub. Distinguir animación intencional de defecto antes de corregir. |
| Obligatoria | Semántica, identidad y recursos | No hay revisión semántica completa de los 79 componentes ni de un MP4 productivo. Los fixtures usan recursos sintéticos, no las imágenes finales de personajes. Faltan continuidad, significado, contraste/legibilidad a resolución final y permisos por artefacto. |
| Obligatoria | Sonido perceptual del episodio | TTS real válido técnicamente no acredita interpretación, inteligibilidad ni equivalencia de voces. Pendientes escucha, voces de personajes, Foley, ducking, música/ambientes, silencio intencional y sincronía sobre el piloto final. Bibliotecas preservadas no equivalen a mezcla productiva aprobada. |
| Obligatoria | QA creativa y gates | Las reparaciones reales de recorte, solapamiento y nivel no cierran controles narrativos/identidad/revisión pendientes. La muestra I-catalog sigue `CORRECTABLE`; otros fixtures quedan bloqueados o pendientes como corresponde. Supervisión real de OpenCode pendiente. |
| Pendiente | Aprendizaje productivo | Memoria de fixtures aislada: cinco entradas y tres éxitos; en esta repetición no cambió el orden propuesto. No se acredita mejora de rendimiento editorial, retención, causalidad ni aprendizaje con audiencias reales. |
| Pendiente | HyperFrames/híbrido en nuevo piloto | Ejecución real demostrada en Fase 5 y píxeles preservados reinspeccionados en Fase 7. No hay render productivo nuevo ni equivalencia universal React/HTML. No forzar esos motores para obtener cobertura. |
| Pendiente | UI y recuperación completa desde dashboard | Host de acceso al navegador indisponible. APIs de salud, creación y lectura reales verificadas; recorrido visual/cancelar/reanudar/acceso al MP4 no completado. `progress.next_stage` puede mostrar dirección mientras preproducción requiere corrección; la lista `needs_correction_stages` conserva el bloqueo. Revisar ese indicador antes de certificar UX. |
| Pendiente | Telemetría contable de modelos | El log mezcla filas del supervisor y del proveedor; algunas filas de etapa atribuyen `local` a un resultado cuyo modelo efectivo es Gemini. Los costes por llamada figuran `null`; no sumar filas como solicitudes físicas ni convertirlos en precios. El coste cero se respalda por facturación deshabilitada, no por esos campos. |
| Pendiente | Recuperación y estabilidad prolongadas | Reinicio real de servidores propios Remotion/dashboard e inicio idempotente aprobados. Cuotas/red/activos corruptos/recursos/cancelación se probaron aislados o simulados. No se realizó corte de red global, corrupción productiva, reboot del equipo ni ensayo 24/7. |
| Pendiente | Analíticas autorizadas suficientes | Dos DB sanas y respaldadas; no se solicitó OAuth adicional. Faltan cohortes/métricas comparables suficientes para validar recomendaciones de audiencia y aprendizaje real. |
| Obligatoria | Integración de duración, formato y escala completa | Hasta 24 escenas estructurales y render H/V de muestras no prueban un episodio de 24 escenas, 1080p, largo y con todos sus contratos. Verificar sobre producción real. |
| Obligatoria final | Certificación y publicación | Mantener «no preparada para producción». Requiere evidencias obligatorias completas y revisión humana del artefacto exacto. No hay publicación ni autorización automática de H4/M3. |

## Resueltos durante Fase 7

- Servicios inicialmente apagados: cuatro endpoints locales vivos, token preservado, POST sin token rechazados y modo de observación probado.
- Gemini TTS: síntesis real de 3,49 s con facturación deshabilitada; Kokoro: síntesis local de 3,768 s sin descargas.
- Omisión de capacidad de razonamiento del Gemini fijo F13: corregida sólo para IDs documentados; desconocidos siguen excluidos y los controles de coste/comercial/contexto permanecen.
- Autorización del payload creativo: el usuario autorizó explícitamente Gemini con coste cero verificado; no autoriza otros proveedores ni publicación.
- Tema del piloto dañado por codificación del shell: corregido a UTF-8 con historial, comparación exacta preservada. La selección posterior pasó.
- Diagnóstico de nuevos rechazos JSON: candidato acotado/redactado y hash retenidos, sin cache/promoción/reintento automático.
- 168 pruebas acumuladas, 6 regresiones y 3 casos SDK aprobados; 111 hashes, 79 componentes y 115 SHA sonoros intactos.

## Próxima acción

Leer el checkpoint y el último error del mismo piloto. Reproducir el rechazo de preproducción con datos aislados y comprobar el contrato que recibe y devuelve el adaptador; la respuesta inválida histórica no se conservó antes de añadir el diagnóstico. No regenerar investigación, selección ni muestras de voz válidas. Tras corregir/verificar el contrato y acreditar el destino de dirección, reanudar únicamente etapas pendientes con un presupuesto explícito acotado. Conservar todos los reportes anteriores y repetir regresiones si cambia runtime. B continúa condicionado a A.
