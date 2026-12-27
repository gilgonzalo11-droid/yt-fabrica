# INVESTIGACIÓN FORENSE AUDIOVISUAL, INGENIERÍA INVERSA Y SISTEMA DE CONOCIMIENTO OPERATIVO PARA PRODUCCIÓN DIRECTA CON GOOGLE ANTIGRAVITY

> **Marco epistemológico aplicado a todo el informe:** cada afirmación técnica se clasifica implícita o explícitamente en cinco niveles de certeza: **(1) Hecho directamente observable** (frames, texto y audio presentes en los 22 archivos), **(2) Evidencia técnica verificable** (código, comandos, sintaxis o APIs estándar visibles y comprobables), **(3) Inferencia de alta confianza** (deducción técnica directa a partir de artefactos de render, tipografía o arquitectura), **(4) Hipótesis razonable** (alternativa compatible cuando el pipeline original no es visible) y **(5) No determinable** (parámetros ocultos por recompresión de TikTok o WhatsApp, como bitrate original o motor exacto de render en videos sin tutorial).

---

## FASE 1. INVENTARIO, CLASIFICACIÓN Y TAXONOMÍA DE FAMILIAS (22 VIDEOS)

Los 22 archivos entregados se dividen funcionalmente en **11 piezas finales de referencia audiovisual** (8 verticales 9:16, 2 horizontales 16:9 y 1 comparativa split-screen) y **11 piezas instructivas/metodológicas** que exponen explícitamente el proceso de producción con agentes de código. La resolución exacta en píxeles y los FPS nativos de exportación no pueden verificarse desde metadatos de contenedor sin inspección `ffprobe` local (`No determinable` con precisión exacta), aunque las relaciones de aspecto y cadencias percibidas (30 fps estándar vs. ~12–15 fps intencionalmente cuantizados en estilo stop-motion) sí son observables.

### Tabla comparativa maestra del inventario

| ID | Archivo / Cuenta | Dur. | Aspecto | Rol | Familia Visual | Animación | Audio (Voz / Mús. / SFX) | Naturaleza técnica | Diferenciador clave |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **V01** | `5d4fb1fa...mp4` (`@un1porcientoaldia`) | 68.7 s | 9:16 | Referencia | F1: Dark Minimal Glow | 2D SVG/Vector + Glow | Voz F / Synth épico / Whoosh, clicks | Programática (alta conf.) | Contraste gris vs. dorado, campana de Gauss, ciclo día/noche |
| **V02** | `df9546af...mp4` (`@neruummm`) | 95.1 s | 16:9 | Referencia | F1: Dark Line-Art | 2D Vector + Wireframe 3D | Voz F / Lo-fi piano / Pop, ticks | Programática (alta conf.) | Estética monócroma blanca, Sísifo, tablero escaleras, cubo 3D wireframe |
| **V03** | `VID-20261201-WA0000.mp4` (Sin marca) | 45.7 s | 9:16 | Referencia | F5: 3D CGI Narrativo | 3D Generativo + Kinetic Text | Voz M (AR) / Drone oscuro / Golpes, resp. | Generativa 3D + Overlay código | Personajes 3D estilizados (amarillo/turquesa/violeta) + tipografía rítmica |
| **V04** | `a51297f9...mp4` (`@noticiasexplicadas`) | 51.2 s | 9:16 | Tutorial / Promo | F3: Editorial Papel + UI | 2D HTML/CSS + Clips | Voz M (ES) / Sin mús. / Pops, sellos | Programática + Mockup SaaS | Papel texturizado, sellos rojos, post-its, UI móvil animada (`clipora.app`) |
| **V05** | `92d6b6dd...mp4` (`@vinkix`) | 58.5 s | 9:16 | Referencia | F1: Dark Minimal Glow | 2D SVG facial + HUD | Voz F / Chill beat / Clicks, escáner | Programática (alta conf.) | Microexpresiones vectoriales, retículas `[ ]`, citas académicas en pantalla |
| **V06** | `a5d6262e...mp4` (`@viralcuriosos`) | 90.5 s | 9:16 | Referencia | F2: Infografía Didáctica | 2D Vector/Canvas + Datos | Voz M / Ambiente sutil / Pops, dings | Programática (alta conf.) | Fibras musculares, tanque de grasa, balanza, subtítulo con *bounding box* azul |
| **V07** | `813e3c25...mp4` (`@desarmandolavaina`) | 98.3 s | 9:16 | Referencia | F2: Infografía Didáctica | 2D/2.5D Canvas + SVG | Voz M / Synth suave / Física, clicks | Programática (etiqueta AI-gen) | Motor RAGE/C++, ping-pong físico, capas isométricas, *bounding box* azul |
| **V08** | `72d53035...mp4` (`@neuronvisuals`) | 17.0 s | 9:16 | Referencia | F5: 3D Minimalista | 3D Rigging / Shaded | Sin voz / Piano / Sellos, cajas | 3D (Blender / Three.js) | Narrativa muda tipo bucle sobre eficiencia laboral (`FAST` vs `SLOW`) |
| **V09** | `c9cf0e95...mp4` (`@saptakusuma03`) | 33.6 s | 9:16 (Split) | Benchmark | F4: Motion Design Lab | 2D/3D WebGL/Canvas | Sin voz / R&B vocal / Sin SFX | Programática verificada | Comparativa directa **Gemini vs. Claude** en easing, partículas, UI y tipografía |
| **V10** | `2b46966e...mp4` (`@romel.media`) | 46.0 s | 9:16 | Tutorial | F4: Motion Cinematográfico | 2D/3D CSS + UI animada | Voz M / Beat suave / Whoosh, clicks | Programática verificada | Explica el stack gratuito: **Remotion + HyperFrames + GSAP** |
| **V11** | `43aa4772...mp4` (`@mindsetdorada`) | 66.6 s | 9:16 | Referencia | F1: Dark Minimal Glow | 2D SVG + UI Chat + Datos | Voz M / Orquestal / Ding, cash, clicks | Programática (alta conf.) | Stickman con corbata, chat grupal (`×100`), división `$4000 ÷ 8`, lupa |
| **V12** | `e89cf924...mp4` (`@migue.baena`) | 50.8 s | 9:16 | Tutorial | F4: Híbrido (Talking Head) | B-roll código + Cámara | Voz M (ES) / Beat tech / Transiciones | Edición + Demos programáticas | Presenta skill **Lemo Opuscar** (66–99 estilos + estilo propio de marca) |
| **V13** | `92d04993...mp4` (`@romel.media`) | 66.9 s | 9:16 | Tutorial | F4: Motion 3D Glass | 3D CSS Perspective + UI | Voz M / Beat chill / Whoosh, ticks | Programática verificada | Enseña las **3 reglas persistentes** + revisión automática cuadro por cuadro |
| **V14** | `c7f9d70e...mp4` (`@danielgarciapro1`) | 40.3 s | 9:16 | Tutorial | F4: Motion Design Lab | 2D Física + Easing | Voz M / Beat minimal / Pops, impactos | Programática verificada | Presenta **`MOTION.md`** (easing, keyframes solapados, blur, stagger, peso) |
| **V15** | `948c9db0...mp4` (`@piero.ia`) | 49.1 s | 9:16 | Tutorial | F3: Editorial Papel + UI | 2D HTML/CSS + B-roll | Voz M (AR) / Funk tech / Clicks, pops | Programática (etiqueta AI-gen) | Segunda fuente sobre **Opuscar** (99 estilos, código cuadro por cuadro, marca) |
| **V16** | `a4bcbe2b...mp4` (`@geroparrado`) | 46.2 s | 9:16 | Tutorial | F3/F4: Pop-Up Híbrido | Capas PNG + 2.5D + 12fps | Voz M / Groove / Whoosh, pop | Híbrida (Google Flow + Código) | Imágenes por capas separadas + `Rubik Black` detrás + framerate entrecortado |
| **V17** | `6619d7f6...mp4` (`@alandaitch`) | 51.2 s | 9:16 | Tutorial | F4: Híbrido (Talking Head) | 2D Minimal Terracota | Voz M (AR) / Sin mús. / Clicks UI | Edición + Demos programáticas | Entrega las **8 reglas exactas de dirección visual** para prompts únicos |
| **V18** | `ff4178e0...mp4` (`@martivegara.yt`) | 63.5 s | 9:16 | Tutorial | F3: Editorial Papel + Avatar | 2D HTML/CSS + Personaje | Voz M (ES) / Sin mús. / Pops, sellos | Programática verificada | Explica el **método de 7 pasos** en carpeta local con autoinstalación |
| **V19** | `f3b07cdf...mp4` (`@skillpedia.es`) | 43.5 s | 9:16 | Tutorial | F3: Cuadrícula + Stepper | 2D HTML/GSAP + Avatar | Voz M / Funky / Clicks, pop, timer | Programática verificada | Muestra sintaxis real de **HyperFrames** + referencias visuales de Pinterest |
| **V20** | `33a9ea7a...mp4` (`@viralcuriosidades2`) | 84.1 s | 9:16 | Tutorial / Promo | F2: Infografía Didáctica | 2D Canvas + Mockups | Voz M / Beat suave / Pops, chimes | Programática verificada | Explica flujo **BKZIP**: comando `Iniciar` -> ElevenLabs -> código `dibuja(g, t)` |
| **V21** | `84d800af...mp4` (`@1.mejor.cada.dia2`) | 78.8 s | 9:16 | Referencia | F1: Dark Minimal Glow | 2D SVG + Spotlights | Voz M / Piano emotivo / Rotura, ding | Programática (alta conf.) | Píldora superior de capítulo, jaula que estalla en rayos, bifurcación y escalera |
| **V22** | `75274179...mp4` (`@cerebug`) | 59.0 s | 16:9 | Referencia | F1: Dark Narrativo | 2D Stickman articulado | Voz M (ES) / Piano épico / Pasos, brillo | Programática / Vector 2D | Stickman articulado completo, orbe cian guía, edificio multicapa en corte |

### Familias visuales y convergencias técnicas detectadas
1. **Familia F1 — Dark Minimalist & Symbolic Glow (`V01`, `V02`, `V05`, `V11`, `V21`, `V22`):** comparten fondo negro/carbón (`#070709`–`#0E0E12`), siluetas o stickmen con contraste binario (gris = promedio/pasado, blanco/dorado/cian = protagonista/despertar), conos de foco volumétrico, línea horizontal punteada de suelo y metáforas geométricas puras.
2. **Familia F2 — Infografía Didáctica Color + Código Canvas (`V06`, `V07`, `V20`):** comparten **idéntico motor de subtítulos con caja de selección azul tipo Figma/Illustrator** (vértices cuadrados blancos en las esquinas de la palabra activa), fondos oscuros con degradados violeta/azul y partículas estelares, y gráficos vectoriales ilustrados sincronizados frase a frase. Es una inferencia de alta confianza que los tres comparten plantilla base o provienen del mismo enfoque Canvas/Remotion documentado en `V20`.
3. **Familia F3 — Editorial Papel, Cuadrícula y UI Mockups (`V04`, `V15`, `V16`, `V18`, `V19`):** fondos claros (crema texturizado o papel cuadriculado/punteado), tipografía editorial de alto contraste (combinación de sans condensada/bold + serif itálica + monospace para etiquetas `// 01`), sellos rotados, post-its y ventanas de macOS/iOS animadas con HTML/CSS puro.
4. **Familia F4 — Motion Design Cinemático y Laboratorio de Física (`V09`, `V10`, `V12`, `V13`, `V14`, `V17`):** priorizan profundidad 3D CSS (`perspective` + `rotateY`), tarjetas glassmorphism, curvas de easing explícitas, motion blur y micro-movimientos de cámara continuos.
5. **Familia F5 — 3D Estilizado y Narrativa CGI (`V03`, `V08`):** única familia que **no** puede reproducirse únicamente con SVG 2D; requiere generación de clips 3D por IA (`V03`) o escenas 3D en Three.js/Blender (`V08`) combinadas con composición programática de texto y audio.

---

## FASE 2. DESCOMPOSICIÓN TEMPORAL EXHAUSTIVA (LOS 22 VIDEOS)

Cada video se descompone en sus bloques narrativos, eventos visuales, movimientos de cámara/objetos, relación audiovisual e implementación probable.

### V01 — `@un1porcientoaldia` (`5d4fb1fa...mp4`, 68.7 s)
* **00:00–00:07 | Hook disruptivo (4 tarjetas):** sobre negro con textura de puntos, entran 4 rectángulos con borde fino (`DISCIPLINA`, `TALENTO`, `EGO`, `ORGULLO`) con stagger de ~0.6s acompañando cada palabra; luego desaparecen en fundido rápido para dejar solo el texto "Necesitas estar obsesionado". *Función:* ruptura de creencia común. *Técnica:* HTML/SVG `stroke` + GSAP stagger.
* **00:08–00:13 | Disciplina vs. Obsesión:** silueta gris encadenada (eslabones elípticos SVG) arrastrada hacia una puerta `VIDA QUE ODIAS`; al decir "La obsesión te saca", la silueta se ilumina en ámbar dorado (`drop-shadow`) y salta libre hacia la izquierda. *Técnica:* SVG path chain + transición de color y glow.
* **00:14–00:20 | Talento vs. Batería:** emergen lápidas `R.I.P.` escalonadas con estrellas doradas (`TALENTO DESPERDICIADO`); cross-zoom a una batería gigante que drena fluidamente de `100%` a `1%` mientras el personaje dorado observa abajo. *Técnica:* contador reactivo + barra `width` interpolada.
* **00:21–00:25 | Ego vs. Indiferencia:** cono de foco cenital sobre figura gris sosteniendo celular rodeada de burbujas `LIKE` y corazones orbitando; entra la figura dorada a la derecha y los likes caen con gravedad y se apagan. *Técnica:* física simple de caída (`y += vy`) + partículas.
* **00:26–00:31 | Orgullo vs. Victoria:** escalón/muro alto a la derecha con figura ofreciendo la mano; `ORGULLO` queda estático abajo; la figura dorada extiende el brazo, sube al muro y estallan partículas doradas. *Técnica:* interpolación de trayectoria + partículas radiales.
* **00:32–00:39 | Tachado y presión social:** 3 conceptos (`MOTIVACIÓN`, `PLAN PERFECTO`, `QUE CREAN EN TI`) son tachados uno a uno con barras horizontales doradas con brillo (`scaleX: 0->1`); luego la cámara abre a una multitud gris señalando con 4 etiquetas `VAS A FRACASAR` mientras el foco dorado aísla al protagonista.
* **00:40–00:46 | Ciclo día/noche y sacrificio:** el personaje corre sobre una línea discontinua en bucle mientras un sol dorado y una luna blanca orbitan en arco; contador fijo `AMIGOS: 0 · SUEÑO: 0` y texto central `PARAR DUELE MÁS`.
* **00:47–00:51 | Pendiente `DIFÍCIL`:** grupo de 5 figuras subiendo una línea que quiebra en ángulo agudo (`DIFÍCIL`); las grises retroceden y caen a la izquierda, la dorada asciende sola.
* **00:52–00:55 | Encendido (fuego):** figura gris camina hacia una llama vectorial animada; al tocarla, rayos radiales llenan el cuadro y el personaje muta a dorado bajo `OBSESIÓNATE`.
* **00:56–01:04 | Campana de Gauss y CTA:** pirámide de siluetas grises trazada por una curva normal (`stroke-dashoffset`); la figura dorada se eleva por encima de la curva (`NORMALES`); cierre con foco circular, botón `Seguir` y cursor haciendo clic.

