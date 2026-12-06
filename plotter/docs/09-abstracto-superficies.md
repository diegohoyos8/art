# 09 · Abstracto: superficies, telas, facetas, moiré y bloques de color

![referencias vs resultados](../ejemplos/abstracto/galeria_abstracto.png)

Motor: `plotter/estilos/superficies.py` con 5 técnicas: `tela`, `relieve`, `facetas`, `moire` y `bloques`.
El análisis de cada referencia está en `plotter/conocimiento/01-referencias.md`.

## Producir con recetas (lo recomendado)
```bash
python plotter/producir.py plotter/recetas/steps_cian.json --semillas 1-8   # serie de 8 obras
```
Genera en `obras/<SERIE>/`: el SVG, el `_plot.svg` (ya pasó el control de tinta), el `_preview.png` y la ficha `.json`.

## Uso directo
```bash
cd plotter/estilos
python superficies.py tela    --plumas "Micron azul,Micron verde claro" --semilla 4 -o tela.svg
python superficies.py relieve --plumas "Micron negro 0.3" --pliegues 6 -o relieve.svg
python superficies.py facetas --plumas "Staedtler triplus cian" --caras 7 -o facetas.svg
python superficies.py moire   --plumas "Micron rojo,Micron negro 0.3" --desplazamiento 4 -o moire.svg
python superficies.py bloques --plumas "Micron amarillo,Micron rojo,Micron azul,Micron negro 0.3" --contorno -o bloques.svg
```
Parámetros clave: `--paso`, `--amplitud`, `--pliegues`, `--caras`, `--tinta`, `--giro-capas`,
`--torsion`, `--divisiones`, `--negro`, `--forma` (recorta la tela a una silueta) y `--contorno`.
