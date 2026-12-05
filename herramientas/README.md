# Herramientas de los artistas de plotter: instaladas y con un ejemplo cada una

![galería](ejemplos/galeria_herramientas.png)

| Herramienta | Para qué | Cómo se usa aquí | Ejemplo |
|---|---|---|---|
| **p5.js** + p5.js-svg | Arte generativo (la versión web de Processing; funciona en el iPad en editor.p5js.org) | `node run_p5.js sketch.js salida.svg` | `ejemplos/p5js/` |
| **canvas-sketch-util** | Generativo en JavaScript, utilidades de plotter (penplot) | `node ejemplos/canvas-sketch/sketch.js salida.svg` | `ejemplos/canvas-sketch/` |
| **vsketch** | Generativo en Python, hecho para plotter | ver `ejemplos/vsketch/sketch_schotter.py` | `ejemplos/vsketch/` |
| **Turtletoy** (web) | Dibujos con tortuga; comunidad online | motor compatible: `node turtletoy.js script.js salida.svg` | `ejemplos/turtletoy/` |
| **DrawingBotV3** | Imagen → trazos | `tools/vectorize.sh` (ojo: sus tramados saturan; ajustar densidad) | `ejemplos/drawingbotv3/` |
| **plotterfun** | Imagen → squiggle, stipple/TSP, espiral, ondas… (24 algoritmos) | servir el repo `mitxela/plotterfun` y `node run_plotterfun.js img algoritmo.js salida.svg ancho "Param=valor"` | `ejemplos/plotterfun/` |
| **Blender + Freestyle** | Escenas 3D → líneas sin aristas ocultas | `blender -b -P ejemplos/blender/ciudad.py -- salida` | `ejemplos/blender/` |
| **Inkscape** (Hershey Text) | Editar SVG, texto de un solo trazo | `python3 /usr/share/inkscape/extensions/hershey.py ...` | `ejemplos/inkscape/` |
| **vpype** | Optimizar recorridos, escalar, capas | `plotter/preparar.sh` | `ejemplos/vpype/` |
| **saxi** | Interfaz web para plotear; **soporta NextDraw** (`--hardware nextdraw-2234`) | `npx saxi --hardware nextdraw-2234` y abrir localhost:9080 | `ejemplos/saxi/` |

No instaladas: Illustrator, Rhino, Houdini (de pago), Affinity y Linearity (apps), Processing de escritorio
(StippleGen y SquiggleDraw; sus técnicas están en plotterfun), prettymaps y QGIS (necesitan OpenStreetMap,
bloqueado en este entorno), nannou y openFrameworks (necesitan pantalla y GPU).

Instalar en otro ordenador: `npm install` en esta carpeta; `pip install vpype vsketch`; Inkscape y Blender desde sus webs.
