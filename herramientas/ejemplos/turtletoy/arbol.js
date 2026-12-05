// Script estilo Turtletoy: árbol fractal recursivo (pégalo tal cual en turtletoy.net)
Canvas.setpenopacity && Canvas.setpenopacity(1);
const turtle = new Turtle();
let seed = 11;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function branch(len, depth) {
  if (depth === 0 || len < 1.2) return;
  turtle.forward(len);
  const spread = 18 + rnd() * 14;
  turtle.left(spread);  branch(len * (0.68 + rnd() * 0.1), depth - 1);
  turtle.right(spread * 2); branch(len * (0.68 + rnd() * 0.1), depth - 1);
  turtle.left(spread);
  turtle.penup(); turtle.backward(len); turtle.pendown();
}
function walk(i) {
  for (let k = 0; k < 7; k++) {          // suelo: líneas de hierba
    turtle.jump(-80 + k * 3, 95 + k * 1.2); turtle.setheading(0); turtle.forward(160 - k * 6);
  }
  turtle.jump(0, 95); turtle.setheading(-90);
  branch(38, 11);
  return false;
}