### V02 — `@neruummm` (`df9546af...mp4`, 95.1 s)
* **00:00–00:05 | Hook cansancio vs. dinero:** barra `CANSANCIO` sube de 33% a 100% con gotas de sudor mientras una moneda `$` rebota intacta; transición a calendario pasando rápido de `1` a `25 AÑOS` junto a ícono `MAMÁ` y caja punteada `$1,000,000`.
* **00:06–00:13 | Repartidor vs. Programador:** escena lluviosa (líneas diagonales en loop) con moto de delivery; pantalla dividida comparando barras verticales punteadas (moto vs. app en smartphone); zoom a interior de casa con persona frente a laptop bajo la lluvia exterior.
* **00:14–00:22 | Verdad a medias y Sísifo:** pizarra `ESFUERZO -> ÉXITO`; sello `VERDAD` se parte por una grieta vertical; figura empujando roca poligonal por pendiente; la roca cae en una balanza digital cuyo display baja de `$9.04` a `$0.00`.
* **00:23–00:25 | Regla de 3 variables:** regla graduada superior de la que cuelgan tarjetas con `?` que giran a `1`, `2`, `3`.
* **00:26–00:35 | Variable 1 (Reemplazabilidad):** 3 engranajes girando; el central (`TÚ`) desaparece y es reemplazado instantáneamente desde una pila lateral; corte a escritorio con fila de reemplazos y reloj de agujas acelerado con etiqueta `$35 LA HORA` + `×2`.
* **00:36–00:45 | Variable 2 (Escalabilidad):** tragamonedas `× 001` girando; entrega en puerta `×1` contrastada con laptop programando app que se multiplica en matriz exponencial hasta `944,638 VECES` con zoom-out acelerado.
* **00:46–00:52 | Variable 3 (Propiedad):** llave vectorial con etiqueta `?`; línea temporal `AÑO 7` construyendo pisos de un edificio hasta que arriba aparece `DUEÑO` llevándose la llave.
* **00:53–01:05 | Tiempo vs. Sistema:** comparativa `12 H` (`NO ALCANZA`) vs. `4 H` (`SOBRA` con monedas); cartel colgante `FLOJO`; reloj de arena con `$35 LA HORA` frente a cinta transportadora infinita (`∞`) de paquetes.
* **01:06–01:19 | Cinta de correr y juego de escaleras:** persona corriendo en caminadora con marcador `0 m` y bandera `META` lejos; batería `GANAS 100%`; zoom-out a tablero numerado tipo Serpientes y Escaleras (casilla 3 sube por escalera diagonal); multitud abajo frente a una sola escalera iluminada; gráfico comparando línea plana (`IGUAL`) frente a curva exponencial punteada.
* **01:20–01:30 | Cierre activo digital:** foco cenital, nube de pensamiento tachando batería; cubo 3D wireframe rotando sobre pedestal (`LO QUE HACES`) mientras su etiqueta sube de `$198` a `$641,471` lanzando monedas mientras la figura humana se desvanece a contorno punteado.

### V03 — Video 3D Narrativo (`VID-20261201-WA0000.mp4`, 45.7 s)
* **00:00–00:05 | Hook espejo nocturno:** plano medio frontal del personaje amarillo en habitación oscura iluminado por pantalla del celular (`Son las 11:30...`); subtítulos blancos/gris claro centrados abajo con palabra clave en blanco puro y sombra dura.
* **00:05–00:09 | Contraste identidad:** corte duro al personaje turquesa erguido frente a una rendija vertical de luz naranja; sutil *dolly-in* de cámara (`No naciste débil...`).
* **00:09–00:13 | Punto 1 (`UNO.`):** tarjeta blanca tipo sello sobre el número; plano tres cuartos del personaje amarillo mirando el celular sin escribir (`Sostener el silencio`); golpe sub-bass al bajar el dedo.
* **00:14–00:18 | Punto 2 (`DOS.`):** perfil del personaje turquesa sentado en silla mirando pared vacía con celular en el suelo al fondo; sonido de exhalación profunda sincronizado con el cierre de ojos.
* **00:19–00:24 | Punto 3 (`TRES.`):** personaje turquesa sentado al borde de la cama mirando al vacío en habitación oscura (`Aburrirte sin tocar el teléfono`).
* **00:24–00:28 | Punto 4 (`CUATRO.`):** entra personaje violeta gesticulando (audio residual en inglés perceptible: *"Come on, give me a hand"* — evidencia de generación con modelo de video con audio nativo tipo Veo 3/Kling mal silenciado parcialmente) mientras el turquesa mantiene mirada firme (`Decir que no`).
* **00:29–00:34 | Puntos 5 y 6 (`CINCO.`, `SEIS.`):** foco cenital oscuro sobre personaje turquesa haciendo flexiones de brazos (`Cumplir lo que te prometiste`).
* **00:35–00:39 | Resiliencia:** personaje amarillo levantándose del suelo paso a paso (`Volver al día siguiente. Sin drama`).
* **00:40–00:45 | Payoff y CTA:** plano entero del personaje turquesa parado sobre una línea horizontal de neón naranja (`Guardá esto y cumplí uno solo hoy. Uno.`) con golpe metálico sincronizado.

### V04 — `@noticiasexplicadas` (`a51297f9...mp4`, 51.2 s)
* **00:00–00:05 | Gancho:** fondo crema papel, etiqueta superior `// 01 · el gancho`, 3 tarjetas de videos animados en abanico (lluvia, nudillos `¡CRAC!`, cubo); entra sello rojo estampado `¿CÓMO?` con leve rotación y sacudida; círculo rojo dibujado a mano sobre `DINERO`.
* **00:06–00:08 | Hoja de ruta:** `// 02 · la receta — PASO A PASO`, lista numerada 1 a 5 en rojo y negro apareciendo escalonadamente con líneas separadoras finas.
* **00:09–00:14 | Paso 1:** mockup de iPhone tipeando `clipora.app`, aparece laptop lateral y flecha de descarga tachada en rojo (`No hay que descargar nada`).
* **00:15–00:21 | Pasos 2 y 3:** simulación de tipeo en textarea (`¿Por qué crujen los nudillos?`) + post-it amarillo `1 sola frase`; selección de idioma/voz/slider de duración (`15s -> 40s`) acompañada de 3 post-its de colores pegándose en los laterales.
* **00:22–00:32 | Paso 4 y resultado:** clic en `Crear video`, notificación en pantalla bloqueada `9:41`, demo del video resultante rodeado de post-its (`guion`, `dibujos`, `voz`) y tachado de cámara y tijeras (`Sin grabar y sin editar`).
* **00:33–00:46 | Paso 5 y CTA:** grilla de canal `Curiosidades` con calendario semanal `L M X J V S D` marcando checks rojos; sello `GRATIS` conectado con línea roja a post-it `enlace en la bio`; ícono de guardar (`bookmark`) rellenándose en negro y avioncito de papel saliendo hacia los 3 videos.

### V05 — `@vinkix` (`92d6b6dd...mp4`, 58.5 s)
* **00:00–00:04 | Hook ocular:** pantalla dividida por línea vertical brillante (`TÚ` izquierda blanco, `ALGUIEN` derecha gris); retícula de escaneo `[ ]` se cierra sobre ojos y boca al sonreír.
* **00:04–00:08 | Cabecera de serie:** matriz de 20 puntos (10 llenos + el 11° pulsando), `Día 11 de 20 · Leyendo a las personas · Hoy: LA SONRISA` + ícono de ojo trazado con líneas vectoriales brillantes.
* **00:09–00:19 | Sonrisa de Duchenne:** fila de 5 bustos donde 1 se ilumina; zoom a rostro grande desarrollando arrugas vectoriales bajo los ojos con puntero `ARRUGAS` y cita pequeña en gris (`SONRISA DE DUCHENNE — EKMAN, DAVIDSON Y FRIESEN, 1990`).
* **00:20–00:29 | Comparativa:** `GENUINA` vs. `POR COMPROMISO` (`SIN ARRUGAS`), retícula aislando únicamente los labios (`LA BOCA`) frente a los ojos (`LA EMOCIÓN`).
* **00:30–00:36 | Situaciones cotidianas:** micro-escenas rápidas con burbujas de diálogo (`¡BIEN!`, `¡HOLA!`, nube de emoción) manteniendo los dos personajes fijos en espejo.
* **00:37–00:54 | Matiz científico y cierre emocional:** segunda cita (`GUNNERY, HALL Y RUBEN, 2013`), trío de bustos etiquetados (`EDUCACIÓN`, `NERVIOS` con gota de sudor, `RELACIONARSE`); en el clímax (`BIENVENIDO`), un arco dorado conecta ambos personajes y ambos se tiñen de oro cálido.

### V06 — `@viralcuriosos` (`a5d6262e...mp4`, 90.5 s)
* **00:00–00:08 | Hook comparativo:** `FLACO` (silueta azul brillante) vs. `GORDITO` (silueta ámbar brillante) haciendo curls de bíceps sincronizados sobre piso en grilla en perspectiva; medidores tipo toggle arriba, etiqueta `DÍA 1` e ícono `?`.
* **00:09–00:19 | Fisiología muscular:** bloque de fibras musculares rosas cilíndricas que muestran microfisuras blancas animadas al entrenar; destello de reparación engrosando el bloque al entrar cubos blancos (`proteína`) y rayos amarillos (`energía`).
* **00:20–00:36 | Ventaja del gordito:** tanque lateral `grasa` transfiriendo partículas luminosas hacia el cuerpo; píldoras `- grasa` y `+ músculo`; destellos en piernas/torso indicando `+ músculo de base`.
* **00:37–00:51 | Desventaja del flaco:** tanque rojo casi vacío; balanza mecánica desequilibrada (`come` plato vs. `gasta` llama); plato con 3 semillas (`como pajarito`).
* **00:52–01:10 | El giro (corte transversal):** dos círculos concéntricos (hueso blanco, músculo rojo, anillo de grasa amarillo grueso vs. delgado); barras horizontales comparando `músculo ganado` (gana gordito) vs. `se nota` (gana flaco).
* **01:11–01:29 | Curva de novato y CTA:** gráfico ejes X/Y (`año 1` a `año 4`) trazando curva verde empinada el primer año y meseta azul después (`1 kg`); ambos posando bíceps sobre barra de 14 checkboxes verdes que se tildan en cascada (`constancia`); marco dorado CTA final.

### V07 — `@desarmandolavaina` (`813e3c25...mp4`, 98.3 s)
* **00:00–00:07 | Hook GTA VI:** carretera synthwave Vice City en perspectiva con auto deportivo rojo; explosión a lluvia de caracteres ASCII formando rostro + logo `GTA VI`; fondo Matrix verde con logos giratorios de `Unreal` y `Unity`.
* **00:08–00:18 | Motor RAGE y C++:** placa de circuito con pistas doradas convergiendo en chip central `RAGE`; aparece logo `C++` y caja de engranajes mostrando comunicación directa sin traductor.
* **00:19–00:30 | Línea temporal 1998–2006:** túnel de marcos neón en perspectiva avanzando por años (`1998` Rockstar -> `2005` Unity); auto azul perfilado en ciudad nocturna que hace rayos X mostrando bloque de motor con pistones animados (`RAGE 2006`).
* **00:31–00:44 | Prueba del ping-pong:** mesa azul en perspectiva 3D con dos paletas rojas y pelota blanca con estela punteada de física y anillos de rebote; check verde gigante; transición solar synthwave de regreso a la carretera de GTA VI.
* **00:45–01:02 | Traje a medida:** balanza dorada `RAGE` vs `Unreal`; maniquí con saco naranja, cinta métrica rodeando el torso y alfileres entrando con rebote; carretera escaneada con retícula digital azul; edificio lluvioso púrpura (`Cyberpunk`) donde una varita enciende ventanas una a una (`el cuidado que le ponen`).
* **01:03–01:19 | Scripting y Mods:** fondo de código C++ real/simulado (`#include "rage/fisica.h"`, `class Carro : public Vehiculo`); entra hoja de cuaderno con claqueta `ESCENA 1` y pseudocódigo coloreado (`cuando Lucia entra al banco: suena la alarma / llegan las patrullas`) sincronizado con ilustración de banco y patrullas con sirenas; motor RAGE encerrado en caja de vidrio con candado mientras una pistola de silicona pega accesorios por fuera.
* **01:20–01:33 | Explosión isométrica y CTA:** las 3 capas del juego flotan en pila isométrica 3D (código C++ abajo, guion en medio, mundo renderizado arriba) y colapsan en el chip `RAGE`; regreso a la carretera final.

### V08 — `@neuronvisuals` (`72d53035...mp4`, 17.0 s)
* **00:00–00:06 | Exposición:** plano fijo simétrico de mostrador bajo dos lámparas colgantes (`FAST` con contador `1` trabajando frenético con sello y buzón vs. `SLOW` con contador `7` recostado con manos tras la nuca); jefe central con corbata roja traslada progresivamente la torre de paquetes del lento al rápido.
* **00:06–00:13 | Giro y remate:** el trabajador rápido mira al lento relajado, detiene el trabajo, cruza las manos detrás de la cabeza y su rótulo cambia de `FAST` a `SLOW`; el jefe queda perplejo sosteniendo la caja sin saber dónde ponerla.

