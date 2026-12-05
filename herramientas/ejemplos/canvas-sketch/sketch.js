// canvas-sketch-util (penplot + random): "ondas apiladas" estilo Joy Division, exportado a SVG
const { pathsToSVG } = require('canvas-sketch-util/penplot');
const random = require('canvas-sketch-util/random');
const fs = require('fs');
random.setSeed('plotter');
const W = 21, H = 29.7, M = 3;              // cm (A4)
const paths = [], rows = 60, cols = 120;
for (let j = 0; j < rows; j++) {
  const y0 = M + 2 + (j / rows) * (H - 2 * M - 2);
  const line = [];
  for (let i = 0; i <= cols; i++) {
    const u = i / cols, x = M + u * (W - 2 * M);
    const env = Math.pow(Math.max(0, 1 - Math.abs(u - 0.5) * 2.6), 2);   // pico en el centro
    const n = random.noise2D(u * 6, j * 0.35) * 0.5 + 0.5;
    line.push([x, y0 - env * n * 2.4]);
  }
  paths.push(line);
}
// oclusión: las líneas de delante (abajo) tapan a las de detrás, como montañas
const visible = [], env = new Array(cols + 1).fill(Infinity);
for (let j = paths.length - 1; j >= 0; j--) {
  let run = [];
  paths[j].forEach(([x, y], i) => {
    if (y < env[i] - 0.02) run.push([x, y]); else { if (run.length > 1) visible.push(run); run = []; }
    env[i] = Math.min(env[i], y);
  });
  if (run.length > 1) visible.push(run);
}
paths.length = 0; paths.push(...visible);
fs.writeFileSync(process.argv[2], pathsToSVG(paths, { width: W, height: H, units: 'cm' }));
console.log('SVG', process.argv[2], paths.length, 'trazos');
