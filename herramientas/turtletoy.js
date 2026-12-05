// Motor compatible con la API de Turtletoy (turtletoy.net) para ejecutar sus scripts fuera de la web
// y exportar SVG. Coordenadas de Turtletoy: de -100 a 100. uso: node turtletoy.js script.js out.svg
const fs = require('fs'), vm = require('vm');
const paths = []; let cur = null;
function Canvas() {}
class Turtle {
  constructor(x = 0, y = 0) { this.x = x; this.y = y; this.h = 0; this.down = true; }
  _move(x, y) {
    if (this.down) { if (!cur || cur.at !== this) { cur = { at: this, pts: [[this.x, this.y]] }; paths.push(cur); } cur.pts.push([x, y]); }
    else cur = null;
    this.x = x; this.y = y;
  }
  forward(d) { const a = this.h * Math.PI / 180; this._move(this.x + d * Math.cos(a), this.y + d * Math.sin(a)); }
  backward(d) { this.forward(-d); }
  right(a) { this.h += a; } left(a) { this.h -= a; }
  penup() { this.down = false; cur = null; } pendown() { this.down = true; }
  jump(x, y) { if (Array.isArray(x)) [x, y] = x; this.penup(); this.x = x; this.y = y; this.pendown(); }
  goto(x, y) { if (Array.isArray(x)) [x, y] = x; this._move(x, y); }
  setheading(a) { this.h = a; } seth(a) { this.h = a; } heading() { return this.h; }
  position() { return [this.x, this.y]; } xcor() { return this.x; } ycor() { return this.y; }
  pu() { this.penup(); } pd() { this.pendown(); } fd(d) { this.forward(d); } bk(d) { this.backward(d); }
  rt(a) { this.right(a); } lt(a) { this.left(a); } isdown() { return this.down; }
}
const [src, out] = process.argv.slice(2);
const ctx = { Turtle, Canvas, Math, console };
vm.createContext(ctx); vm.runInContext(fs.readFileSync(src, 'utf8'), ctx);
if (typeof ctx.walk === 'function') { for (let i = 0; i < 1e6 && ctx.walk(i) !== false; i++); }
const body = paths.filter(p => p.pts.length > 1).map(p =>
  `<polyline points="${p.pts.map(([x, y]) => `${x.toFixed(3)},${y.toFixed(3)}`).join(' ')}"/>`).join('\n');
fs.writeFileSync(out, `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="-100 -141.4 200 282.8">
<g fill="none" stroke="#111" stroke-width="0.15" stroke-linecap="round">${body}</g></svg>`);
console.log('SVG', out, paths.length, 'trazos');
