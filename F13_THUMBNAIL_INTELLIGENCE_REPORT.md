# F13 · Inteligencia editorial y promesas de miniatura

Fecha: 25 de noviembre de 2026, Argentina. Estado: **propuestas locales terminadas, pendientes de aprobación humana**.

[Abrir galería comparativa](work/f13_editorial_review_20261125/index.html) · [Comparativa del episodio real](work/f13_editorial_review_20261125/concentration_before_after.png) · [Cinco temáticas](work/f13_editorial_review_20261125/editorial_gallery.png) · [Manifiesto](work/f13_editorial_review_20261125/manifest.json).

## Alcance y límites del resultado

Se extendió la arquitectura existente. La nueva capa analiza estructura narrativa, enunciados, negaciones, conectores causales, contrastes y la relación problema–respuesta. Cada conclusión lleva evidencia textual y ubicación en el JSON. No utiliza un modelo de lenguaje ni servicios externos: **es un analizador narrativo extractivo con reglas conservadoras, no comprensión semántica general**. La ironía, los referentes implícitos, las paráfrasis complejas y la veracidad científica requieren revisión. Cuando no encuentra respaldo, marca desconocido o bloquea la propuesta.

La mejora demostrada es de trazabilidad, control de promesas y aislamiento. **No se ha demostrado una mejora de CTR ni se ha entrenado una predicción de rendimiento.**

## Arquitectura inspeccionada y conservada

| Componente existente | Función encontrada | Extensión realizada |
|---|---|---|
| `thumbnail_copy_director.py` | Extraía contexto, generaba candidatas, evaluaba siete ejes, elegía tres enfoques y dirigía tipografía | Construye brief y audiencia antes de elegir; valida evidencia; utiliza la rúbrica editorial de cinco dimensiones; conserva evaluación anterior por separado |
| `thumbnail_semantic_art_director.py` | Siete universos semánticos y síntesis personalizada, materiales, paletas y estilos por slot | Recibe la promesa elegida, conflicto, emoción, composición, evidencia y restricciones canónicas por slot |
| `thumbnail_typography_director.py` | Composición cinematográfica local, geometría facial y evaluación móvil | Conserva el motor y expone la promesa editorial que guía su directiva; se vuelve a resolver la directiva tras la entrega al director de arte |
| `thumbnail_engine_f13.py` | M1/M2/M3, referencias, previews, métricas visuales y manifiestos externos | Propaga evidencia, alineación, evaluación y brief de arte; elimina la promoción automática de previews a `miniatura_final.png`; no oculta un fallo editorial con texto estático |
| `publishing_manager.py` | Paquete SEO, selección humana y publicación explícita | Adjunta evaluación editorial y detecta un título modificado que requiere nueva alineación; no se ejecutó publicación |
| `copy_registry.json` | Propuestas, decisiones, publicación y CTR histórico | Extensión compatible mediante `editorial_history`, `editorial_measurements` y `editorial_learning_events`, sin sustituir datos existentes |

Los evaluadores visuales originales, galerías anteriores, identidad del Trío, originales descargados y selección humana se conservan. La implementación anterior se puede invocar con `editorial=False` en `generate_copy_proposals()` y `generate_thumbnail_concepts()`.

Un guion incompleto puede seguir explorándose en modo anterior; el modo editorial no inventa tres promesas para aparentar que pasó la validación.

## Módulos y artefactos nuevos