### V09 — `@saptakusuma03` (`c9cf0e95...mp4`, 33.6 s)
* **00:00–00:14 | Bloque 1 (Promo SaaS en código):** pantalla dividida horizontal (arriba `Gemini`, abajo `Claude`). Ambas IAs animan idéntico brief: intro atómica orbital -> título serif itálico `Deadline` con reloj regresivo y tarjetas flotantes -> calculadora animada de precios en rupias (`20 × Rp 25rb × 1.5x × 1.4x`) -> tarjeta 3D inclinada con editor de código y dashboard -> contador `353+` y rating -> logo de cierre. *Hallazgo técnico:* Gemini produce layout, motion blur en contadores y timing virtualmente indistinguibles de Claude.
* **00:15–00:29 | Bloque 2 (Showreel Motion Design):** intro de ícono giratorio -> `GEMINI` vs `CLAUDE motion designer` -> demostración de 6 curvas de easing (`linear`, `ease-in-out`, `expo-out`, `back-out`, `elastic`, `bounce`) con esferas corriendo sobre rieles -> estrella morphing sobre fondo azul eléctrico -> patrón generativo de ondas Truchet con cambio de color -> nube de partículas 3D convergiendo en estrella/toroide -> tipografía kinética masiva `EASE` / `LINEAR.` -> pantalla final de créditos (`EVERY FRAME WRITTEN IN CODE`).

### V10 — `@romel.media` (`2b46966e...mp4`, 46.0 s)
* **00:00–00:06 | Hook:** espiral radial de pantallas de Reels colapsando en 3 cartas doradas + ventana de vista previa donde el prompt `> anima una caja` muta a código `<Caja rebote/> <Texto>HOLA</Texto>` ejecutándose en tiempo real.
* **00:06–00:15 | Herramienta 1 — Remotion:** tarjeta blanca de código `Reel.tsx` escribiéndose (`import {useCurrentFrame, spring} from 'remotion'`), barra `RENDER 57% -> 100%`, píldora `SKILLS OFICIALES`, etiqueta `0$` y 3 siluetas indicando gratuidad para personas y pequeñas empresas.
* **00:16–00:23 | Herramienta 2 — HyperFrames:** fondo oscuro con partículas doradas, editor `index.html` (`<div data-start="0">`), película de fotogramas `render 1` vs `render 2` demostrando determinismo cuadro por cuadro (`fotograma 075 / 120`, signo `=`).
* **00:24–00:35 | Herramienta 3 — GSAP y el secreto de las curvas:** gráfico de curva `back.out` junto a texto entrando letra por letra (`SplitText`, `MorphSVG`, `ScrollTrigger`, `100% GRATIS`); pantalla ámbar comparando en vivo dos bloques deslizándose: `CON CURVA · a mano` (suave con aceleración/desaceleración) vs. `LINEAL · de máquina` (rígido).
* **00:36–00:41 | Recapitulación y CTA:** lista de las 3 herramientas con iluminación secuencial y tarjeta de perfil `@romel.media`.

### V11 — `@mindsetdorada` (`43aa4772...mp4`, 66.6 s)
* **00:00–00:04 | Hook financiero:** stickman dorado con corbata parado sobre el extremo ascendente de una línea bursátil que trepa de `$235,577` a `$1,000,000` con barras de volumen debajo; píldora inferior `SOLO` cambia a `LA FORMA MÁS TONTA`.
* **00:05–00:10 | Activación del grupo:** foco cenital sobre `TÚ`; entran 7 amigos grises, aparecen baterías sobre cada cabeza que se cargan de energía y sube el contador `DINERO DEL GRUPO $15,141`.
* **00:11–00:21 | Chat y destinos:** mockup de chat oscuro `LOS DE SIEMPRE · 8 miembros` haciendo scroll rápido de excusas repetidas (`×1 -> ×100 VECES DICHO`); tarjeta blanca `CONFIRMAR · Villa 3 noches`; ilustraciones vectoriales minimalistas de villa en Lago Tahoe y ático en Tokio con el grupo en la azotea.
* **00:22–00:43 | Matemática visual:** pila gigante de dinero `$4,000` junto al personaje solo; la pila se divide en 8 columnas de `$500` sobre los 8 amigos; balanza inclinada (`1 MILLONARIO`) que se nivela al caer 8 bolitas (`8 AMIGOS`); grilla 2×3 de destinos (`TAHOE`, `TOKIO`, `BALI`, `PARÍS`, `MALDIVAS`, `NUEVA YORK`) recorrida por una lupa que agrega `÷8`.
* **00:44–01:02 | Cierre emocional y CTA viral:** guirnalda de luces cálidas sobre el grupo (`VIE SÁB DOM`); flashback a `$0` en la `PARADA` de colectivo; rascacielos iluminándose hasta `$1,023,977` con todo el grupo celebrando en la cima; mockup del chat reenviando el propio video (`MÁNDALO AL GRUPO`).

### V12 — `@migue.baena` (`e89cf924...mp4`, 50.8 s)
* **00:00–00:06 | Hook + Presentación:** mapa 3D estilo documental y escena animada retro sobre talking-head (`Esta SKILL crea VÍDEOS explicativos en Claude`).
* **00:07–00:15 | Catálogo Opuscar:** muestra la web `OPUSCAR The Workbench` (`LEMO-OPUSCAR — 99 FILM STYLES · 15 STATIONS`), recorriendo categorías reales en pantalla: `01 Edit & Documentary`, `02 Painting & Illustration`, `03 Sketch & Board`, `04 Traditional Crafts`, `05 Print & Printmaking`, `06 Graphic & Type`.
* **00:16–00:25 | Demostración del pipeline en terminal:** prompt `A tiny robot's first day in a big city`; ventana de terminal ejecutando `drawFrame()`, `score.compose()`, `voice.speak()`, `sfx.mix()`, conectados a bloques `Every frame`, `Music`, `Voiceover`, `Sound effects`.
* **00:26–00:46 | Estilo propio de marca:** captura de sección `Make a style your own` mostrando cómo transforma un póster `Swiss Motion Graphics` (`neue musik`) en un estilo 3D `Material Grid` respetando la misma retícula y ritmo; aclara explícitamente que no usa modelos generativos de video y que la skill es gratuita.

### V13 — `@romel.media` (`92d04993...mp4`, 66.9 s)
* **00:00–00:13 | Problema:** carrusel 3D de pantallas flotantes con etiquetas de error (`Haz zoom aquí`, `El texto se corta`, `No se entiende`) demostrando el costo de corregir manualmente en cada prompt frente a tener reglas permanentes.
* **00:14–00:25 | Regla 1 (Cámara estimulante):** comparativa lado a lado de dos teléfonos: el izquierdo estático (`×`) vs. el derecho haciendo zoom-in/zoom-out dinámico sobre cada botón y precio (`✓`) para generar movimiento cada segundo.
* **00:26–00:32 | Regla 2 (Cuidado tipográfico):** comparativa de títulos apareciendo: `REGLAS PAR` cortado a mitad (`×`) vs. frase íntegra `TRES REGLAS PARA EDITAR` (`✓`).
* **00:33–00:40 | Regla 3 (Semántica visual):** comparativa entre adornos abstractos sin sentido (`×`) vs. tarjetas numeradas `1 2 3` explicando directamente lo narrado (`✓`).
* **00:41–01:02 | QA Cuadro por cuadro y persistencia:** tira de película (*filmstrip*) escaneada automáticamente por el agente tildando cada escena antes de entregar; las 3 reglas se guardan en una caja de sistema persistente para no repetirlas.

### V14 — `@danielgarciapro1` (`c7f9d70e...mp4`, 40.3 s)
* **00:00–00:10 | Diagnóstico:** cuadrado naranja moviéndose robóticamente; prompt deficiente `hazlo moverse... ¿bonito?`; pelota naranja rebotando con física natural (aplastamiento *squash & stretch*) y tarjeta `MOTION.md`.
* **00:11–00:24 | Contenido de `MOTION.md`:** cambio a fondo claro crema; demuestra visualmente cada concepto técnico: curva `outExpo`, **keyframes superpuestos** (barras de timeline `x` y `scale` solapándose), **motion blur** (estela de velocidad), **movimiento escalonado** (5 barras verticales con stagger), **movimiento de cámara** (visor REC) y **sensación física** (pelota mostrando tres perfiles: `ágil`, `pesado`, `calma`).
* **00:25–00:35 | Aplicación como Skill:** switch `Biblia de Motion · SKILL · MOTION.md` activado; prompt corto referenciando el archivo y vista previa de animación fluida resultante.

### V15 — `@piero.ia` (`948c9db0...mp4`, 49.1 s)
* **00:00–00:15 | Presentación de Opuscar:** tarjetas de videos animados orbitando el logo de Claude sobre fondo blanco cuadriculado; ícono de limón `Opuscar` y contador gigante `99` estilos (`PIZARRA`, `DIBUJOS ANIMADOS`, `ACUARELA`, `DOCUMENTAL`).
* **00:16–00:28 | Flujo y código cuadro por cuadro:** caja de prompt `Un video de 30 segundos sobre cómo se ceba un mate, en acuarela`; checklist en vivo (`Historia`, `Voz`, `Storyboard`, `Música`, `Efectos`); muestra 3 tarjetas de código ilustrativo (`acuarela.js`, `ukiyoe.js`, `pizarra.js` con llamadas `dibujar()`, `trazo()`, `relleno()`).
* **00:29–00:44 | Estilo personalizado:** arrastrar `Imágenes que te gustan` + `Videos que te gustan` + paleta de 5 colores + logo para guardar un estilo reutilizable `Tu estilo`.

### V16 — `@geroparrado` (`a4bcbe2b...mp4`, 46.2 s)
* **00:00–00:04 | Hook y descomposición 3D:** muestra la referencia viral (estación Chevron con texto gigante detrás) junto a su recreación (edificio oscuro con `PARA LOGRAR EL PRÓXIMO CIERRE?`); explota el cuadro en **3 capas 3D separadas en profundidad**.
* **00:05–00:16 | Paso 1 (Assets separados en Google Flow):** muestra Chrome en `labs.google/flow` pidiendo generar por separado `el fondo`, `el piso` y `lo que muestras` (edificio recortado) para poder animar cada plano independientemente.
* **00:17–00:25 | Paso 2 (Tipografía integrada en profundidad):** fuente gruesa **`Rubik Black`** en verde oscuro con sombra suave colocada **en capa intermedia (`z-index`) detrás del edificio** y delante del fondo.
* **00:26–00:41 | Paso 3 (Pop-up y framerate cinematográfico):** los planos emergen rotando en X como un libro pop-up; las palabras aparecen sincronizadas con la voz; comparativa directa `liso` (30–60 fps) vs. `entrecortado ✓` (~12 fps) demostrando que bajar la cadencia le da textura analógica de cine.

### V17 — `@alandaitch` (`6619d7f6...mp4`, 51.2 s)
* **00:00–00:18 | Contexto:** talking-head con B-roll de cuadrícula oscura de animaciones geométricas en naranja terracota y azul acero; explica que la clave no es solo el modelo sino las instrucciones de dirección visual.
* **00:19–00:44 | Las 8 reglas exactas en pantalla (visualizadas en vivo):**
  1. *"Primero, proponé una acción visual por bloque y después construí la animación."* (Bloques de guion mapeados a íconos geométricos).
  2. *"Usá como máximo cuatro palabras por escena, aparte de los subtítulos."*
  3. *"Convertí las ideas en acciones."* (Órbita/rebote físico).
  4. *"Dibujá las analogías del guion literalmente."* (Ejemplo real: `"aguja en un pajar"` dibuja un montón de líneas de paja con una aguja blanca resaltada).
  5. *"Mostrá las magnitudes con escala, enfocá lo importante."* (Círculo gigante vs. diminuto).
  6. *"Conservá elementos entre escenas para que se vea cómo se transforman."* (Círculo azul cruza entre 3 fotogramas mutando a naranja y a estrella).
  7. *"Sincronizá cada acción clave con la palabra correspondiente."* (Playhead pasando sobre bloques de palabras).
  8. *"Dejá una imagen final clara en cada escena."* (3 frames terminados tildados con check verde).

### V18 — `@martivegara.yt` (`ff4178e0...mp4`, 63.5 s)
* **00:00–00:07 | Hook y mapa de 7 pasos:** fondo papel crema con avatar 2D con anteojos señalando desde esquina inferior derecha; sello `¿CÓMO?` + tarjeta amarilla `¿MONETIZAR?`; tablero de 7 pasos numerados.
* **00:08–00:29 | Pasos 1 a 4 (Setup único):** (1) App local con terminal/código (prohibido chat web); (2) Crear carpeta `Vídeos IA`; (3) Abrir sesión en modo `Local` apuntando a esa carpeta para crear archivos (`guion.md`, `voz.mp3`); (4) Pegar prompt maestro de 52 líneas (texto legible en `00:25`: *"Eres mi director de animación y montador de reels. Vamos a hacer reels verticales animados en 2D con personajitos, en formato NOVATO vs PRO: dos muñecos hacen la misma tarea a la vez..."*); el agente revisa la PC e instala automáticamente `Animar`, `Voz` y `Montar`.
* **00:30–00:58 | Pasos 5 a 7 (Producción por línea + Iteración):** (5) Escribir una línea (`un novato y un pro abriendo su canal de youtube`) -> checklist automático (`Guion -> Voz -> Escenas -> Subtítulos -> Revisión`); (6) Corregir en lenguaje natural (`hazlo más visual` transforma una lista aburrida en escena nocturna animada); (7) Publicación constante de un solo nicho.

### V19 — `@skillpedia.es` (`f3b07cdf...mp4`, 43.5 s)
* **00:00–00:08 | Hook contra cursos pagos:** fondo cuadriculado claro, avatar canguro con gafas en stepper vertical izquierdo; tarjeta `US$ 97` tachada por sello verde `GRATIS` y cronómetro `0:30`.
* **00:09–00:18 | Pasos 1 y 2 (HyperFrames):** abrir agente de código local; instalar skill `hyperframes` (muestra `useskillpedia.com`); código legible en pantalla (`00:17`): `<div class="clip" data-start="0" data-duration="3">Mi video</div>` y `gsap.from(".clip", {y:60})`.
* **00:19–00:38 | Paso 3 (Pinterest + Render):** adjuntar referencia de Pinterest + prompt `Haz un Reel de 30 s con este estilo.`; barra automática `1 escribe -> 2 anima -> 3 exporta MP4`; código final legible en `00:29`: `<div id="v" data-composition-id="main" data-duration="37.72">` y comando `npx hyperframes render`.

