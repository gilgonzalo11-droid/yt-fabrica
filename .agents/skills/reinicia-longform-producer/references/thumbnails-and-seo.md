# Miniaturas Comerciales y Empaquetado SEO

Preparar el empaquetado solicitado después de entregar el MP4 (o de forma independiente cuando se pida).

## 1. Criterio Editorial y Comercial (Separado de la Higiene Técnica)

- **Higiene técnica ≠ potencial de clic:** [thumbnail_engine_f13.py](../../../../thumbnail_engine_f13.py) evalúa higiene técnica binaria (`PASS`/`FAIL`: resolución `1280×720`, cero colisión de texto sobre rostros/ojos, reserva del reloj `1060..1280, 595..720`, cifras fieles al guion, complementariedad con el título) y adjunta el dossier editorial (`promise_alignment`, `semantic_art_direction`). Nunca predice CTR ni elige ganador automático (`ctr_prediction: null`, `auto_ctr_winner_allowed: false`).
- **Unidad comercial indivisible (`Título × Miniatura → Apertura 0–15 s`):** diseñar y juzgar título y miniatura juntos. El título fija el marco o la pregunta; la miniatura aporta emoción, anomalía, prueba o contraste **sin repetir las palabras clave del título**. Toda promesa visual o dato debe cumplirse honestamente en el video (*Legitbait*, cero *Clicktrap*).
- **Evidencia transferible (investigación EN/ES sobre 42 *outliers* reales vs. *baselines*):**
  - `[OBSERVADO]` **Comprensión en `<1 s`:** 1 foco dominante + 1 apoyo/contraste (o comparación binaria clara).
  - `[OBSERVADO]` **Escala:** en miniaturas con personajes, priorizar primeros planos expresivos (rostro 15 %–45 % de altura) o un objeto metafórico a escala dominante; evitar reciclar planos generales de cuerpo entero del video o vestimenta incoherente con la escena (p. ej. personaje sin remera/descalzo en un café).
  - `[OBSERVADO]` **Tipografía plana moderna y opción sin texto (`0 palabras`):** 0 de los 42 *outliers* analizados usaron cromo 3D con bisel y chispas; predominó tipografía plana limpia (sans-serif o serif editorial) o directamente **0 palabras** (`10/42`) cuando rostro o metáfora cargan toda la tensión. Reservar `cinematic` (3D/efectos) solo cuando esté creativamente justificado.
  - `[OBSERVADO]` **Sin sesgo de fondo oscuro:** fondos claros/blancos/diurnos operan como *pattern interrupt* efectivo en feeds saturados de escenas oscuras; evaluar siempre en **Modo Oscuro y Modo Claro**.
  - `[HIPÓTESIS]` **Selección según intención del espectador:** dolor psicológico cotidiano → espejo emocional o contraste percepción/realidad; sesgo/paradoja → metáfora física o dato real contrastado; hábitos/productividad → antes/después, esquema limpio o meta-ironía; storytelling → primer plano cinematográfico sobrio (a menudo sin texto).
  - `[PENDIENTE Analytics]` Ninguna correlación competitiva prueba causalidad en REINICIA hasta validarse con CTR y tiempo de visualización reales (Fase P2 / *Test & Compare*).
### Proof of Human

El modo 100 % código del largo no condiciona la técnica de la miniatura. Está prohibido reciclar el rig facial plano o SVG del episodio, incluso mediante capturas.

- **Carril A · Emoción, personaje o escena humana.** Usar ilustración 2D editorial dedicada con luz direccional, volumen, microexpresión natural y textura táctil. Excluir el vector corporativo plano y las caras recicladas.
- **Carril B · Metáfora gráfica pura.** HTML, SVG o Playwright solo con tres planos reales de profundidad. Combinar un fondo atmosférico con grano o papel y viñeta sutil, un objeto protagonista con luz de borde y sombra proyectada, y un primer plano con tipografía `editorial_flat` o un detalle visual para `0 palabras`. Limitar la paleta a 3–4 colores y la composición a 2–3 elementos como máximo.

Cada paquete de tres variantes para *Test & Compare* prueba tres hipótesis distintas en `tesis_comercial`. M1 presenta emoción o sujeto con foco superior izquierdo siguiendo el patrón Z. M2 usa un objeto o metáfora limpia sin texto (`0 palabras`). M3 muestra un contraste antes/después o una prueba concreta. Revisar las vistas clara, oscura, 168×94 y Stamp Test de 120×68. Mantener el titular fuera del 15 % inferior (y > 612 en 1280×720). Las alertas de franja inferior y fondo plano requieren revisión visual y no bloquean por sí solas.

## 2. Producción y Ejecución (`thumbnails-free` / Flow / Código)

Elegir la fuente según el carril y las autorizaciones vigentes. Reservar HTML/SVG con Playwright para la metáfora gráfica del carril B. Un fotograma solo sirve si satisface el acabado del carril y no recicla el rig facial.

```powershell
.\.venv\Scripts\python.exe -B scripts/f13_tool.py thumbnails-free --episode <ep> --spec <ep>/thumbnails_spec.json [--out-dir miniaturas_seo/v2] [--typography editorial_flat|cinematic|custom_only] [--seo <ep>/seo.json]
```

- **Tipografía por defecto:** `editorial_flat` (plana moderna 2× supersampled con polaridad automática claro/oscuro, acento puntual opcional, guarda anticolisión facial y soporte nativo de `0 palabras` con `texto_opcional: ""` o `sin_texto: true`).
- **Integración editorial automática:** `thumbnails-free` lee `guion.txt` / `guion_estructurado.json` y `seo.json`, ejecuta [thumbnail_editorial_intelligence.py](../../../../thumbnail_editorial_intelligence.py), [thumbnail_promise_alignment.py](../../../../thumbnail_promise_alignment.py) y [thumbnail_semantic_art_director.py](../../../../thumbnail_semantic_art_director.py), y genera la hoja móvil en **Modo Oscuro + Modo Claro + Compacto 168×94 + Stamp Test 120×68** con los títulos pareados (`titulo_complementario`).
- **Preservación:** usar `--out-dir` cuando existan miniaturas anteriores que deban conservarse para comparación. No se sobrescribe `packaging/thumbnail_1280x720.png` salvo `default_candidate` explícito.

## 3. Inspección Visual y Empaquetado (`package`)

- Abrir la hoja `preview_legibilidad_movil.png` (oscuro + claro + 168×94 + 120×68 con títulos) y las PNG individuales. Verificar comprensión en `<1 s`, rostros despejados, ausencia de distractores y complementariedad real con el título.
- Empaquetar solo la miniatura y título aprobados humanamente:
  ```powershell
  .\.venv\Scripts\python.exe -B scripts/f13_tool.py package --episode <ep> --thumbnail <ruta_elegida.png> [--seo <ep>/seo.json]
  ```
- Jamás autopublicar ni modificar YouTube automáticamente (`auto_publish: false`, `human_approval_required: true`).