- [`thumbnail_editorial_intelligence.py`](thumbnail_editorial_intelligence.py): 12 dimensiones, evidencias con JSONPath, relaciones narrativas, integración de conceptos y entrega a arte. Utilidad de escritura atómica con backup SHA-256 antes de sobrescribir artefactos.
- [`thumbnail_audience_intelligence.py`](thumbnail_audience_intelligence.py): observaciones locales, hipótesis explícitas, mediciones, comparación por cohortes y aprendizaje revisable.
- [`thumbnail_promise_alignment.py`](thumbnail_promise_alignment.py): respaldo de la frase, complementariedad, repetición, ambigüedad, negaciones, cifras y rúbrica 25/25/20/15/15.
- [`thumbnail_editorial_brief.json`](thumbnail_editorial_brief.json): brief del episodio real; cada carpeta de la galería tiene su brief, audiencia, propuestas completas y evaluación visual.
- [`scripts/build_thumbnail_editorial_gallery.py`](scripts/build_thumbnail_editorial_gallery.py): regeneración reproducible en una carpeta nueva; bloquea llamadas de red dentro del proceso.
- [`scripts/rollback_thumbnail_editorial.py`](scripts/rollback_thumbnail_editorial.py): verifica backup, ensaya recuperación temporal y permite restauración controlada.

## Evidencia del episodio de concentración

Fuente: `videos/20261124_181325_por_qu_ya_no_pod_s_concentrarte_m_s_de_die/guion_estructurado.json`.

| Dimensión | Evidencia y tratamiento |
|---|---|
| Tema | `idea.tema`: pérdida de concentración y ajuste de enfoque |
| Tesis | Bloque de explicación: el residuo de atención al cambiar de una tarea a un estímulo rápido |
| Problema | `idea.problema` y apertura: tomar el celular automáticamente y saltar entre pestañas |
| Conflicto | Oferta de El Mañana: mirar un mensaje treinta segundos y enfocarse después |
| Causa | Se conserva el pasaje explicativo y su condición; no se reduce a una palabra como «dopamina» |
| Consecuencia | El contraste describe acumulación de desorden mental y cansancio; el conector «por eso» vincula causa y efecto |
| Transformación | Protocolo narrado: retirar teléfono, dejar una pestaña y trabajar doce minutos continuos |
| Emoción | Intención declarada en `objetivo_emocional`; no emoción observada en el público |
| Sorpresa | Contraste/revelación del guion, clasificado como hipótesis editorial |
| Momento visual | Acción declarada en un bloque de conflicto, con coordenadas y evidencia |
| Audiencia | Público declarado en `idea.audiencia`; no se convierte en demografía medida |
| Diferencial | `idea.angulo_diferencial`; no se afirma exclusividad frente al mercado sin investigación |

El hash del guion en el brief corresponde al JSON normalizado y ordenado. Los backups de archivos utilizan SHA-256 de bytes exactos.

El filtro descarta `30 SEGUNDOS | 12 MINUTOS`: ambas cifras existen, pero su coexistencia no demuestra ese contraste causal. También rechaza extraer `TE CUESTA 30 SEGUNDOS` de «te cuesta mucho más que treinta segundos», invertir causa y efecto y quitar una negación para fabricar un beneficio.

## Promesas, selección y evaluación

Se reutiliza la generación del director de copy. Se enriquece y evalúa cada candidata antes de M1/M2/M3, sin duplicar otro generador de frases. Se exploran las diez familias solicitadas con su campo y evidencia; una familia sin respaldo queda `unknown_do_not_invent`.

La selección penaliza frases similares, enfoques repetidos y propuestas apoyadas en el mismo bloque. Si no hay diez conceptos, tres enfoques y tres ideas diferentes, registra necesidad de revisión; si faltan candidatos seguros para los slots, detiene la generación editorial.

| Temática | Conceptos evaluados | M1 | M2 | M3 |
|---|---:|---|---|---|
| Concentración real | 39 | LA EXCUSA DE 30 SEGUNDOS · conflicto · **81** | IMPUESTO / DISEÑÁ ENTORNO · contraste · **84** | 12 MINUTOS HOY · urgencia · **76** |
| Entusiasmo 3 AM | 17 | EUFORIA DE LAS 3 AM · identificación · **80** | PLANES MADRUGADA / PASO DESPERTAR · contraste · **75** | DOPAMINA PRESTADA · dolor oculto · **78** |
| Perfeccionismo | 30 | BAJÁ LA VARA A PROPÓSITO · identificación · **80** | PERFECCIÓN QUIETA / BORRADOR FEO · contraste · **83** | MIEDO DISFRAZADO DE ORDEN · dolor oculto · **84** |
| Compras impulsivas | 18 | COMPRAS DE MEDIANOCHE · identificación · **73** | CARRITO IMPULSIVO / 24 HORAS · contraste · **87** | ALIVIO DE 5 MINUTOS · curiosidad · **81** |
| Terror / Halloween | 12 | SILENCIO MORTAL · conflicto · **75** | PASILLO OSCURO / PUERTA ABIERTA · contraste · **83** | NO MIRES ATRÁS · revelación · **87** |

