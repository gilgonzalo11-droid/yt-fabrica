# Análisis temporal integral de los 35 archivos

**Cobertura técnica:** 76,301 fotogramas decodificados de 2543.30 s de video. Todas las 35 pistas de audio decodificadas a mono 16 kHz. 254 candidatos de cambio brusco. No equivale a visionado continuo ni escucha humana.

## Método

FFmpeg decodificó cada fotograma, reduciendo a 96×54 o 54×96 para medir diferencia RGB absoluta y cambio de histograma. Se agruparon candidatos de diferencia alta (umbral por archivo y cambio de histograma) con separación de 0,35 s. No es detección exhaustiva de cortes; fundidos, pequeños cambios y transiciones internas pueden escapar. Los tiempos usan el reloj FPS nominal. El audio se analizó en ventanas de 1 s, con subventanas de 100 ms; RMS, pico y fracción de baja energía son métricas de la mezcla, no análisis de voz separado. Dos fuentes presentan diferencia de un fotograma respecto al conteo previo; se conserva el conteo real decodificado.

| ID | Duración s | Frames reales | Candidatos | Serie |
|---|---:|---:|---:|---|
| R01 | 64.83 | 1945 | 6 | [JSON](temporal/R01.json) |
| R02 | 46.00 | 1380 | 6 | [JSON](temporal/R02.json) |
| R03 | 84.10 | 2523 | 12 | [JSON](temporal/R03.json) |
| R04 | 217.00 | 6510 | 17 | [JSON](temporal/R04.json) |
| R05 | 66.60 | 1998 | 14 | [JSON](temporal/R05.json) |
| R06 | 108.33 | 3250 | 7 | [JSON](temporal/R06.json) |
| R07 | 83.67 | 2510 | 16 | [JSON](temporal/R07.json) |
| R08 | 51.20 | 1536 | 8 | [JSON](temporal/R08.json) |
| R09 | 49.97 | 1499 | 21 | [JSON](temporal/R09.json) |
| R10 | 17.03 | 511 | 1 | [JSON](temporal/R10.json) |
| R11 | 98.27 | 2948 | 16 | [JSON](temporal/R11.json) |
| R12 | 78.83 | 2365 | 6 | [JSON](temporal/R12.json) |
| R13 | 48.30 | 1449 | 1 | [JSON](temporal/R13.json) |
| R14 | 27.00 | 810 | 1 | [JSON](temporal/R14.json) |
| R15 | 97.47 | 2924 | 4 | [JSON](temporal/R15.json) |
| R16 | 66.93 | 2008 | 1 | [JSON](temporal/R16.json) |
| R17 | 58.47 | 1754 | 12 | [JSON](temporal/R17.json) |
| R18 | 49.07 | 1472 | 4 | [JSON](temporal/R18.json) |
| R19 | 67.97 | 2040 | 4 | [JSON](temporal/R19.json) |
| R20 | 46.20 | 1386 | 11 | [JSON](temporal/R20.json) |
| R21 | 51.23 | 1537 | 1 | [JSON](temporal/R21.json) |
| R22 | 259.50 | 7785 | 7 | [JSON](temporal/R22.json) |
| R23 | 90.50 | 2715 | 9 | [JSON](temporal/R23.json) |
| R24 | 74.17 | 2225 | 1 | [JSON](temporal/R24.json) |
| R25 | 50.47 | 1515 | 19 | [JSON](temporal/R25.json) |
| R26 | 40.30 | 1209 | 3 | [JSON](temporal/R26.json) |
| R27 | 33.57 | 1007 | 12 | [JSON](temporal/R27.json) |
| R28 | 85.20 | 2556 | 4 | [JSON](temporal/R28.json) |
| R29 | 95.07 | 2852 | 3 | [JSON](temporal/R29.json) |
| R30 | 58.60 | 1758 | 1 | [JSON](temporal/R30.json) |
| R31 | 46.40 | 1392 | 1 | [JSON](temporal/R31.json) |
| R32 | 73.33 | 2200 | 6 | [JSON](temporal/R32.json) |
| R33 | 50.80 | 1524 | 16 | [JSON](temporal/R33.json) |
| R34 | 43.47 | 1304 | 2 | [JSON](temporal/R34.json) |
| R35 | 63.47 | 1904 | 1 | [JSON](temporal/R35.json) |

## Hallazgos visuales cruzados, contrastados con pares antes/después

- **R19:** 0–4 s presenta intensa transformación interna de la mano (diferencia media RGB 9,14; 8,46; 7,74; 7,31 por segundo), sin candidato de corte brusco hasta 30,33 s con este umbral. El par 30,16/30,50 revela el cerebro; 45,80/46,14 vuelve al gesto; 55,03/55,37 vuelve a la mano desde una representación aislada. La transición final a marca de plataforma no es un recurso narrativo. Transferir el paso acción concreta → mecanismo → acción, no una exigencia de cortes rápidos.
- **R06:** los pares 2,16/2,50, 13,06/13,40, 34,53/34,87, 74,00/74,34 y 95,23/95,57 evidencian cambios de sistema gráfico, escala o posición dentro de una identidad monocroma. El personaje simple permanece legible. Transferir estructura de demostración, cambios de relación y ocupación del ancho; no copiar el personaje.
- **R22:** varios candidatos (13,60; 55,17; 84,57; 122,67; 168,03; 222,57; 254,07 s) corresponden a aparición/énfasis de texto o un número, no cortes de cámara. Su bajo cambio mediano de imagen (0,105) demuestra que una métrica de movimiento sola no determina calidad. Tampoco se ha validado que este largo retenga audiencia.
- **R25:** 19 candidatos en 50,47 s frente a 1 en 46,4 s en R31. Son gramáticas visuales diferentes, no una clasificación de calidad o retención. El montaje del primero debe adaptarse al largo sin copiar su velocidad; el segundo invita a examinar la economía gráfica y el desarrollo de la idea.

## Implicación para la evaluación de F13

Revisar cada unidad narrativa por cambio de significado y propósito. Si un plano se mantiene, distinguir actuación, demostración y tensión deliberada de repetición o fondo decorativo. Una herramienta automática puede señalar tramos para inspección, no aprobar arte. Mantener pendientes la escucha real y evaluación de movimiento continuo.
