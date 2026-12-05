// p5.js + p5.js-svg: anillos deformados con ruido Perlin (A4 a 96 ppp)
function setup() {
  createCanvas(794, 1123, SVG);
  noFill(); stroke(20); strokeWeight(1);
  noiseSeed(7);
  const cx = width / 2, cy = height / 2;
  for (let r = 15; r < 290; r += 5) {
    beginShape();
    for (let a = 0; a < TWO_PI; a += 0.03) {
      const n = noise(cos(a) * 1.2 + 5, sin(a) * 1.2 + 5, r * 0.012);
      const rr = r + (n - 0.5) * r * 0.9;
      vertex(cx + rr * cos(a), cy + rr * sin(a) * 1.35);
    }
    endShape(CLOSE);
  }
  noLoop();
}