Total: **116 candidatas evaluadas**, incluidas las descartadas; **15 previews**. Las cinco temáticas incluyen el episodio real, como en la galería original. Las otras cuatro usan los guiones sintéticos de validación existentes; no son episodios publicados ni evidencia de preferencias del canal.

La rúbrica suma relevancia 25, curiosidad 25, claridad 20, diferenciación 15 y credibilidad 15. `legacy_heuristic_score_0_100` y `legacy_copy_axes` conservan la lectura del evaluador anterior. La predicción experimental y el rendimiento de YouTube permanecen `null`.

### Evaluación visual y diferencias respecto de antes

Se reutilizaron los originales locales de concentración, sin cambiar personajes ni crear imágenes externas. En las otras temáticas se utilizó el previsualizador procedural existente. La galería «antes» se conservó desde el artefacto histórico real; los recortes de comparación no se hicieron pasar por una regeneración anterior.

- **M1 concentración:** pasa de «BLOQUE DE 12 MINUTOS» a la tentación concreta de «LA EXCUSA DE 30 SEGUNDOS», coherente con el gesto hacia el teléfono.
- **M2 concentración:** combina costo y respuesta. «IMPUESTO» sigue siendo una metáfora que necesita el título y la escena para contextualizarse; no hay prueba de que supere la frase anterior.
- **M3 concentración:** cambia a una acción temporal respaldada por el cierre. **La expresión cansada del arte conservado puede comunicar peor esa solución que la anterior metáfora «IMPUESTO SILENCIOSO». Requiere revisión humana; no se declara superior por ser nueva.**
- La compactación de madrugada («PLANES MADRUGADA / PASO DESPERTAR») resulta telegráfica; conviene revisarla editorialmente aunque pase legibilidad.
- Las frases sobre neuropsicología se tratan como afirmaciones del guion. La capa no certifica científicamente «dopamina prestada» ni otros enunciados.

La evaluación automática a 168×94 arroja 100 en concentración, madrugada y compras; 97 en M2 de perfeccionismo; 89 en M2 de terror; 100 en las restantes. No equivale a una prueba humana de lectura. Se inspeccionó visualmente la lámina completa y las vistas grandes M1/M3 reales; no se observaron recortes de titulares en la lámina. Las alertas semánticas anteriores se mantienen aunque el evaluador técnico no marque problemas.

## Audiencia y aprendizaje

Se leyó `work/channel_studio_28d.json`, ventana 2026-10-28 a 2026-11-25. Se conserva ruta, hash, ventana y alcance agregado del canal. **Esos agregados no permiten atribuir rendimiento a estas miniaturas.** No se consultaron APIs.

Si existe `youtube_comments.json` dentro del episodio, la capa puede incorporar sus textos y posición de origen, omitiendo campos de autor, avatar e identificadores. Un comentario se registra como observación individual, no como preferencia representativa. Sin evidencia suficiente, problemas, deseos, frustraciones, curiosidades y objeciones siguen siendo hipótesis; el nivel de conocimiento queda desconocido.

`record_measurement()` conserva impresiones, CTR como fracción 0–1, vistas, retención inicial, duración media, tráfico, título, hash de miniatura, concepto, estilo, publicación, ventana, cohorte y segmento. Las métricas ausentes deben declararse `null`; no se estiman clics a partir de vistas. Es una API para incorporar registros suministrados de Analytics, no un verificador externo de su origen.

