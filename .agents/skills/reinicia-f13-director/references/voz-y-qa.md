# Voz, revisión perceptiva y control de calidad

## Audio: la voz es interpretación

- Define intención, tono, registro y evolución de cada sección. Para REINICIA, **narración fluida, natural, expresiva y entretenida** en español, con claridad, emoción creíble y énfasis. Evita leer todo con la misma entonación, con cadencia mecánica o velocidad uniforme. Cuando una escena gane claridad y entretenimiento mediante conflicto entre dos personajes (p. ej., `EL_HOY` y `EL_AHORA`), aprovechá el soporte nativo de **diálogo multi-hablante (hasta 2 voces)** de Gemini TTS (`USD 0`), asignando timbres contrastantes y manteniendo continuidad en cada personaje.
- **Fluidez y gestión de pausas:** evitá silencios innecesarios entre frases, párrafos y capítulos para que el espectador nunca perciba que la narración se ha detenido. Como referencia flexible (sin límites rígidos), apuntá a **pausas normales de `0,2–0,5 s`** y reservá **pausas dramáticas de `0,5–1 s`** únicamente cuando generen tensión, expectativa o impacto emocional, manteniendo actividad visual o sonora significativa durante la pausa cuando corresponda.
- Elegí voz por naturalidad, interpretación y continuidad. La ruta emocional por defecto es Gemini TTS multiparte (`gemini-3.8-flash-tts`); no sustituyas automáticamente una voz emocional por Edge o Kokoro. Usá una muestra breve o revisión humana previa solo cuando aporte valor real. Las autorizaciones se rigen por [AGENTS.md](../../../../AGENTS.md).
- Verifica derechos comerciales reales para voz/modelo, música y SFX; un indicador técnico no reemplaza comprobar términos y autorización.
- Sintetiza por unidades de interpretación si el motor permite continuidad, respeta pronunciación, ajusta pausas y usa marcas reales para sincronizar. **Revisá las pausas excesivas generadas por Gemini TTS multiparte** (entre frases, párrafos o colas de capítulo) y corregilas mediante edición local conservando intacta la expresividad de la toma, resincronizando después los subtítulos. No comprimas guion para alcanzar segundos arbitrarios ni aceleres indiscriminadamente.
- Construí la música como arco emocional perceptible (sin competir con la narración) y usá **las pausas dramáticas (`0,5–1 s` como referencia)** solo antes de giros o revelaciones donde la tensión visual o sonora sostenga el momento. Aplicá **cortes J y L** (adelantar un sonido clave o cambio musical unos fotogramas antes del corte visual) para dar fluidez y anticipación. Buscá variedad instrumental, atmosférica y emocional entre producciones aprovechando toda la biblioteca verificada de música/SFX —evitando repetir siempre los mismos recursos o saturar cada corte con *whooshes* decorativos— y considerando composición musical original local por código (`Python`/`NumPy`/`FFmpeg`, USD 0) cuando la historia lo pida. Sincronizá los SFX con acciones, transiciones y acontecimientos visuales reales.
- LUFS, dBTP, RMS, formato y ausencia de desfase son controles técnicos; **no confundas una masterización técnicamente correcta con un buen diseño sonoro**, ni con naturalidad vocal, ritmo emocional o calidad creativa. No etiquetar derechos o escucha como verificados cuando no lo están.

## Revisión de referencias (ágil en producción, formal solo en auditorías)

- **En producción regular:** consultá referencias reales para extraer principios útiles (gancho, conflicto, ritmo, puesta en escena) distinguiendo lo observado de lo inferido, sin copiar guiones ni diseños y sin crear matrices forenses extensas.
- **Solo en encargos de investigación/auditoría profunda:** abrí el MP4 exacto, registrá tiempos observables, diferenciá `VISUAL_MUESTREADO`, `BARRIDO_TECNICO`, `REPRODUCCION_CONTINUA_VERIFICADA` y `ESCUCHA_VERIFICADA`, y nunca reconstruyas un original inaccesible.

## QA creativo en 3 niveles

- **Problemas graves (corregir siempre):** audio defectuoso, narración incompleta, desincronización notable, imágenes erróneas, personajes canónicos rotos, textos esenciales ilegibles o en otro idioma dentro de utilería/IA, fallos de render, errores informativos relevantes, **aperturas estáticas sin acontecimiento**, secuencias tipo diapositiva que fallan la **Prueba del Silencio** o contradicen la promesa de título + miniatura.
- **Problemas perceptibles (corregir si compensa):** silencios innecesarios o pausas muertas entre frases, párrafos o capítulos que cortan el ritmo, choques estéticos abruptos entre capas/motores (p. ej., placa 3D rica junto a dibujo esquemático sin textura), bloqueos prolongados de una sola simulación/plano sin evolución, o defectos visibles cuya corrección aporta una mejora clara respecto al tiempo/recursos.
- **Detalles menores (aceptar y cerrar):** imperfecciones que no afectan comprensión, ritmo ni experiencia del espectador.

Antes del render definitivo, revisá secuencias representativas en movimiento mediante ráfagas densas de fotogramas —especialmente el hook (`0–15 s`) y giros clave— para validar ritmo, actuación y progresión narrativa real. Informá con honestidad qué dimensiones comprobaste (validación técnica, muestras visuales, escucha real) y marcá `REVISION_PERCEPTIVA_PENDIENTE` si no hubo reproducción continua del MP4 final. La decisión de publicación es siempre del usuario.

## Qué NO es una solución

- Crear otro largo con un prompt que diga únicamente «más calidad».
- Instalar otro motor para reemplazar una decisión artística pobre.
- Forzar un número de SFX, escenas, movimientos, actos o cambios de color.
- Confundir un archivo de 1080p, un render rápido, un rig, un catálogo o un contacto aprobado con calidad creativa.
- Autoevaluar como 8/10 y utilizar esa nota como permiso para publicar o aumentar duración.
- Modificar REINICIA-SHORTS, volver a reparar producciones anteriores o gastar créditos sin encargo.