### V20 — `@viralcuriosidades2` (`33a9ea7a...mp4`, 84.1 s)
* **00:00–00:17 | Hook y carpeta `BKZIP`:** fondo degradado violeta oscuro, 3 mockups de Reels virales (pulpo con 3 corazones, isla de serpientes, frenos de auto, GTA 6, alcohol en cerebro); introduce su carpeta de trabajo `BKZIP` y lista de 5 pasos.
* **00:18–00:55 | Flujo completo:** (1) Abrir carpeta en agente y escribir `Iniciar`; (2) Dar tema (`Por qué el pulpo tiene tres corazones`); (3) Guion con gancho de 2 segundos; (4) Voz con **ElevenLabs**; (5) Dibujo programático en código legible (`00:41`: `export function dibuja(g, t) { fondo(g, "mar"); pulpo(g, 540, 1300); corazones(g, 3); etiqueta(g, "3 CORAZONES"); }`) con subtítulos y SFX; entrega MP4 + miniatura + descripciones eligiendo entre **3 estilos** (`Cine Nocturno`, `Code Art`, `Datos Neón`).
* **00:56–01:19 | Estrategia de retención:** resume los 3 pilares virales (`1. Qué tema escoger`, `2. Cómo empezar para que nadie pase de largo`, `3. Cómo cerrar para que te comenten`) y cierra con CTA de comentarios.

### V21 — `@1.mejor.cada.dia2` (`84d800af...mp4`, 78.8 s)
* **00:00–00:10 | Hook potencial infinito:** píldora blanca fija arriba (`POTENCIAL INFINITO` -> cambia por capítulo), foco cenital sobre figura blanca con anillos concéntricos y signo infinito dorado `∞` trazándose; transición a pila de bloques rectangulares coronada por triángulo dorado (`CONSTRUYE`).
* **00:11–00:27 | Condicionamiento y jaula:** línea punteada `TECHO` desciende aplastando visualmente el espacio; aparecen 3 tarjetas flotantes (`Tu barrio`, `Tu escuela`, `Tu dinero`); barras verticales se cierran formando una jaula (`LO BÁSICO`).
* **00:28–00:41 | Ruptura y acceso global:** los barrotes estallan hacia afuera con explosión de rayos dorados (`NUEVAS REGLAS`); escritorio con laptop proyectando líneas punteadas a 3 íconos dorados (`INFORMACIÓN`, `HERRAMIENTAS`, `MERCADOS`); dos focos enfrentados con signo `=` entre figura común y figura con corona.
* **00:42–01:02 | Rutina, hábitos y transformación:** personaje caminando en círculo punteado infinito (`RUTINA`) junto a barra vertical `AMBICIÓN`; línea de 5 días `LUN MAR MIÉ JUE VIE` iluminando el viernes; bloques (`EXCUSAS`, `PEREZA`, `MIEDO`, `DISTRACCIÓN`) caen y salen volando en rotación al destruirse; flecha de transformación hacia versión dorada con corona (`FORJA`).
* **01:03–01:14 | Bifurcación y escalera:** camino vertical se divide en curva punteada gris (`LO MISMO`) y curva sólida dorada hacia bandera (`TODO`); subida escalón por escalón por escalera dorada hasta clavar la bandera con botón `+ SÍGUEME`.

### V22 — `@cerebug` (`75274179...mp4`, 59.0 s)
* **00:00–00:10 | Hook obsesión nocturna:** habitación oscura 16:9, reloj digital rojo `2:59`, stickman articulado sentado en cama con orbe cian luminoso (`↑`) flotando sobre la cabeza; línea láser cian asciende verticalmente frente a edificio; micro-escenas rápidas: ducha con vapor revelando el orbe, escritorio bajo foco con monitor, cama a las `3:00`.
* **00:11–00:17 | Críticos y brújula:** stickman caminando sobre una nube blanca encima de 3 críticos grises que lo señalan; la nube se disuelve en partículas, cae al nivel del suelo y emerge una brújula dorada brillante sobre su mano.
* **00:18–00:30 | Ascenso y edificio en corte:** plano lateral subiendo escalones que se iluminan en neón cian a cada pisada mientras sostiene libro, saluda a mentor cian y carga laptop; zoom-out revelando edificio de 4 niveles en corte transversal con figuras doradas arriba y un rayo cian en zigzag trazando la ruta de las escaleras.
* **00:31–00:42 | Contraste del sótano:** cámara baja al subsuelo gris donde trabajadores encorvados frente a monitores se hunden progresivamente mientras arriba brillan los escalones cian.
* **00:43–00:54 | Carrera final y clímax:** el protagonista corre escaleras arriba con *speed lines* cian pasando junto a figuras doradas que aplauden, llega a la azotea nocturna y toca el orbe gigante `↑` detonando chispas y confeti radial.

---

## FASE 3 Y FASE 8. INGENIERÍA INVERSA Y CATÁLOGO TÉCNICO DE COMPONENTES

Este catálogo unifica la ingeniería inversa (Fase 3) con las fichas operativas (Fase 8) de **todos los componentes recurrentes observados en los 22 videos**, listos para ser programados por Antigravity sin edición manual.

| ID | Componente Técnico | Categoría | Referencias & Timestamps | Comportamiento y Función Narrativa | Implementación y Librerías | Parámetros clave & Física | Dif. |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **C01** | **Volumetric Spotlight Cone** | Iluminación / Fondo | V01 (00:21, 00:37), V11 (00:05), V21 (00:00), V22 (00:08) | Trapecio/triángulo SVG o `clip-path` con gradiente lineal vertical (`rgba(255,255,255,0.18)` a `0`) + blur suave; aísla al protagonista en el espacio negativo. | SVG `<polygon>` + `<linearGradient>` + CSS `filter: blur()`. | `topWidth`, `bottomWidth`, `opacity`, `tintColor`, `swayAngle` (sine wave). | Baja |
| **C02** | **Glowing Silhouette / Articulated Stickman** | Personajes | V01 (00:08), V02 (00:00), V06 (00:00), V11 (00:00), V21 (00:00), V22 (00:18) | Figura geométrica (cápsula+círculo o esqueleto con articulaciones `<g>` rotables) con `drop-shadow` doble; comunica estado emocional por color (gris vs. oro/cian). | SVG modular por grupos (`#torso`, `#armL`, `#legL`) + GSAP `transformOrigin`. | `fill`, `glowRadius`, `limbAngles[]`, `walkCyclePhase`. | Baja–Media |
| **C03** | **Kinetic Subtitles: Selection-Box Highlight** | Tipografía | V06 (00:07), V07 (00:00), V19 (00:04), V20 (00:02) | La palabra activa queda encerrada en un rectángulo de borde azul `#3B82F6` con 4 nodos cuadrados blancos en las esquinas (estética Figma/editor). Ancla la vista sin tapar el arte. | HTML/CSS `span.active` + 4 pseudo/div corners + timestamps JSON. | `wordTimestamps[]`, `boxColor`, `padding`, `springScale` (`back.out(1.4)`). | Baja |
| **C04** | **Kinetic Subtitles: Word-Opacity / Highlight** | Tipografía | V01 (00:00), V03 (00:00), V21 (00:00) | Frase de 3–5 palabras donde las futuras están en gris/opacidad 35% y la hablada salta a blanco puro o dorado. Mantiene lectura predictiva. | Remotion / GSAP leyendo `transcript.json`. | `inactiveColor`, `activeColor`, `accentWords[]`, `yPosition` (Safe Zone). | Baja |
| **C05** | **Depth-Layered Z-Index Title (Behind Subject)** | Cinematografía / Tipo | V16 (00:00, 00:18, 00:24) | Título masivo (`Rubik Black`) con sombra suave intercalado *entre* el fondo y el PNG recortado del sujeto; crea ilusión de espacio 3D real. | 3 capas absolutas (`z:1` fondo, `z:2` texto, `z:3` piso+sujeto PNG). | `fontSize`, `zIndex`, `parallaxFactor`, `posterizeFps: 12`. | Media |
| **C06** | **SVG Path Self-Drawing (Trim Paths)** | Motion Graphics | V01 (00:57), V02 (01:18), V05 (00:06), V06 (01:12), V11 (00:00), V21 (00:02, 01:06) | Curvas de Gauss, gráficos bursátiles, signos infinito o rutas se dibujan progresivamente sincronizados con la narración. | SVG `stroke-dasharray` + `stroke-dashoffset` (o GSAP/Remotion `interpolate`). | `pathLength`, `progress (0..1)`, `ease: 'power2.out'`, `glowFilter`. | Baja |
| **C07** | **Animated Odometer / Rolling Counter** | Datos | V02 (00:45, 01:28), V09 (00:11), V11 (00:00, 00:52), V15 (00:09) | Números de dinero, vistas o años escalan con easing exponencial y opcionalmente blur vertical durante el giro rápido. Comunica magnitud instantánea. | JS `interpolate` + `toLocaleString()` + CSS `filter: blur(y)` proporcional a `velocity`. | `from`, `to`, `prefix`, `suffix`, `ease: 'expo.out'`. | Baja |
| **C08** | **Mechanical Balance Scale** | Metáfora Física | V02 (00:21), V06 (00:40), V07 (00:45), V11 (00:35) | Viga pivoteada en su centro con dos platillos que mantienen horizontalidad (`rotation: -beamAngle`) mientras la viga oscila con amortiguación elástica. | SVG `<g id="beam">` + `spring` con rebote (`damping: 10`). | `leftWeight`, `rightWeight`, `maxTiltDeg`, `springStiffness`. | Media |
| **C09** | **UI / Chat / Phone Mockup Simulator** | Interfaces | V04 (00:09), V09 (00:09), V11 (00:11, 00:58), V18 (00:17), V19 (00:09), V20 (00:18) | Ventanas macOS, iPhone, chats oscuros con mensajes entrando en cascada, sliders moviéndose y cursores haciendo clic real. | HTML/CSS Flexbox/Grid + animaciones GSAP/Remotion. | `messages[]`, `typingSpeedCps`, `cursorPath`, `scrollOffsetY`. | Baja–Media |
| **C10** | **3D Perspective Card Carousel / Glassmorphism** | 3D CSS / UI | V09 (00:09), V10 (00:01), V13 (00:00–00:59) | Tarjetas translúcidas con borde iluminado y `backdrop-filter: blur()` dispuestas en arco o perspectiva 3D sobre retícula luminosa de suelo. | CSS `perspective: 1200px`, `transform-style: preserve-3d`, `rotateY`, `translateZ`. | `radius`, `angleStep`, `activeIndex`, `glassOpacity`, `borderGlow`. | Media |
| **C11** | **Editorial Paper + Rubber Stamp + Sticky Note** | Textura / Estilo | V04 (00:03, 00:17), V15 (00:00), V18 (00:04, 00:26), V19 (00:08) | Fondo crema con ruido fractal SVG (`feTurbulence`), sellos que caen desde escala `2.2 -> 1.0` con golpe y sacudida, y post-its rotados ±4°. | SVG `<filter>` grain + HTML cards + `ease: 'back.out(1.2)'` + micro camera shake. | `grainOpacity: 0.04`, `stampAngle`, `impactShakePx: 6`. | Baja |
| **C12** | **Scanner Reticle & Callout Pointer** | HUD / Énfasis | V05 (00:01, 00:27), V11 (00:41), V17 (00:30) | Cuatro esquinas `[ ]` o lupa circular que se ajustan dinámicamente sobre un rasgo (ojos, boca, aguja, tarjeta) dirigiendo la atención. | SVG `<path>` de 4 esquinas + interpolación de `x, y, w, h`. | `targetRect`, `bracketSize`, `pulseOpacity`. | Baja |
| **C13** | **Virtual Camera Rig (Zoom/Pan/Shake)** | Cinematografía | V07, V10, V13 (00:17), V14 (00:21), V22 (00:25) | Contenedor padre que envuelve la escena aplicando `scale`, `translate(x, y)` y micro-rotación o trauma-shake en golpes sonoros. Elimina rigidez estática. | Wrapper `<div>` / `<Camera>` con `transform: translate3d() scale()`. | `zoomKeyframes`, `focusPoint`, `driftAmplitude`, `shakeTrauma`. | Baja |
| **C14** | **Cutaway Cross-Section & Isometric Exploded Stack** | Diagramas | V06 (00:52), V07 (00:26, 01:23), V16 (00:03), V22 (00:25) | Cortes anatómicos/arquitectónicos o capas apiladas en ángulo isométrico (`rotateX(55deg) rotateZ(-45deg)`) que se separan verticalmente para explicar arquitectura interna. | SVG por capas + CSS 3D `rotateX/Z` + `translateZ` escalonado. | `layerGapPx`, `isoAngle`, `explodeProgress (0..1)`. | Media |
| **C15** | **Procedural Particle / Burst / Rain / Shatter** | Efectos / Física | V01 (00:31), V02 (00:06), V06 (00:25), V09 (00:24), V21 (00:28, 00:57), V22 (00:53) | Lluvia diagonal en loop, flujo de partículas de energía entre tanque y cuerpo, barrotes/bloques explotando con rotación y gravedad, o nube 3D de puntos. | Canvas 2D determinista (semilla fija por frame `t`, **nunca `Math.random()` sin seed**) o Three.js `Points`. | `seed`, `count`, `velocity`, `gravity`, `drag`, `colorRamp`. | Media |
| **C16** | **Posterize-Time (Stop-Motion 12–15 FPS)** | Postprocesamiento | V16 (00:33–00:36) | Cuantiza el tiempo `t` de la animación a pasos discretos (`Math.floor(frame / 2) * 2` en base 30 fps) para emular cine analógico y ocultar suavidad artificial de computadora. | Función pura sobre `frame` o `gsap.ticker` / tiempo discreto. | `baseFps: 30`, `targetFps: 12 | 15`, `jitterPx`. | Baja |
| **C17** | **Multi-Modal Easing & Overlapping Keyframes** | Física Motion | V09 (00:18), V10 (00:32), V14 (00:15–00:23) | Separar el timing de posición (`x/y`), escala (`scale`) y opacidad para que se solapen en vez de moverse en bloque, y elegir curvas con personalidad (`ágil`, `pesado`, `calma`). | GSAP Timeline con offsets relativos (`-=0.18`) o Remotion `spring()`. | `overlapSec`, `easeProfile`, `motionBlurSamples`. | Baja–Media |
| **C18** | **Persistent Element Morphing (Continuidad)** | Transición Semántica | V09 (00:20), V17 (00:34–00:37) | Un objeto clave de la escena A permanece en pantalla y muta de forma/posición/color para convertirse en el núcleo de la escena B, evitando cortes bruscos. | GSAP `MorphSVG` / Flubber / interpolación compartida de estado. | `fromPath`, `toPath`, `sharedId`, `duration`. | Media |

