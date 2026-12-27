# Dirección audiovisual y ejecución

## Diferencia entre evidencia y conjetura

El corpus contiene 35 MP4 externos recuperados, incluyendo tutoriales de animación, piezas explicativas y ejemplos narrativos. Hay 6 horizontales, 28 verticales y 1 de relación distinta; la orientación exacta está en el inventario. Las dos referencias más largas son verticales de 217,0 y 259,5 s. No demuestran que el mismo estilo sostenga un largo horizontal de 8–20 minutos. Las técnicas de las referencias verticales se adaptan a la pantalla y al ritmo del documental, no se replica su densidad de texto ni su CTA.

Las observaciones proceden de muestras visuales fechadas, no de reproducción audiovisual continua. El método real de fabricación de una referencia externa solo puede afirmarse si su fuente lo documenta; observar profundidad no demuestra uso de Three.js, por ejemplo. Los nombres de herramientas en tutoriales se tratan como afirmaciones del tutorial, no como pruebas independientes.

## Selección de lenguaje por objetivo

| Objetivo de escena | Gramática visual | Criterio observable |
|---|---|---|
| Crear intriga | Macro, objeto en acción, contradicción, comparación asimétrica, pregunta visual | El primer cuadro tiene foco; se entiende qué observar; existe una promesa posterior que se cumple. |
| Hacer visible un mecanismo | Geometría que evoluciona, cambio de escala, diagrama causal, capas, antes/después | Cada cambio representa información nueva; el espectador puede reconstruir qué pasó y por qué. |
| Narrar experiencia | Actuación, puesta en escena, plano/contraplano, objeto significativo, cambio de luz o punto de vista | Acción y reacción; geografía comprensible; el plano final adquiere significado por lo que ocurrió antes. |
| Construir ritmo | Cadencia, anticipación, aceleración, pausa, revelación, retorno | El tempo varía por emoción o significado; no hay una colección de cortes arbitrarios. |
| Explicar texto | Tipografía como objeto, énfasis, composición, continuidad | Lectura cómoda; el texto se integra con la acción y no compite con subtítulos o sujeto. |
| Transmitir calma | Plano sostenido, microacción, sonido, progresión ambiental o contemplación | La duración tiene función; no es únicamente zoom sobre una placa durante muchas frases. |

## Técnicas concretas (no recetas obligatorias)

1. **R19 y R25, gancho físico:** macro de un gesto reconocible, iluminación localizada, acción visible y continuidad al plano que explica. El paso del detalle al mecanismo justifica un cambio de escala. Si hay participación, diseña una experiencia segura y una recompensa, no un truco desconectado del tema.
2. **R01/R05/R06/R28/R29, comparación:** representa entidades con posiciones/colores consistentes; que el contraste crezca por el comportamiento de los objetos, cifras o relaciones. No usar sus datos como evidencia empírica.
3. **R04/R11, continuidad por motivo:** conservar el objeto o entorno reconocible, trasladarlo a una situación nueva, utilizar detalles, planos generales, gráficos y retorno al motivo. El corte responde a la narración; no al cronómetro.
4. **R09/R16/R20/R26/R27, espacialidad y diseño:** jerarquía de escala, parallax cuando hay capas independientes, oclusión, recortes, perspectiva, curvas de velocidad, texto en profundidad. Evita llenar todo con tarjetas de interfaz sin propósito.
5. **R17/R32, expresividad:** modifica mirada, párpados, boca, relación entre personajes y composición. No etiquetes una expresión como prueba de sinceridad/manipulación ni afirmes detectar mentiras por el rostro.
6. **E02 propio, transformación paramétrica:** siete cintas cambiando de fase y coherencia; tipografía parcialmente entre capas; estados inicial y final semánticamente distintos. No copies las cintas en otros temas.
7. **E03 propio, plano/contraplano:** plano general para establecer geografía, perfiles y manos para actuar, regreso al plano general para resolver. Construir actuación con intención y reacción, no añadir cejas por cumplir una casilla.

## Comparación directa con producciones propias (fotogramas revisados)

**F13 apertura El secuestro del tiempo, final_1080p(4).mp4, 66 s; usuario: 4/10 incluyendo voz.** 0,0: fondo oscuro con reloj pequeño y subtítulo; 0,5–12 s: habitación pintada con ventana y reloj superpuesto, muy poca diferencia de composición entre muestras; 15–27 s: biblioteca, cinco tarjetas de años y posterior compresión; 30–42 s: metrónomo y dos hileras de cuadros, información cambia poco durante varias frases; 45–54 s: paisaje y horizonte; 57–65,9 s: título sobre el mismo paisaje. La identidad pictórica mejora la apariencia pero el mundo pintado rara vez ejecuta la acción. Los elementos explicativos se superponen y no transforman el espacio. La revelación principal llega tarde. La voz no se evaluó perceptivamente aquí; el rechazo del usuario sí está registrado. Evitar concluir que todo documental debe usar acción rápida: el fallo es falta de evolución semántica y experiencia sostenida, no ausencia de un número de cortes.

