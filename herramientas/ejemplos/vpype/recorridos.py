"""vpype: muestra los movimientos con la pluma levantada (rojo) antes y después de optimizar."""
import sys, numpy as np, vpype as vp, vpype_cli
src, out = sys.argv[1], sys.argv[2]
before = vp.read_multilayer_svg(src, 0.1)
after = vpype_cli.execute("linemerge --tolerance 0.3mm linesort", vp.read_multilayer_svg(src, 0.1))

def panel(doc, ox, title):
    lines = [l for lc in doc.layers.values() for l in lc]
    W, H = doc.page_size
    s = 380 / W
    parts, travel = [], 0.0
    for l in lines:
        pts = " ".join(f"{ox + p.real * s:.1f},{40 + p.imag * s:.1f}" for p in l)
        parts.append(f'<polyline points="{pts}" stroke="#555" stroke-width="0.6" fill="none"/>')
    for a, b in zip(lines[:-1], lines[1:]):
        travel += abs(b[0] - a[-1])
        parts.append(f'<line x1="{ox + a[-1].real * s:.1f}" y1="{40 + a[-1].imag * s:.1f}" x2="{ox + b[0].real * s:.1f}" '
                     f'y2="{40 + b[0].imag * s:.1f}" stroke="#e0242c" stroke-width="0.7"/>')
    m = travel * 25.4 / 96 / 1000
    parts.append(f'<text x="{ox + 190}" y="28" font-family="sans-serif" font-size="16" text-anchor="middle">{title}: {m:.1f} m en el aire</text>')
    return "\n".join(parts), H * s

a, h = panel(before, 10, "Antes")
b, _ = panel(after, 410, "Después de vpype")
open(out, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{h + 60:.0f}" viewBox="0 0 800 {h + 60:.0f}"><rect width="100%" height="100%" fill="white"/>{a}{b}</svg>')
print("ok", out)