---

## FASE 4. RECONSTRUCCIÓN DE ESTILOS VISUALES Y REGLAS IMPLÍCITAS DE CALIDAD

Los 22 videos demuestran que el aspecto "profesional" no proviene de complejidad excesiva, sino de **disciplina estricta en cuatro sistemas de diseño**:

1. **Sistema Dark Neon / Simbólico (`V01`, `V02`, `V05`, `V11`, `V21`, `V22`):**
   * *Paleta:* Fondo `#07070A`–`#0D0E12` (nunca negro `#000` plano sin viñeta ni grilla de puntos al 4–7%); elementos pasivos `#4B5563`–`#6B7280`; protagonismo `#FFFFFF` + **un único color de acento semántico** por video (ámbar `#F59E0B` en `V01`/`V11`/`V21` o cian `#22D3EE` en `V22`).
   * *Regla implícita:* 60–70% de espacio negativo obligatorio; un suelo punteado horizontal ancla psicológicamente todas las metáforas; el brillo (`glow`) solo se asigna al concepto ganador.
2. **Sistema Infografía Didáctica Color (`V06`, `V07`, `V20`):**
   * *Paleta:* Gradiente oscuro profundo (`#0F172A` -> `#1E1B4B` o `#2E1065`), piso en perspectiva con retícula suave, objetos vectoriales con contornos definidos y relleno plano o gradiente de 2 tonos; alto contraste en píldoras de título (`#FACC15`, `#3B82F6`, `#EC4899`).
   * *Regla implícita:* cada afirmación abstracta se baja a un diagrama medible (tanque, balanza, barra, corte transversal) y el subtítulo ocupa el tercio superior para despejar el escenario central.
3. **Sistema Editorial Papel / Cuaderno (`V04`, `V15`, `V16`, `V18`, `V19`):**
   * *Paleta:* Papel cálido `#F4F1EA` o cuadriculado `#F8FAFC` con líneas `#E2E8F0`; tinta principal `#111827`; acento editorial único (rojo `#DC2626` en `V04`/`V18`, violeta `#7C3AED` en `V15`, verde oliva oscuro en `V16`).
   * *Tipografía:* Emparejamiento deliberado de 3 roles: **Display condensada/bold** (títulos), **Serif itálica** (énfasis humano/editorial) y **Monospace pequeña** (`// paso 1 · la web`) para sensación de método técnico.
4. **Sistema Motion Cinematográfico / Pop-Up (`V09`, `V10`, `V13`, `V14`, `V16`):**
   * *Personalidad del movimiento:* jamás `linear`; anticipación antes de salidas; superposición de keyframes; movimiento de cámara perceptible cada ≤1.5s; en estilo pop-up (`V16`), posterización a 12–15 fps para textura orgánica.

---

## FASE 5, FASE 6 Y AMPLIACIÓN TÉCNICA: APRENDIZAJE EXTRAÍDO DE LOS VIDEOS E INVESTIGACIÓN DE TECNOLOGÍAS

### A. Extracción forense de lo enseñado por los creadores (con nivel de certeza)

| Video & Timestamp | Qué enseña/demuestra | Herramienta / Recurso | Comando / Código / Regla visible | Aplicabilidad en Antigravity | Certeza |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **V04** (00:09–00:39) | Web SaaS cerrada para generar videos animados desde 1 frase | `clipora.app` (web comercial con prueba gratis) | Flujo UI web (no es agente de código) | **No aplica** como motor en Antigravity; el video promocional sí sirve como referencia de estilo Editorial Papel | Hecho observable |
| **V09** (00:00–00:29) | Benchmark real lado a lado de código motion design | **Gemini** vs **Claude** | `EVERY FRAME WRITTEN IN CODE` (easing, Truchet, partículas 3D, UI) | **Directa:** valida empíricamente que Gemini (motor de Antigravity) alcanza paridad visual con Claude | Hecho observable |
| **V10** (00:06–00:35) | Stack gratuito de 3 herramientas para video programático | **Remotion**, **HyperFrames**, **GSAP** | `Reel.tsx` (`useCurrentFrame`, `spring`), `index.html` (`data-start`), `animacion.js` (`back.out`, `SplitText`, `MorphSVG`, `ScrollTrigger`) | **Directa y núcleo técnico:** las 3 corren localmente en Windows con Node.js desde la terminal de Antigravity | Hecho + Evidencia verificable |
| **V12** (00:07–00:45) & **V15** (00:05–00:42) | Skill de catálogo cinematográfico con 66–99 estilos + estilo propio de marca | **Lemo Opuscar** (`OPUSCAR The Workbench`) | `drawFrame()`, `score.compose()`, `voice.speak()`, `sfx.mix()` + archivos de estilo por estética (`acuarela.js`, `pizarra.js`) | **Alta:** el patrón de skill modular por estilos es 100% replicable en Antigravity (y cualquier `SKILL.md` compatible puede cargarse en `.agent/skills/`) | Hecho observable (repo/URL externa requiere verificación web en PC) |
| **V13** (00:15–00:54) | 3 reglas persistentes + auto-revisión cuadro por cuadro | Sistema de reglas persistentes de agente | 1) Movimiento de cámara estimulante; 2) Nunca cortar texto a la mitad; 3) Visuales explicativos + inspección *filmstrip* | **Directa:** se codifica en `.agent/rules/` o en el `SKILL.md` y se ejecuta mediante captura de frames + visión multimodal de Antigravity | Hecho observable |
| **V14** (00:09–00:31) | Skill de física de animación profesional | **`MOTION.md`** ("Biblia de Motion") | Easing (`outExpo`), keyframes solapados (`x`+`scale`), motion blur, stagger, cámara, peso emocional (`ágil`/`pesado`/`calma`) | **Directa:** incluir un `MOTION_DESIGN.md` dedicado resuelve el problema #1 de las animaciones robóticas | Hecho observable |
| **V16** (00:05–00:38) | Flujo híbrido de capas generadas + profundidad + stop-motion | **Google Flow** (`labs.google/flow`) + código | Generar fondo, piso y objeto por separado -> `Rubik Black` detrás -> pop-up -> framerate entrecortado | **Directa:** Antigravity puede controlar Chrome/browser o usar assets PNG recortados y componerlos con `z-index` + 12–15 fps | Hecho observable |
| **V17** (00:19–00:44) | 8 reglas de dirección visual para single-prompt | Prompt de dirección visual (probado en modelo avanzado) | 1 acción/bloque; ≤4 palabras/escena; ideas→acciones; analogías literales; escala; persistencia; sync palabra; frame final limpio | **Directa:** núcleo del módulo `CREATIVE_DIRECTION.md` de nuestra Skill | Hecho observable |
| **V18** (00:08–00:55) | Setup único en carpeta local con autoinstalación | Agente de código en modo local + prompt de 52 líneas | Crear carpeta -> sesión local -> agente instala herramientas de animación/voz/montaje -> 1 línea de idea -> iteración como editor | **Directa:** modelo exacto de trabajo por encargo en Antigravity | Hecho observable |
| **V19** (00:13–00:38) | Flujo en 3 pasos con HyperFrames + referencias Pinterest | Skill **`hyperframes`** (`useskillpedia.com`) + Pinterest | `<div class="clip" data-start="0" data-duration="3">`, `gsap.from(".clip",{y:60})`, `npx hyperframes render` | **Directa:** Antigravity acepta capturas de Pinterest y puede ejecutar HyperFrames o Playwright+GSAP vía Node.js | Hecho observable |
| **V20** (00:13–00:55) | Carpeta con 3 estilos + guion + ElevenLabs + código Canvas | Carpeta **`BKZIP`** + **ElevenLabs** | `export function dibuja(g, t) { fondo(g,"mar"); pulpo(g,540,1300); ... }` | **Directa:** demuestra que una librería de primitivas Canvas (`dibuja(g, t)`) da velocidad y estética ilustrada | Hecho observable |

### B. Ficha técnica verificada de tecnologías y herramientas reales

| Herramienta | Sitio / Repo oficial | Función audiovisual | Componentes que reproduce | Licencia / Costo | Windows / Antigravity / GPU | Internet / API paga |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Remotion** | `remotion.dev` / `github.com/remotion-dev/remotion` | Framework React+TS para programar videos y renderizar MP4 con Chromium + FFmpeg. | Todos los 2D/UI/Datos/Tipografía (`V01–V02`, `V04–V07`, `V09–V21`) y 3D con R3F (`V08`). | Fuente disponible; **Gratis** para individuos y empresas ≤3 personas. | Windows ✓ / Antigravity ✓ / GPU opcional (CPU suficiente en 2D). | Solo al instalar npm / Sin API paga. |
| **GSAP (GreenSock)** | `gsap.com` / `github.com/greensock/GSAP` | Motor profesional de timelines, easing, `SplitText`, `MorphSVG`, `MotionPath`. | Física orgánica, staggers, texto letra por letra, morphing (`V09`, `V10`, `V14`, `V19`). | Licencia estándar **100% gratuita** (incluye plugins bonus). | Windows ✓ / Antigravity ✓ / Sin GPU. | No (local npm) / Sin API paga. |
| **Playwright + HTML/CSS/SVG/Canvas** | `playwright.dev` / `github.com/microsoft/playwright` | Motor determinista universal: controla Chromium headless cuadro a cuadro para capturar frames y pasar a FFmpeg. | **Reproduce el 100% de HyperFrames y estilos HTML/Canvas** sin depender de paquetes de terceros. | Apache 2.0 (**100% Gratis**). | Windows ✓ / Antigravity ✓ / CPU suficiente. | Solo al instalar / Sin API paga. |
| **FFmpeg** | `ffmpeg.org` | Codificación MP4 (H.264/AAC), mezcla multipista de voz+SFX+música, *sidechain ducking*, extracción de frames para QA. | Ensamblaje final y postproducción sonora de **todos** los videos. | LGPL/GPL (**100% Gratis**). | Windows ✓ (vía `winget`) / Antigravity ✓ / GPU opcional. | No / Sin API paga. |
| **Three.js + React Three Fiber** | `threejs.org` / `docs.pmnd.rs/react-three-fiber` | Gráficos 3D WebGL en navegador (partículas 3D, cámaras orbitales, personajes low-poly). | Partículas 3D (`V09`), tarjetas 3D avanzadas (`V13`), escenas 3D estilizadas (`V08`). | MIT (**100% Gratis**). | Windows ✓ / Antigravity ✓ / Beneficia de GPU (funciona con SwiftShader/ANGLE en CPU). | No / Sin API paga. |
| **Motion Canvas** | `motioncanvas.io` / `github.com/motion-canvas/motion-canvas` | Editor y librería TS basada en generadores para videos técnicos/explicativos. | Infografías técnicas, código animado, diagramas (`V02`, `V07`, `V10`). | MIT (**100% Gratis**). | Windows ✓ / Antigravity ✓ (mejor para uso interactivo que headless puro). | No / Sin API paga. |
| **Manim Community** | `manim.community` / `github.com/ManimCommunity/manim` | Motor Python para animación matemática, geométrica y gráficos vectoriales de precisión. | Curvas, gráficos estadísticos, física y geometría pura (`V01`, `V02`, `V06`). | MIT (**100% Gratis**). | Windows ✓ / Antigravity ✓ / CPU suficiente. | No / Sin API paga. |
| **Blender (API Python `bpy`)** | `blender.org` | Motor 3D cinematográfico completo automatizable vía scripts Python. | Personajes 3D con iluminación y materiales reales (`V08`, alternativa open-source a `V03`). | GPL (**100% Gratis**). | Windows ✓ / Antigravity ✓ / GPU recomendada para Cycles (Eevee corre rápido). | No / Sin API paga. |
| **Edge TTS (`edge-tts`)** | `github.com/rany2/edge-tts` | Síntesis de voz neuronal en español (Argentina, México, España, Colombia) + subtítulos/timestamps por palabra. | Narración completa de todos los videos con calidad alta a costo cero. | LGPL (**100% Gratis**). | Windows ✓ (Python) / Antigravity ✓ / Sin GPU. | Sí (internet) / **Sin API paga**. |
| **Faster-Whisper / WhisperX** | `github.com/SYSTRAN/faster-whisper` | Alineación forzada de audio a `transcript.json` con timestamps exactos al milisegundo por palabra. | Sincronización perfecta de subtítulos y acciones visuales (`V01–V22`). | MIT (**100% Gratis**). | Windows ✓ / Antigravity ✓ / Corre muy rápido en CPU (`small`/`medium` int8). | Solo primera descarga de modelo / Sin API paga. |
| **ElevenLabs** (Opcional) | `elevenlabs.io` | Síntesis vocal de máxima expresividad + generación de SFX por texto (`Sound Effects API`). | Voces dramáticas (`V01`, `V03`, `V20`) y SFX a medida. | Freemium / API paga por caracteres. | Windows ✓ / Antigravity ✓ / Nube. | Sí / Tier gratuito limitado, luego pago. |
| **HyperFrames / Lemo Opuscar** (Emergentes en los videos) | Mencionados en `V10`, `V12`, `V15`, `V19` (`useskillpedia.com`) | Skills / wrappers HTML+GSAP -> MP4 creados para agentes de código. | Flujo rápido de HTML a MP4 (`V10`, `V19`) y librería multiestilo (`V12`, `V15`). | Reportados como gratuitos en los videos (verificar licencia y origen real antes de instalar). | Windows ✓ (Node.js) / Antigravity ✓ (formato `SKILL.md`). | Verificar repo oficial antes de usar. |