**E01 Agua en reversa, 14 s.** 0–2 s: gotas azules y ondas; 3 s: corte de escala al vaso sobre charco en fondo amarillo; 4–6 s: agua asciende, vaso se llena; 9–13,9 s: charco decrece y pregunta tipográfica. El mecanismo tiene transformación visible y revelación temprana; el agua geométrica y la repetición final limitan el realismo y la sorpresa sostenida. 

**E02 Del ruido al ritmo, 15 s.** 0–6 s: cintas cruzadas con texto parcialmente ocluido; 9 s: forma convergente; 12–14,9 s: pulso coherente, palabra RITMO visible. La composición utiliza casi todo el ancho y una transformación explica el concepto sin necesidad de tarjetas. El problema de legibilidad debe verificarse en reproducción.

**E03 Al otro lado del vidrio, 17,5 s.** 0–3 s: autobús; 4–6 s: perfil interior y mano; 9 s: contraplanos con paraguas y otra mano; 12 s: manos en el vidrio; 15–17,4 s: retorno al autobús y puerta iluminada. El cambio de plano y de luz forma una pequeña narración. No extrapolar su capacidad expresiva a actuaciones largas.

Los experimentos E01–E03 fueron realizados con Python/Pillow/NumPy y FFmpeg por tubería según el reporte del agente; no se inspeccionó su código local desde este entorno. El usuario informó integración en `f13_raster.py` con verificación simulada; su uso en el documental de 66 s no quedó demostrado. No equiparar generación de fondos JPG con renderizado raster procedural.

## Método de dirección audiovisual y storytelling largo (referentes EN/ES)

Síntesis operativa de [investigacion_audiovisual_reinicia.md](../../../../knowledge/audiovisual/sources/investigacion_audiovisual_reinicia.md) (10 videos largos exitosos `5–15 min` en inglés y español + guía oficial de retención de YouTube). Son herramientas de oficio, **no plantillas ni cuotas obligatorias**:

- **Cuatro mecanismos probados de hook (`0–15 s`, sin logos ni placas estáticas):**
  1. *Excusa cotidiana in media res:* abrir dentro del micro-momento exacto en que aparece el problema (con `3–5` cambios claros de plano o acontecimiento en `0–15 s` si la escena pide dinamismo).
  2. *Conflicto actuado entre personajes:* dramatizar fuerzas internas con deseos opuestos y utilería concreta (p. ej., aprovechar la química del trío `EL_HOY`, `EL_AHORA` y `EL_MANANA` con humor o tensión desde el segundo `0`).
  3. *Paradoja experimental inmediata:* arrancar dentro de un experimento real o dilema contraintuitivo sin adelantar el desenlace, reservando el *cómo* y el *por qué* como motor de curiosidad.
  4. *Demostración participativa / contraste perceptivo:* hacer vivir al espectador una mini-experiencia (p. ej., contraste brusco velocidad → silencio) antes de explicar el mecanismo.
- **Narrativa causal, rehooks y callbacks:** unir bloques con **"pero / por lo tanto"** (conflicto → complicación → revelación), evitar diapositivas desconectadas con cajas de texto redundantes, planificar **rehooks** en valles naturales (`~30–60 %` del metraje mediante giros, cambios de perspectiva o nuevas preguntas) y cerrar con un **callback visual** al conflicto inicial transformado mediante una acción concreta del personaje.
- **Ritmo por contraste (no velocidad uniforme):** variar la cadencia entre ráfagas rápidas, momentos de análisis claro y pausas de tensión o silencio. Un corte rápido solo impacta si existe contraste con planos que respiran.
- **Metáforas habitables y cohesión de factura gráfica:** traducir ideas abstractas a espacios físicos, objetos manipulables o medidores diegéticos persistentes en escena. Cuidar que todas las capas y planos compartan un nivel compatible de detalle, luz y textura (evitar saltar de una placa 3D de alta factura a formas geométricas planas improvisadas). Mantener el **100 % de los textos en utilería, carteles e interfaces en español**.

## Storyboard mínimo: ejemplo original, no plantilla

Tema hipotético: por qué la rutina reduce la sensación de novedad. No se da por demostrado ningún mecanismo psicológico sin fuentes.

| Ancla narrativa | Acción y cambio | Puesta en escena / sonido |
|---|---|---|
| Pregunta de apertura | Dos secuencias visualmente iguales duran lo mismo; una deja más rastros distinguibles que la otra. | Abrir con un objeto que deja marcas al moverse; encuadre legible; variar el motivo, no copiar los dedos. |
| Introducción de contraste | Se ve la diferencia entre dos experiencias a través de recuerdos concretos. | Montaje de un día nuevo frente a uno repetido; mantener motivo visual común; voz con énfasis y pausa. |
| Explicación | Los rastros se agrupan; la relación se vuelve visible. | Transformación de formas o objetos, tipografía integrada si es necesaria; SFX solo en acontecimientos significativos. |
| Puente hacia el largo | El contraste plantea una pregunta pendiente que sí resolverá el resto del video. | Cambio de perspectiva motivado; no cerrar como un Short ni poner una tarjeta de título que frene toda la experiencia. |

Elegir el motor después del storyboard. Revisar que el MP4 implemente la acción, no solo el nombre del efecto. No producir este ejemplo salvo encargo.
