# Análisis de referencias (input/referencias/)

Gusto declarado: **abstracto, geométrico, texturas, profundidad tipo tela, efectos 3D por capas,
combinaciones de color (rojo, amarillo, azul)**. Favorita: la nº 2 (Ranolph, "STEPS 20 CYAN").

| # | Autor / obra | Técnica | Receta del sistema |
|---|---|---|---|
| 01 | dendotmake, "Doodling in 3D" | Tubos/barridos 3D con secciones y líneas ocultas | `relieve` (y futuro: barridos con Blender) |
| 02 | Ranolph, STEPS 20 CYAN (A3 acuarela, Pitt) | Forma facetada; cada cara con trama casi paralela; la luz = densidad | `facetas` |
| 03-04 | Ranolph, SURFACES 18 MOIRÉ | Líneas paralelas desplazadas por un campo → tela; 2ª capa en otro color → moiré | `tela` |
| 05 | Ranolph, LIMINAL 49 MOIRÉ | Anillos cerrados deformados en 2 colores desfasados | `moire` |
| 06 | Lostpixels | Mosaico de rectángulos con tramas distintas, estilográfica, 2 colores | `bloques` (variante tramas) |
| 07-08 | chris bly, lattice | Rejilla isométrica de abanicos de líneas; zonas en relieve | pendiente: `abanicos` |
| 09 | chris bly, ciudad radial | Skyline en proyección polar, blanco sobre negro | pendiente (mapas + polar) |
| 10 | chris bly, bloques primarios | Rectángulos tramados R/Y/B/negro, degradados de espaciado, guías | `bloques` |
| 11-14 | chris bly, Genuary 27 | Truchet curvo con trazo grueso (pluma de punta ancha) | `truchet` (existente) |
| 13 | DesignMorphine (Rhino+Grasshopper) | Píxeles/barras de punta ancha | pendiente |

## Feedback del usuario (dic 2026)
- ✅ Gustan: `tela` (azul + verde) y `moire` (rojo + negro): "reflejan las texturas". Explorar en esa línea.
- ❌ No gusta: `facetas` en cian (se ve plana, tipo vidriera).
- Encargo "aro derretido" → `estilos/aro.py` + receta `aro_derretido.json`: toro 3D con pliegues, hundimiento y goteos;
  capas longitudinales azul/verde con ~6 % de diferencia (moiré en la franja de transición), negro solo en sombra.
  Aprendizaje: el color mezclado en toda la forma enturbia; mejor zonas de color con una franja común de moiré.

## Segunda tanda (ref_16-19): gradientes líquidos con grano
Pinterest "grainy liquid gradient": campos de color fluidos (seda/agua), transiciones muy suaves, mucho negro,
acentos cian/azul/rojo/naranja, grano fino. Feedback: el ARO "sigue sin lograrlo"; buscar transiciones suaves y
varios colores. Traducción a plotter → `estilos/liquido.py`: domain warping + líneas de flujo equiespaciadas que se
juntan en los pliegues + mapa de gradiente (la pluma cambia a lo largo de cada línea con umbral fijo por línea) + grano.
Aprendizajes: curvas de nivel = aspecto topográfico (descartado); papel negro + gel opaco es lo más fiel a estas referencias.

## Capas superpuestas (feedback: el aspecto "topográfico" SÍ gusta; explorar capas)
`estilos/capas.py`: láminas con campo, técnica (flujo | curvas) y mapa propios.
- opaco: las de delante tapan, con borde y sombra proyectada → relieve de papeles (presets hojas, noche).
- transparente: veladuras; mejor con 2 láminas de solape parcial (3 cruzándose en todo el papel = caos).
- Noche: limitar el blanco a acentos (> 0.97 del campo); lámina cálida sobre fondo frío funciona.
- Presets nuevos: `recortes` (5 láminas, sombra rayada), `veladuras_frias` (azul/verde/negro), `aro`
  (recorte de aro con goteos, bordes suavizados). La sombra rayada (`"modo": "trama"`) da el 3D más claro.