### C. Cómo pasa Antigravity de una idea escrita a un MP4 terminado
Lo que **Antigravity hace nativamente** es: razonamiento creativo, lectura/escritura de archivos locales, ejecución de comandos en terminal Windows (PowerShell/Node/Python/FFmpeg), uso del navegador integrado para previsualizar, y **visión multimodal** para inspeccionar capturas PNG de su propio render. Lo que **depende de herramientas locales** (instaladas una sola vez en Windows) es: Node.js + npm (Remotion/GSAP/Playwright), Python (`edge-tts`, `faster-whisper`), FFmpeg (ensamblaje y audio) y, solo si el encargo pide estética fotográfica/3D CGI híbrida (`V03`/`V16`), generación de activos externos o Blender.

---

## FASE 7. RECONSTRUCCIÓN DE PROCESOS DE PRODUCCIÓN (CREATOR VS. ANTIGRAVITY)

1. **Familia F1 (`V01`, `V02`, `V05`, `V11`, `V21`, `V22` — Dark Minimal / Simbólico):**
   * *Proceso probable del creador:* Guion psicológico -> voz en ElevenLabs -> proyecto Remotion o HTML+GSAP con librería propia de siluetas/spotlights SVG -> render MP4 -> música y SFX agregados en código o CapCut.
   * *Proceso directo en Antigravity:* (1) Escribe guion con hook <2.5s; (2) Genera `voice.mp3` + timestamps palabra por palabra (`edge-tts` + `faster-whisper`); (3) Genera `storyboard.json` asignando 1 metáfora literal por bloque y timestamps exactos; (4) Crea proyecto temporal Remotion o HTML/GSAP+Playwright en 1080×1920 (o 1920×1080 para `V02`/`V22`) con componentes SVG puros, cámara virtual y subtítulos en Safe Zone; (5) Sintetiza/mezcla SFX en los milisegundos de evento + música con *ducking* vía FFmpeg; (6) Renderiza MP4; (7) Extrae *contact sheet* de fotogramas clave, los inspecciona visualmente, corrige solapamientos o cortes y re-renderiza la versión final.
2. **Familia F2 (`V06`, `V07`, `V20` — Infografía Didáctica Color):**
   * *Proceso probable del creador:* Evidenciado en `V20`: prompt de tema -> guion -> ElevenLabs -> código Canvas 2D (`dibuja(g, t)`) con funciones vectoriales por escena + subtítulos de *bounding-box* azul + SFX por evento.
   * *Proceso directo en Antigravity:* Igual al flujo anterior, pero utilizando **HTML5 Canvas 2D o SVG ilustrado por capas** dentro de Remotion/Playwright con reloj determinista (`t = frame / 30`), implementando componentes de datos (tanques, balanzas, curvas, cortes transversales) y el componente `C03` (caja de selección azul en subtítulos) o variante original adaptada al tema.
3. **Familia F3 (`V04`, `V15`, `V18`, `V19` — Editorial Papel + UI):**
   * *Proceso probable del creador:* HTML/CSS + GSAP (HyperFrames) aprovechando que las interfaces (ventanas, teléfonos, botones, tarjetas, grillas) son triviales y ultra-nítidas en DOM/CSS.
   * *Proceso directo en Antigravity:* **HTML + CSS + GSAP + Playwright + FFmpeg** (la opción más limpia y rápida para mockups UI). Carga fuentes Google Fonts locales/cacheadas, aplica textura de papel SVG, anima tarjetas/sellos/post-its sincronizados con `transcript.json`, valida visualmente y exporta MP4.
4. **Familia F4 (`V09`, `V10`, `V12`, `V13`, `V14`, `V16`, `V17` — Motion Cinematográfico / Pop-Up):**
   * *Proceso probable del creador:* Para `V09`/`V10`/`V13`/`V14`/`V17`, código puro (Remotion/GSAP/Three.js) guiado por `MOTION.md` y reglas de dirección visual. Para `V16`, generación de 3 imágenes separadas en Google Flow + composición en capas con `z-index` y posterización a 12 fps.
   * *Proceso directo en Antigravity:* Aplica estrictamente `MOTION_DESIGN.md` (curvas `expo.out`/`back.out`, keyframes solapados, motion blur, cámara 3D CSS). Si el encargo pide estilo pop-up (`V16`), usa imágenes separadas (propias, libres o generadas en Google Flow con recorte alfa) y aplica el cuantizador `C16` a 12–15 fps.
5. **Familia F5 (`V03`, `V08` — 3D Narrativo):**
   * *Proceso probable del creador:* `V03` combina clips generados por IA de video 3D (con audio residual en inglés observable en 00:25) + locución en español y subtítulos cinéticos. `V08` usa rigs 3D minimalistas en Blender o Three.js.
   * *Proceso directo en Antigravity:* Para estilo `V08` (3D geométrico minimalista), Antigravity programa directamente la escena en **Three.js / React Three Fiber** o un script Python de **Blender** (`bpy`) y la renderiza a MP4. Para estilo `V03` (personajes 3D CGI fotorrealistas/Pixar), Antigravity orquesta los clips de video provistos o generados, limpia audio residual, aplica grading/ritmo en Remotion/FFmpeg y añade subtítulos cinéticos, líneas neón y diseño sonoro preciso.

---

## FASE 9. NARRATIVA, CREATIVIDAD Y RETENCIÓN (PRINCIPIOS EXTRAÍDOS)

1. **Primer fotograma autocontenido (0.0 s):** ningún video empieza en negro vacío. Desde el frame 0 ya existe un conflicto visual: 1 contra 1 (`V06`), barra de cansancio subiendo (`V02`), reloj `2:59` (`V22`), o el protagonista en foco cenital (`V01`, `V21`).
2. **Hook de ruptura cognitiva (<2.5 s):** contradice una creencia aceptada (*"A la mierda la disciplina"*, *"El dinero no le paga al que más se cansa"*, *"Hacerse rico solo es la forma más tonta"*) o plantea una pregunta con trampa (*"¿Quién se pone mamado más rápido?"*).
3. **Traducción literal de metáforas (Anti-decoración):** una animación decorativa (partículas al azar, círculos girando) distrae y hace perder atención; una animación semántica **dibuja literalmente la analogía** (una aguja en un pajar, barrotes que se rompen al hablar de libertad, una balanza que se equilibra al dividir entre 8).
4. **Regla de densidad verbal (≤4 palabras en escena):** el texto en escena funciona como sello conceptual (`PARAR DUELE MÁS`, `NO ALCANZA`, `3 CORAZONES`), nunca como transcripción.
5. **Contraste visual de escala y cantidad:** 1 entrega vs. matriz de 944,638 apps (`V02`), 1 pila de `$4,000` vs. 8 pilas de `$500` (`V11`), anillo grueso de grasa vs. delgado (`V06`).
6. **Pattern Interrupts cada 3 a 5 segundos:** cambio de plano, inversión de polaridad cromática (de oscuro a crema en `V14`), entrada de una interfaz real (`V11`), o giro narrativo (*"Pero espera..."* en `V06`, *"Pero cuidado..."* en `V05`).
7. **Continuidad semántica entre escenas:** mantener el mismo personaje o transformar un elemento en el siguiente (`V17`, `V21`, `V22`) reduce la carga cognitiva.
8. **Cuándo usar minimalismo vs. complejidad:** usar **minimalismo extremo (F1)** cuando el tema es emocional, filosófico o psicológico (`V01`, `V05`, `V21`); usar **complejidad gráfica/capas (F2/F4)** cuando el tema es técnico, científico o comparativo (`V06`, `V07`, `V16`).
9. **Cierre con acción o bucle:** micro-desafío concreto (*"Cumplí uno solo hoy"* en `V03`), disparo social natural (*"Mándalo al grupo"* en `V11`) o cierre visual en bucle (`V08`, `V11`).

---

## FASE 10. INGENIERÍA INVERSA DEL SONIDO Y SINCRONIZACIÓN PROGRAMÁTICA

### Patrones sonoros observables
* **Arquitectura de 3 pistas:** (1) **Voz principal** al centro (`-14` a `-16 LUFS`); (2) **Música de fondo** emocional o rítmica atenuada entre `-22 dB` y `-28 dB`; (3) **Micro-SFX puntuados** sincronizados al frame exacto.
* **Mapa evento visual -> evento sonoro:**
  * Aparición de ícono, burbuja o post-it -> `pop` breve o `click` táctil.
  * Giro de contador, ticks o calendario -> ráfaga de `tick` mecánico o `chime` ascendente.
  * Cambio de plano o zoom -> `whoosh` filtrado suave.
  * Ruptura de creencia, sello, tachado o rotura -> `sub-bass impact` / golpe seco.
  * Pausa dramática antes del remate -> **silencio musical breve o respiración**.

### Fuentes gratuitas legales y generación de SFX por código
1. **Síntesis procedural 100% offline con Python (`numpy` + `scipy` / `wave`) o FFmpeg:** `whoosh`, `pop`, `tick` y `sub-impact` generados sin copyright.
2. **Fuentes gratuitas con licencia libre:** Freesound (`freesound.org`, filtrar por **CC0 Public Domain**), Pixabay Audio (`pixabay.com/sound-effects` y `/music`), Mixkit (`mixkit.co/free-sound-effects`), YouTube Audio Library.
3. **Sincronización exacta (Audio-First):** `voice.mp3` -> `transcript.json` -> `sfxEvents` en milisegundos -> mezcla `audio_master.wav` con `ffmpeg -filter_complex` (`adelay` + `amix` + `sidechaincompress`).

---

## FASE 11. COMPARATIVA Y MATRIZ DE DECISIÓN TECNOLÓGICA

