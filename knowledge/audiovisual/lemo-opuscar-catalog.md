# Catálogo Lemo-Opuscar (Referencia Visual Progresiva)

Copia local completa (MIT License): `C:\Users\Usuario\yt-fabrica\knowledge\audiovisual\lemo-opuscar\`
- **Uso correcto en Antigravity/Windows:** NO se ejecuta como plugin de Claude Code ni se cargan sus 100 estilos simultáneamente en contexto. Úsalo bajo demanda como **biblioteca de consulta visual y técnicas de renderizado**.
- **Guías maestras:** `knowledge/audiovisual/lemo-opuscar/DIRECTOR.md` (jerarquía: sonido → ritmo → cámara → dirección; silences antes del giro; J/L cuts) y `TECHNIQUE.md` (reloj determinista `render(t)`, 3 capas sonoras, `readcheck`).
- **Estaciones (100 estilos en 15 categorías):**
  1. `01 Edit & Documentary`: `caption-news`, `newsreel`, `countdown`, `city-symphony`, `visual-investigation`, `kino-montage`, `telestrator`, `news-package`
  2. `02 Painting & Illustration`: `crayon-book`, `watercolor`, `impasto`, `urban-sketch`, `colored-pencil`
  3. `03 Sketch & Board`: `one-line`, `whiteboard`, `chalkboard`, `sketchnote`, `stick-explainer`, `ipad-sketch`, `marker-paper`
  4. `04 Traditional Crafts`: `ink-wash`, `shadow-puppet`, `ukiyoe`, `papercut-red`, `paper-lantern`, `stained-glass`, `gilded-illumination`
  5. `05 Print & Printmaking`: `risograph`, `halftone-dossier`, `woodcut`, `engraving`, `silkscreen-poster`, `printed-long-take`, `pop-art`, `vintage-collage`
  6. `06 Graphic & Type`: `swiss-motion`, `spy-titles`, `art-deco`, `pictogram-motion`, `bauhaus-shapes`, `flat-space-explainer`, `text-flash-cuts` (✦), `silhouette-rhythm`
  7. `07 Line Diagrams`: `blueprint`, `iso-infographic`, `teardown`, `hardcore-info`, `precise-mechanism`, `instruction-manual`, `pen-plotter`, `assembly-line-diagram`
  8. `08 Cartoons`: `rubber-hose`, `cel-anime-80s`, `scifi-toon`, `midcentury-toon`, `comic-history` (✦), `manga-panels` (✦)
  9. `09 Games`: `pixel-rpg`, `hd-2d`, `microgame`, `game-show`
  10. `10 Film & Tape`: `ascii-crt`, `silent-film`, `backrooms`, `scratch-film`, `double-exposure`
  11. `11 Screens & Interfaces`: `dark-keynote`, `living-screencast`, `hologram-hud`, `desktop-flythrough`, `spreadsheet`, `one-bit-dither`
  12. `12 Light & Lines`: `circuit-board`, `firefly-pointillism`, `flow-field`, `oscilloscope-math`, `neon-tubes`
  13. `13 3D & Miniature`: `brick-toy`, `paper-popup`, `tilt-shift`, `lowpoly-island`, `glass-product`, `memphis-diorama`, `isometric-picture-book`, `crayon-world`
  14. `14 Instruments & Evidence`: `satellite-briefing`, `briefing-board`, `lidar-survey`, `microscope`, `archive-lighttable`, `security-xray`, `dark-documentary`, `thermal-camera`
  15. `15 Data & Maps`: `dataviz`, `white-model`, `data-physical`, `transit-map`, `map-explainer`, `pip-simulation`
- **Nota de compatibilidad:** Los 3 estilos marcados **✦** (`text-flash-cuts`, `comic-history`, `manga-panels`) requieren generación externa de imágenes. Todos los demás funcionan 100% en código (`STYLE.md` en `knowledge/audiovisual/lemo-opuscar/styles/<slug>/STYLE.md`).
- **Protocolo de creación de estilos propios (`MY-STYLES.md`):** Clasifica cambios en (1) Seguro cambiar: paleta, tipografía, ritmo, sonido; (2) Cambia carácter: materiales, lógica cromática, cámara; (3) Intocable: esencia del estilo. Valida primero **1 style frame** real antes de animar toda la pieza.