`compare_measurements()` agrupa por tema/formato declarados, segmento, tráfico, edad de publicación y duración de ventana. Las muestras repetidas de un mismo video no cuentan como videos independientes. No activa pesos automáticamente. Conserva posibles factores de confusión: título, composición de audiencia, exposición, estilo y contenido.

Se mantienen como mínimo **8 videos independientes por enfoque, 1.000 impresiones por video y dos enfoques comparables**. No se aplican a esta capa los priors históricos sin contexto. `review_learning()` permite, tras revisión humana explícita y muestra suficiente, un desempate acotado a ±2 para una cohorte exacta; `revoke_learning()` lo retira conservando eventos y mediciones. Sin cohorte explícita o muestra válida no se aplica. **No se activó ningún ajuste en este trabajo.**

El registro principal quedó intacto. Las propuestas de esta revisión se escribieron en `work/f13_editorial_review_20261125/copy_registry_review.json`, partiendo de una copia del registro existente. La integración normal está preparada para añadir sus nuevas secciones al registro principal cuando se use el flujo F13.

## Validación

- **20 pruebas nuevas aprobadas:** tesis y conflicto; evidencia; desconocidos; negación; inversión causal; comparadores numéricos; título; rúbrica; diversidad; aislamiento; audiencia; comentarios; arte y tipografía; modo anterior; historial; mediciones; red bloqueada; protección de final; referencias; activación/revocación de aprendizaje.
- **28 pruebas de regresión existentes ejecutadas:** 25 pasaron en la primera ejecución. Se corrigió el reconocimiento de contrastes compactados que afectaba dos casos; ambos pasaron al repetirse. El tercer caso usaba un único bloque incompleto: se actualizó su contrato para exigir revisión en modo editorial y verificar que el modo anterior siga disponible; también pasó. El cambio de ese test está respaldado y es deliberado, no una eliminación de la comprobación.
- Las 15 previews se renderizaron con el compositor existente, se evaluaron a tamaño móvil y quedaron enlazadas con evidencia y justificación. Se compararon sus textos con una generación posterior del código actualizado: coinciden en las cinco temáticas.
- **122 archivos protegidos sin cambios**, incluidos los enumerados por la auditoría anterior, fuentes de render, originales y miniaturas definitivas. Registro original también intacto.
- **Rollback ensayado en temporal:** siete archivos restaurados y verificados byte a byte por SHA-256.

Comandos locales:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_f13_editorial_intelligence.py -v
.\.venv\Scripts\python.exe scripts/rollback_thumbnail_editorial.py
.\.venv\Scripts\python.exe scripts/build_thumbnail_editorial_gallery.py --output work/otra_revision_nueva
```

## Backup y recuperación

Snapshot: [`backups/pre_f13_editorial_20261125_012623/manifest.json`](backups/pre_f13_editorial_20261125_012623/manifest.json). Contiene hashes exactos y copias de los archivos modificados, tipografía y registro. Se añadió el test antes de modificarlo.

El manifiesto posterior registra el estado entregado. `rollback_thumbnail_editorial.py --restore` verifica que no haya cambios posteriores, respalda primero la versión actual, restaura los siete archivos y verifica sus hashes. No borra galerías ni módulos nuevos: quedan disponibles como artefactos inactivos. **No se ejecutó la restauración sobre el workspace**, solo su ensayo en temporal.

## Lo que falta para demostrar impacto

Selección y aprobación humana; identificación de la miniatura realmente utilizada; impresiones y CTR por ventana/fuente; retención inicial y duración media; exposición comparable; composición de audiencia; registro de cambios simultáneos de título y miniatura; una muestra suficiente o experimento controlado. No atribuir una diferencia de CTR solo a la miniatura cuando cambian esas variables.

La galería permite anotar preferencias como borrador en el navegador; no registra una aprobación productiva ni publica. La selección definitiva sigue en el mecanismo humano de F13. **El trabajo se detiene aquí para aprobación. Cero créditos externos, cero publicaciones, cero reemplazos definitivos y ninguna instalación de dependencias.**