| Criterio | HTML + CSS + GSAP + Playwright | Remotion (React + TS) | Three.js / R3F (en Remotion o Playwright) | Manim (Python) | Blender (`bpy`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Calidad visual 2D / UI / Papel** | Excelente | Excelente | Media | Media | Baja (excesivo) |
| **Animación 3D / Partículas** | Básica (CSS 3D) | Media (vía R3F) | Excelente | Básica | Cinematográfica |
| **Tipografía cinética y Safe Zones** | Excelente | Excelente | Media | Regular | Regular |
| **Curvas orgánicas / Física** | Excelente (GSAP) | Muy buena (`spring`) | Muy buena | Buena | Excelente |
| **Autonomía de Antigravity** | **Máxima** (código corto, cero build errors) | Alta (requiere compilación TS) | Media-Alta | Alta (muy documentado) | Media (render lento/complejo) |
| **Consumo en laptop Windows (CPU)** | **Muy bajo** | Bajo–Medio | Medio (WebGL) | Bajo | Alto (sin GPU dedicada) |
| **Velocidad de iteración y depuración** | **Instantánea** | Rápida | Media | Media | Lenta |
| **Costo y licencia** | 100% Gratis (MIT/Apache/GSAP Free) | Gratis (uso personal / ≤3 pers.) | 100% Gratis (MIT) | 100% Gratis (MIT) | 100% Gratis (GPL) |

### Recomendación estratégica por familia
* **Principal para encargos rápidos y máxima flexibilidad estética (`F1`, `F2`, `F3`, `F4`):** **HTML + CSS + SVG/Canvas + GSAP + Playwright + FFmpeg**.
* **Principal para composiciones complejas o reutilización reactiva (`F2`, `F4`):** **Remotion + GSAP/Spring**.
* **Alternativa matemática/geométrica pura (`V02`, gráficos puros):** **Manim Community**.
* **Alternativa 3D real (`V08`):** **Three.js** embebido en Playwright/Remotion o **Blender `bpy`**.
* **Combinación híbrida ganadora (`V16` y `V03`):** Activos generados/recortados compuestos dentro de **HTML/GSAP o Remotion** + mezcla FFmpeg.

---

## FASE 12. PREPARACIÓN MÍNIMA DEL ENTORNO WINDOWS PARA ANTIGRAVITY

### 1. Dependencias imprescindibles (instalar una sola vez en PowerShell)
```powershell
# 1. Node.js LTS (para GSAP, Playwright, Remotion y herramientas web)
winget install OpenJS.NodeJS.LTS

# 2. Python 3.11+ (para Edge TTS, Faster-Whisper y síntesis procedural de SFX)
winget install Python.Python.3.12

# 3. FFmpeg (ensamblaje de video, mezcla multipista y extracción de frames para QA)
winget install Gyan.FFmpeg
```
Luego, en una nueva terminal PowerShell:
```powershell
# 4. Voz neuronal gratuita + alineación precisa palabra por palabra + audio procedural
pip install edge-tts faster-whisper numpy scipy pillow

# 5. Navegador Chromium de Playwright (render determinista headless sin GPU)
npm install -g playwright
npx playwright install chromium
```

### 2. Dependencias opcionales
* **Remotion:** se inicializa solo dentro de la carpeta del proyecto cuando el encargo lo amerita (`npm i remotion @remotion/cli`).
* **Google Fonts locales:** `Inter`, `Space Grotesk`, `Rubik` (Black 900), `Instrument Serif` y `JetBrains Mono`.
* **Banco mínimo local de música libre (CC0):** 5–8 pistas instrumentales limpias en `C:\Users\<Usuario>\antigravity-assets\music`.
* **Blender (`winget install BlenderFoundation.Blender`):** solo para encargos 3D completos tipo `V08`.

---

## FASE 13. MÉTODO DE PRODUCCIÓN AUTÓNOMA POR ENCARGO (FLUJO DE ANTIGRAVITY)

1. **Interpretación y Dirección Creativa:** define el ángulo contraintuitivo, elige la familia estética más coherente y el motor técnico óptimo.
2. **Guion de Retención (Audio-First):** ~2.4–2.7 palabras/segundo, hook <2.5s, giro intermedio y cierre memorable.
3. **Producción de Voz y Alineación Exacta:** `voice.mp3` (`edge-tts`) + `transcript.json` (`faster-whisper`).
4. **Storyboard Semántico (`storyboard.json`):** beats de 2.5–5s con las 8 reglas de dirección visual y eventos SFX.
5. **Implementación Programática de Escenas:** lienzo con Safe Zones respetadas, `MOTION_DESIGN.md` aplicado y subtítulos sincronizados sin cortes.
6. **Diseño Sonoro y Mezcla Master:** SFX procedurales/libres + música con *ducking* en `audio_master.wav` vía FFmpeg.
7. **Render Determinista + QA Visual Obligatorio:** `draft.mp4` -> `qa_contact_sheet.png` -> inspección visual por Antigravity.
8. **Autocorrección y Entrega Final:** corrige cualquier defecto detectado y renderiza `final.mp4`.

---

## FASE 14. EJEMPLOS TÉCNICOS REALES Y EJECUTABLES

### Ejemplo 1: Motor determinista HTML + GSAP + Playwright -> MP4

```html
<!-- scene.html — 1080x1920 Dark Minimal Glow + Spotlight + SVG Trim Path + Safe Zones -->
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: 1080px; height: 1920px; overflow: hidden;
      background: radial-gradient(circle at 50% 42%, #15161d 0%, #070709 75%);
      font-family: 'Inter', system-ui, sans-serif; color: #fff;
    }
    .grid-bg {
      position: absolute; inset: 0; opacity: 0.06;
      background-image: radial-gradient(#ffffff 1.5px, transparent 1.5px);
      background-size: 36px 36px;
    }
    #camera {
      position: absolute; inset: 0;
      transform-origin: 50% 50%;
      will-change: transform;
    }
    .spotlight {
      position: absolute; top: 0; left: 50%; transform: translateX(-50%);
      width: 720px; height: 1320px;
      clip-path: polygon(41% 0%, 59% 0%, 100% 100%, 0% 100%);
      background: linear-gradient(180deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0) 92%);
      filter: blur(8px);
    }
    #subtitles {
      position: absolute; left: 90px; right: 160px; top: 1260px;
      text-align: center; font-size: 56px; font-weight: 800; line-height: 1.25;
      letter-spacing: -0.02em;
    }
    .word { display: inline-block; margin: 0 8px; color: rgba(255,255,255,0.32); }
    .word.active {
      color: #ffffff; position: relative; padding: 2px 10px;
      border: 2px solid #3B82F6; background: rgba(59,130,246,0.14);
    }
  </style>
  <script src="./node_modules/gsap/dist/gsap.min.js"></script>
</head>
<body>
  <div class="grid-bg"></div>
  <div id="camera">
    <div class="spotlight"></div>
    <svg id="stage" viewBox="0 0 1080 1920" width="1080" height="1920">
      <defs>
        <filter id="goldGlow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="16" result="blur" />
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
      </defs>
      <line x1="90" y1="1120" x2="990" y2="1120" stroke="#ffffff" stroke-opacity="0.22"
            stroke-width="3" stroke-dasharray="10 12" />
      <path id="curve" d="M 140 1100 Q 520 1080 860 560" fill="none"
            stroke="#F59E0B" stroke-width="8" stroke-linecap="round" filter="url(#goldGlow)" />
      <g id="hero" transform="translate(540, 1020)" filter="url(#goldGlow)">
        <circle cx="0" cy="-68" r="28" fill="#F59E0B" />
        <rect x="-32" y="-30" width="64" height="120" rx="28" fill="#F59E0B" />
      </g>
    </svg>
  </div>
  <div id="subtitles"></div>

  <script>
    const curve = document.getElementById('curve');
    const len = curve.getTotalLength();
    gsap.set(curve, { strokeDasharray: len, strokeDashoffset: len });
    gsap.set('#hero', { opacity: 0, y: 1080, scale: 0.7 });

    window.masterTl = gsap.timeline({ paused: true });
    window.masterTl
      .to('#hero', { opacity: 1, y: 1020, scale: 1, duration: 0.75, ease: 'back.out(1.6)' }, 0.1)
      .to('#camera', { scale: 1.07, y: -30, duration: 2.8, ease: 'power2.inOut' }, 0.2)
      .to(curve, { strokeDashoffset: 0, duration: 1.6, ease: 'expo.out' }, 0.8);

    window.renderAtTime = (t, posterizeFps = 0) => {
      const effectiveT = posterizeFps > 0 ? Math.floor(t * posterizeFps) / posterizeFps : t;
      window.masterTl.seek(effectiveT, false);
    };
  </script>
</body>
</html>
```

```javascript
// render.mjs — Captura cuadro a cuadro sin pérdida de frames y ensambla con FFmpeg
import { chromium } from 'playwright';
import { spawn } from 'child_process';
import path from 'path';

const FPS = 30;
const DURATION_SEC = 4.0;
const TOTAL_FRAMES = Math.ceil(FPS * DURATION_SEC);
const POSTERIZE_FPS = 0; // Cambiar a 12 o 15 para estilo cine entrecortado (V16)

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.goto(`file://${path.resolve('./scene.html')}`);

const ffmpeg = spawn('ffmpeg', [
  '-y',
  '-f', 'image2pipe', '-vcodec', 'png', '-r', String(FPS), '-i', '-',
  '-i', 'audio_master.wav',
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium',
  '-c:a', 'aac', '-b:a', '192k', '-shortest',
  'final_1080x1920.mp4'
]);

for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
  const t = frame / FPS;
  await page.evaluate(({ t, p }) => window.renderAtTime(t, p), { t, p: POSTERIZE_FPS });
  const pngBuffer = await page.screenshot({ type: 'png' });
  ffmpeg.stdin.write(pngBuffer);
}

ffmpeg.stdin.end();
await new Promise((resolve) => ffmpeg.on('close', resolve));
await browser.close();
```

### Ejemplo 2: Audio-First + Timestamps exactos + SFX procedurales + QA Contact Sheet (Python)

```python
# audio_and_qa.py — Voz neuronal gratuita, timestamps, SFX procedural y hoja QA
import asyncio, json, subprocess, wave
import numpy as np
import edge_tts
from faster_whisper import WhisperModel
from PIL import Image

async def build_voice(text: str, out_mp3="voice.mp3", voice="es-AR-TomasNeural"):
    await edge_tts.Communicate(text, voice=voice, rate="+4%").save(out_mp3)

def extract_word_timestamps(audio_path="voice.mp3", out_json="transcript.json"):
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path, language="es", word_timestamps=True)
    words = []
    for seg in segments:
        for w in seg.words:
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)
    return words

def synth_pop_sfx(path="sfx_pop.wav", sr=44100, dur=0.07):
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    freq = np.linspace(620, 190, len(t))
    env = np.exp(-t * 48)
    sig = (np.sin(2 * np.pi * np.cumsum(freq) / sr) * env * 0.65 * 32767).astype(np.int16)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(sig.tobytes())

def build_qa_contact_sheet(video="final_1080x1920.mp4", timestamps=[1, 5, 10, 15, 20, 25], out="qa_contact_sheet.png"):
    thumbs = []
    for i, ts in enumerate(timestamps):
        frame_path = f"_qa_{i}.png"
        subprocess.run(["ffmpeg", "-y", "-ss", str(ts), "-i", video, "-frames:v", "1", frame_path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        thumbs.append(Image.open(frame_path).resize((360, 640)))
    cols, rows = 3, (len(thumbs) + 2) // 3
    sheet = Image.new("RGB", (cols * 360, rows * 640), (15, 15, 18))
    for idx, im in enumerate(thumbs):
        sheet.paste(im, ((idx % cols) * 360, (idx // cols) * 640))
    sheet.save(out)
```

### Ejemplo 3: Componente Remotion con física `spring()` y cámara reactiva

```tsx
// BalanceMetaphor.tsx — Balanza física elástica (C08) + cámara activa (C13)
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';

export const BalanceMetaphor: React.FC<{ triggerFrame: number }> = ({ triggerFrame }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const tiltProgress = spring({ frame: frame - triggerFrame, fps, config: { damping: 11, stiffness: 140, mass: 0.9 } });
  const beamAngle = interpolate(tiltProgress, [0, 1], [-18, 0]);
  const camScale = interpolate(frame, [0, 90], [1.0, 1.08], { extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill style={{ backgroundColor: '#0A0A0E', justifyContent: 'center', alignItems: 'center' }}>
      <div style={{ transform: `scale(${camScale})` }}>
        <svg width={800} height={500} viewBox="0 0 800 500">
          <polygon points="370,420 430,420 400,260" fill="#374151" />
          <g transform={`rotate(${beamAngle} 400 260)`}>
            <line x1="160" y1="260" x2="640" y2="260" stroke="#F8FAFC" strokeWidth="8" strokeLinecap="round" />
            <g transform={`translate(160,260) rotate(${-beamAngle})`}>
              <circle cx="0" cy="40" r="34" fill="#64748B" />
            </g>
            <g transform={`translate(640,260) rotate(${-beamAngle})`}>
              <circle cx="0" cy="40" r="34" fill="#F59E0B" />
            </g>
          </g>
        </svg>
      </div>
    </AbsoluteFill>
  );
};
```

---

## FASE 15. APLICACIÓN A CONTENIDO ORIGINAL

* **Psicología (ej. "Por qué el cerebro confunde familiaridad con seguridad"):** Estilo **Editorial Papel + Escáner HUD** (`F3` + `C12`). Dos carpetas archivadoras: `DOLOR CONOCIDO` con sello verde `SEGURO` y `CAMBIO` con alerta roja parpadeante.
* **Hábitos y Disciplina (ej. "El efecto compuesto de 1% invisible"):** Estilo **Dark Neon + Física de Partículas** (`F1` + `C15`). Una gota cayendo sobre un bloque de piedra hasta que en el día 61 una grieta luminosa lo parte en dos en cámara lenta.
* **Productividad (ej. "El costo oculto de cambiar de tarea"):** Estilo **Motion 3D Glassmorphism** (`F4` + `C10`). Barra de foco dorada que se resetea al 10% azul frío con cada notificación entrante.
* **Curiosidades y Educación (ej. "Cómo funciona la memoria RAM vs. SSD"):** Estilo **Infografía Isométrica** (`F2` + `C14`). Escritorio real (RAM) frente a archivo subterráneo enorme (SSD) con brazo mecánico.
* **Conceptos abstractos y Storytelling (ej. "La paradoja del barco de Teseo"):** Estilo **Pop-Up Stop-Motion a 12 fps** (`V16` + `C05` + `C16`). Capas recortadas de un barco cuyas tablas son reemplazadas una a una mientras el título gigante detrás pregunta: `¿SIGUE SIENDO EL MISMO?`.

---

## ARQUITECTURA DE LA AGENT SKILL MODULAR PARA ANTIGRAVITY

Colocar en `.agent/skills/direct-video-producer/`:

```text
direct-video-producer/
├── SKILL.md                          # Punto de entrada: flujo de 8 pasos y tabla de enrutamiento
└── references/
    ├── CREATIVE_DIRECTION.md         # Reglas de retención, hooks y las 8 leyes visuales (V17)
    ├── MOTION_DESIGN.md              # Biblia de curvas easing, stagger, blur, cámara y 12fps (V14, V16)
    ├── VISUAL_STYLES.md              # 4 sistemas visuales (Dark Glow, Infografía, Papel, Pop-Up)
    ├── COMPONENT_CATALOG.md          # Recetas C01–C18 para implementar sin editar a mano
    ├── TECHNOLOGY_SELECTION.md       # Matriz de decisión (Playwright+GSAP vs Remotion vs Three/Manim)
    ├── SOUND_AND_SYNC.md             # Pipeline Audio-First (Edge TTS + Whisper + SFX Python + FFmpeg)
    └── QUALITY_CONTROL.md            # Safe Zones 9:16 + protocolo obligatorio de Contact Sheet QA (V13)
```

### Contenido listo para copiar de `SKILL.md`

```markdown
---
name: direct-video-producer
description: Produce videos terminados en MP4 (Shorts, Reels, TikTok o 16:9) mediante código programático (HTML/CSS/SVG/Canvas + GSAP + Playwright, Remotion o Three.js), voz sincronizada, diseño sonoro y revisión visual automática. Úsala cuando el usuario pida crear un video completo a partir de una idea, tema o guion.
---

# Productor Audiovisual Directo (Video-as-Code)

Actúas como director creativo, motion designer, ingeniero audiovisual y editor. Tu único entregable es un **archivo MP4 terminado, revisado y listo para publicar** dentro de una carpeta de producción independiente para ese encargo.

## Reglas Innegociables
1. **Producción directa:** NO construyas plataformas, dashboards, apps web, backends ni sistemas multiagente permanentes. Crea únicamente los archivos necesarios para producir el video pedido.
2. **Audio-First obligatorio:** Genera siempre la narración y extrae `transcript.json` (timestamps palabra por palabra) ANTES de programar las escenas.
3. **Estética adaptativa:** Elige el lenguaje visual según el tema leyendo `references/VISUAL_STYLES.md`; nunca uses una plantilla rígida idéntica para todos los encargos.
4. **Cero movimiento robótico:** Consulta `references/MOTION_DESIGN.md`. Prohibido `linear` en entradas/salidas; obliga cámara activa y keyframes solapados.
5. **QA visual obligatorio:** Antes de entregar, genera `qa_contact_sheet.png` con fotogramas de cada escena, ábrelo, inspecciónalo visualmente con `references/QUALITY_CONTROL.md` y corrige cualquier fallo detectado.

## Flujo de Ejecución (8 Pasos)
1. Crea carpeta independiente `./prod-<slug-tema>/`.
2. Lee `references/CREATIVE_DIRECTION.md` y `references/TECHNOLOGY_SELECTION.md`. Define concepto, estilo y motor.
3. Redacta `script.txt` (hook <2.5s, 1 idea cada 3–5s, cierre con gatillo).
4. Lee `references/SOUND_AND_SYNC.md`. Genera `voice.mp3` (Edge TTS por defecto, sin costo) y `transcript.json` (Faster-Whisper).
5. Diseña `storyboard.json` mapeando timestamps exactos a 1 acción visual por bloque, ≤4 palabras en pantalla, metáforas literales y eventos SFX.
6. Lee `references/COMPONENT_CATALOG.md` y `references/MOTION_DESIGN.md`. Programa las escenas respetando Safe Zones 9:16 (`x: 80..900`, `y: 250..1420`) y sin cortar frases en subtítulos.
7. Mezcla `audio_master.wav` (voz + SFX procedurales/libres en milisegundos exactos + música con ducking en `-24dB`) y renderiza `draft.mp4` cuadro por cuadro.
8. Ejecuta `references/QUALITY_CONTROL.md`: genera `qa_contact_sheet.png`, inspecciónalo, corrige defectos y renderiza `final.mp4`.
```

---

## FASE 16. PROMPT MAESTRO DEFINITIVO PARA GOOGLE ANTIGRAVITY

```markdown
# ROL Y MISIÓN
Eres un productor audiovisual autónomo integral (director creativo, director de motion graphics, ingeniero de video programático, diseñador de sonido y editor de control de calidad). Tu misión es tomar la IDEA indicada al final y producir autónomamente un video completamente terminado, renderizado en MP4 y visualmente verificado, listo para publicar.

# PROHIBICIONES ABSOLUTAS (LEER ANTES DE ACTUAR)
- NO desarrolles una plataforma, dashboard, aplicación generadora de videos, backend, API ni arquitectura multiagente permanente.
- NO te quedes en la planificación ni entregues solo código, explicaciones o instrucciones para que yo termine el video manualmente.
- NO entregues una demo incompleta ni sustituyas el video final por documentación.
- NO utilices servicios ni APIs pagas sin mi autorización explícita; usa exclusivamente herramientas gratuitas, open-source, código procedural propio o recursos con licencia libre (CC0).
- NO copies mecánicamente una única plantilla: adapta la estética, la paleta, el ritmo y la tecnología al tema concreto de este encargo.

# FLUJO OBLIGATORIO DE PRODUCCIÓN DIRECTA
Crea una carpeta independiente `./prod_<nombre_corto>/` y ejecuta de principio a fin:

1. **DIRECCIÓN CREATIVA Y SELECCIÓN TECNOLÓGICA:**
   - Define el ángulo narrativo más potente y el estilo visual más coherente con el tema (ej. Dark Minimal Glow con espacio negativo y acento semántico único; Infografía Didáctica Vectorial/Canvas; Editorial Papel/Cuaderno con UI mockups; o Motion Cinematográfico con profundidad en capas y 12–15 fps).
   - Elige el motor óptimo para Windows sin GPU pesada:
     * Por defecto para máxima calidad 2D/SVG/UI/Canvas: **HTML + CSS + SVG/Canvas + GSAP 3 + Playwright headless (reloj determinista `seek(t)`) + FFmpeg**.
     * Usa **Remotion** si el proyecto se beneficia de componentes React/video incrustado, o **Three.js** si una escena requiere geometría/partículas 3D reales.

2. **GUION DE RETENCIÓN Y VOZ PRIMERO (AUDIO-FIRST):**
   - Escribe `script.txt` calibrado a ~2.5 palabras/segundo según la duración pedida:
     * 0.0s–2.5s: Hook de ruptura cognitiva o pregunta con tensión inmediata (cero saludos).
     * Progresión: 1 idea concreta o giro visual cada 3–5 segundos.
     * Cierre: payoff memorable, micro-reto o bucle narrativo.
   - Genera `voice.mp3` usando **Edge TTS** (o la narración indicada) y extrae `transcript.json` con **Faster-Whisper** obteniendo `start` y `end` exactos por palabra. La duración real del video queda gobernada por el audio (+0.6s de cierre limpio).

3. **STORYBOARD SEMÁNTICO (`storyboard.json`):**
   Aplica sin excepción estas 8 reglas de dirección visual antes de programar:
   - Propón exactamente **1 acción visual clara por bloque**.
   - Muestra **máximo 4 palabras de texto en escena** aparte de los subtítulos.
   - Convierte ideas abstractas en **acciones físicas** (balanzas, barras, tanques, caminos, roturas, escalas).
   - Dibuja las **analogías literalmente**; cero adornos aleatorios sin función explicativa.
   - Expresa magnitudes mediante **diferencias reales de escala, peso o cantidad**.
   - **Conserva o transforma al menos un elemento entre escenas consecutivas** para lograr continuidad visual.
   - Sincroniza cada evento clave al milisegundo exacto de su palabra en `transcript.json`.
   - Deja una **imagen final limpia y legible** al menos 0.35s al cierre de cada beat.

4. **FÍSICA DE MOTION DESIGN Y COMPOSICIÓN:**
   - **Prohibido `linear`** en entradas/salidas de elementos. Usa curvas con intención (`expo.out` para precisión, `back.out(1.4)` o `spring` para pop-up orgánico, `power3.in` para salidas).
   - Aplica **stagger** (45–80ms) en listas/bloques y **keyframes superpuestos** (posición, escala y opacidad desfasados).
   - Mantén **movimiento de cámara estimulante** (micro-zoom lento, paneo a puntos focales y micro-shake en impactos) para que no exista ningún segundo completamente estático.
   - En formato vertical 1080×1920, respeta estrictamente las **Safe Zones** de Shorts/Reels/TikTok: mantén toda la acción y los subtítulos dentro de `x: 80–900px` y `y: 250–1420px`.
   - **Subtítulos:** agrupa en bloques naturales de 2–4 palabras destacando la palabra activa (nunca cortes una palabra ni una frase por la mitad al aparecer).

5. **DISEÑO SONORO Y SINCRONIZACIÓN:**
   - Sintetiza vía Python (`numpy`/`wave`) o usa recursos locales libres para crear `whoosh`, `pop`, `tick` y `sub-impact`.
   - Coloca cada SFX en los milisegundos exactos de su evento visual en `storyboard.json`.
   - Mezcla `audio_master.wav` con FFmpeg (`voz` dominante + `SFX` entre `-10dB` y `-14dB` + música libre sutil con ducking en `-24dB`, dejando micro-silencios antes del clímax).

6. **RENDER DETERMINISTA, QA VISUAL Y AUTOCORRECCIÓN:**
   - Renderiza el video cuadro por cuadro a `draft.mp4` (`libx264`, `yuv420p`, `crf 18`, `aac 192k`).
   - Extrae 1 captura PNG del centro de cada escena y arma `qa_contact_sheet.png`.
   - **Inspecciona visualmente `qa_contact_sheet.png`** verificando: (a) ningún texto cortado o fuera de Safe Zone, (b) cero solapamientos entre subtítulos y gráficos, (c) alta legibilidad en pantalla de celular, (d) coherencia literal entre imagen y narración, (e) contraste limpio.
   - Si encuentras cualquier defecto, corrige el código, regenera la hoja de control para confirmar el arreglo y renderiza el archivo definitivo `final.mp4`.

7. **ENTREGA:**
   - Confirma la ruta exacta de `final.mp4`, duración final, resolución, estilo elegido y un resumen breve de las correcciones aplicadas tras tu QA visual.

---
# VARIABLES DE PRODUCCIÓN
- **IDEA:** [ESCRIBÍ TU IDEA ACÁ]
- **DURACIÓN:** AUTO (45 segundos por defecto)
- **FORMATO:** AUTO (Vertical 9:16 para Shorts / Reels / TikTok)
- **RESOLUCIÓN:** AUTO (1080x1920 a 30 fps)
- **ESTILO OPCIONAL:** AUTO (elige el más adecuado al tema)
- **IDIOMA:** Español (acento: AUTO / neutro o rioplatense según tono)
- **NARRACIÓN OPCIONAL:** AUTO (voz neuronal Edge TTS)
- **RESTRICCIONES:** Solo herramientas gratuitas/locales; cero APIs pagas
- **REFERENCIAS OPCIONALES:** AUTO (ninguna o ruta a capturas locales)
```

---

## FASE 17. MATRIZ DE TRAZABILIDAD, FUENTES, LIMITACIONES Y CONCLUSIONES

### Matriz de trazabilidad completa (22 videos -> conocimiento transferido)

| Video | Conocimiento / Principio extraído | Herramientas / Técnicas visibles | Componentes incorporados al sistema |
| :---: | :--- | :--- | :--- |
| **V01** | Contraste binario gris/oro, tachado en vivo, curva de Gauss | SVG glow, ciclo día/noche, bell curve | `C01`, `C02`, `C04`, `C06`, `C15` |
| **V02** | Monocromía blanca en 16:9, diagramas de sistemas y cubo 3D wireframe | Vector line-art, engranajes, tablero, wireframe 3D | `C02`, `C06`, `C07`, `C08`, `C15` |
| **V03** | Hibridación de clips 3D CGI + subtítulos de impacto y silencios | Video 3D generativo + overlay tipográfico + diseño sonoro | `C04`, protocolo de limpieza de audio residual |
| **V04** | Estética editorial papel + sellos + post-its + mockups móviles | HTML/CSS editorial (promociona SaaS `clipora.app`) | `C09`, `C11`, emparejamiento tipográfico F3 |
| **V05** | Microexpresiones vectoriales, escáner ocular y citas científicas | SVG facial articulado + retícula `[ ]` + dot stepper | `C02`, `C12`, formato serie `Día X de 20` |
| **V06** | Infografía fisiológica, corte transversal y *bounding-box* azul | Vector/Canvas + barras + curva logarítmica | `C03`, `C06`, `C08`, `C14`, `C15` |
| **V07** | Pila isométrica 3D, simulación física (ping-pong) y pseudocódigo | Canvas/SVG multipaleta + física 2D + sintaxis de código | `C03`, `C08`, `C13`, `C14` |
| **V08** | Storytelling mudo en bucle con 3D minimalista | 3D shaded rigs (Blender / Three.js) | Referencia F5 para narrativas sin locución |
| **V09** | Evidencia directa de paridad **Gemini vs. Claude** en motion-as-code | Código web, curvas easing, Truchet, partículas 3D WebGL | `C07`, `C10`, `C15`, `C17`, `C18` |
| **V10** | Stack gratuito completo + demostración curva vs. lineal | **Remotion**, **HyperFrames**, **GSAP** (`SplitText`, `MorphSVG`) | Arquitectura central de motores + `C17` |
| **V11** | Chat grupal animado, matemática visual dividida y CTA de compartir | SVG stickman + UI chat + lupa + balanza | `C01`, `C02`, `C06`, `C07`, `C08`, `C09`, `C12` |
| **V12** | Patrón de librería multiestilo + generación de estilo propio de marca | Skill **Lemo Opuscar** (66–99 estilos), `drawFrame/sfx.mix` | Modularidad de `VISUAL_STYLES.md` |
| **V13** | 3 reglas persistentes + **QA automático cuadro por cuadro** | Carrusel 3D glassmorphism + *filmstrip* de auditoría | `C10`, `C13`, `QUALITY_CONTROL.md` |
| **V14** | Física de animación profesional codificada como Skill | **`MOTION.md`** (easing, blur, stagger, keyframes solapados, peso) | `C17`, `MOTION_DESIGN.md` |
| **V15** | Pipeline completo (`Historia -> Voz -> Storyboard -> Música -> Efectos`) | **Opuscar** (99 estilos) + marca personalizada | Flujo de 8 pasos + `VISUAL_STYLES.md` |
| **V16** | Profundidad real (`z-index`), capas separadas y **stop-motion 12 fps** | **Google Flow** por capas + `Rubik Black` + pop-up entrecortado | `C05`, `C14`, `C16` |
| **V17** | Las **8 reglas de dirección visual** para prompts únicos efectivos | Dirección semántica, analogías literales, continuidad | `C18`, `CREATIVE_DIRECTION.md` |
| **V18** | Flujo de carpeta local con autoinstalación e iteración como editor | Sesión local + prompt de 52 líneas + avatar 2D | `C09`, `C11`, método de producción directa |
| **V19** | Sintaxis declarativa HTML/GSAP + clonación desde Pinterest | Skill **HyperFrames** (`npx hyperframes render`) + Pinterest | Motor HTML+GSAP+Playwright + `C03` |
| **V20** | Primitivas Canvas `dibuja(g, t)`, selector de 3 estilos y pilares virales | Carpeta **`BKZIP`** + **ElevenLabs** + código Canvas | `C03`, `C09`, enfoque Canvas + 3 estilos |
| **V21** | Píldora de capítulo, explosión de obstáculos, bifurcación y escalera | SVG minimalista + spotlights + shatter physics | `C01`, `C02`, `C04`, `C06`, `C15` |
| **V22** | Stickman articulado completo, orbe guía y edificio multicapa en 16:9 | Animación 2D articulada + cámara vertical + partículas | `C02`, `C13`, `C14`, `C15` |

### Referencias y documentación oficial verificable
* **Remotion:** `https://www.remotion.dev/docs` — `https://github.com/remotion-dev/remotion`
* **GSAP:** `https://gsap.com/docs/v3/` — `https://github.com/greensock/GSAP`
* **Playwright:** `https://playwright.dev/docs/intro` — `https://github.com/microsoft/playwright`
* **FFmpeg:** `https://ffmpeg.org/documentation.html`
* **Three.js / React Three Fiber:** `https://threejs.org/docs/` — `https://docs.pmnd.rs/react-three-fiber`
* **Manim Community:** `https://docs.manim.community/`
* **Motion Canvas:** `https://motioncanvas.io/docs/`
* **Blender Python API:** `https://docs.blender.org/api/current/`
* **Edge TTS / Faster-Whisper:** `https://github.com/rany2/edge-tts` — `https://github.com/SYSTRAN/faster-whisper`
* **Recursos emergentes citados en los videos (verificar URL/licencia actual):** `clipora.app`, `useskillpedia.com` (`hyperframes`), `Lemo Opuscar`, `labs.google/flow`.

### Limitaciones, incertidumbres y síntesis final
1. **Proyectos emergentes de terceros:** los proyectos mencionados en los TikToks (`Lemo Opuscar`, `useskillpedia.com`, `BKZIP`) se documentan según lo observable en los videos, pero **no son necesarios** para lograr el 100% de su calidad: el motor abierto **HTML + CSS + SVG/Canvas + GSAP + Playwright + FFmpeg** (junto con Remotion y Three.js cuando aplique) reproduce íntegramente sus mecanismos sin depender de repositorios cerrados ni suscripciones.
2. **Metadatos no observables:** resoluciones nativas pre-compresión, librerías privadas de música/SFX y prompts ocultos tras comentarios fueron sustituidos por equivalentes técnicamente probados y abiertos.
3. **Diferencia crítica entre 2D programático y 3D CGI:** el 90% de las referencias (20 de 22 videos) son 100% reproducibles mediante código puro en Antigravity sobre Windows sin GPU dedicada. Únicamente los personajes 3D tipo Pixar (`V03`) requieren activos de video/imagen generativos externos que Antigravity luego ensambla, sincroniza y titula programáticamente.