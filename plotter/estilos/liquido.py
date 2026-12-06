"""Líquido: gradientes fluidos tipo seda/agua traducidos a líneas de plotter con varios colores.

1. Campo líquido: ruido fractal con "domain warping" (el ruido deforma su propio espacio dos veces).
2. Líneas de flujo con separación uniforme que siguen las bandas y se juntan en los pliegues.
3. Mapa de gradiente: cada valor del campo corresponde a una mezcla de plumas (como un gradient map).
   A lo largo de cada línea la pluma cambia gradualmente según el valor del campo (cada línea tiene
   un umbral fijo), así el color pasa de uno a otro sin saltos.
4. Grano: las líneas se cortan en guiones según un ruido fino, como el grano de las referencias.

  python liquido.py -o liquido.svg --papel A3 \
      --plumas "Micron negro 0.3,Micron azul,Staedtler triplus cian,Micron rojo" \
      --mapa "0:1,0.30:2,0.50:3,0.62:2,0.75:4,0.9:papel,1:papel"
El mapa: pares valor:pluma (índice 1..N de --plumas, o 'papel' = sin tinta), ordenados de 0 a 1.
"""
import argparse
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
import plotlib
from superficies import plumas


def ruido(shape, escala, rng, octavas=3):
    h, w = shape
    acc = np.zeros(shape); amp = 1.0; tot = 0.0
    for o in range(octavas):
        n = max(3, int(max(h, w) / (escala / 2 ** o)))
        g = rng.standard_normal((n + 1, n + 1))
        z = zoom(g, ((h + 2) / (n + 1), (w + 2) / (n + 1)), order=3)[:h, :w]
        acc += amp * z; tot += amp; amp *= 0.5
    return acc / tot


def campo(W, H, res, rng, escala, warp, giro):
    """Domain warping: f(p + k*q(p + k*r(p)))."""
    shape = (int(H * res), int(W * res))
    ys, xs = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
    E = escala * res
    q1, q2, r1, r2 = (ruido(shape, E, rng) for _ in range(4))
    k = warp * E / 4
    base = ruido(shape, E * 1.3, rng)
    # dirección dominante (como las vetas de seda)
    c, s = np.cos(giro), np.sin(giro)
    base = base + 0.9 * (xs * c + ys * s) / max(shape)
    y1 = ys + k * r1; x1 = xs + k * r2
    qa = map_coordinates(q1, [y1, x1], order=1, mode="reflect")
    qb = map_coordinates(q2, [y1, x1], order=1, mode="reflect")
    f = map_coordinates(base, [ys + k * qa, xs + k * qb], order=1, mode="reflect")
    f = gaussian_filter(f, res * 0.8)
    lo, hi = np.percentile(f, [1, 99])
    return np.clip((f - lo) / (hi - lo), 0, 1)


def pesos(mapa, npl):
    """Devuelve función t -> matriz (npl, ...) con la proporción de cada pluma."""
    stops = []
    for par in mapa.split(","):
        t, p = par.split(":")
        stops.append((float(t), None if p.strip() == "papel" else int(p) - 1))
    ts = np.array([s[0] for s in stops])

    def f(t):
        out = np.zeros((npl,) + t.shape)
        for k in range(npl):
            y = np.array([1.0 if s[1] == k else 0.0 for s in stops])
            out[k] = np.interp(t, ts, y)
        return out
    return f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--salida", default="liquido.svg")
    ap.add_argument("--papel", default="A3"); ap.add_argument("--horizontal", action="store_true")
    ap.add_argument("--plumas", default="Micron negro 0.3,Micron azul,Staedtler triplus cian,Micron rojo")
    ap.add_argument("--mapa", default="0:1,0.28:2,0.48:3,0.6:2,0.74:4,0.88:papel,1:papel")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--escala", type=float, default=260, help="tamaño de las formas líquidas (mm)")
    ap.add_argument("--warp", type=float, default=1.1, help="cuánto se retuerce el líquido")
    ap.add_argument("--giro", type=float, default=35, help="dirección dominante de las vetas (grados)")
    ap.add_argument("--separacion", type=float, default=0.95, help="separación entre líneas en zonas tranquilas (mm)")
    ap.add_argument("--pliegue", type=float, default=0.3, help="cuánto se juntan las líneas en los pliegues (0-0.5)")
    ap.add_argument("--cobertura", type=float, default=0.95, help="fracción de líneas con tinta en el color más intenso")
    ap.add_argument("--grano", type=float, default=0.35, help="0 = líneas continuas, 1 = muy granulado")
    ap.add_argument("--margen", type=float, default=18)
    ap.add_argument("--forma", choices=["rect", "aro", "circulo"], default="rect", help="recorte de la composición")
    a = ap.parse_args()

    rng = np.random.default_rng(a.semilla)
    W, H = plotlib.paper(a.papel, a.horizontal)
    pens = plumas(a.plumas)
    N = len(pens)
    res = 2.0
    F = campo(W, H, res, rng, a.escala, a.warp, np.deg2rad(a.giro))
    gy, gx = np.gradient(F, 1 / res)
    G = np.hypot(gx, gy) + 1e-6                     # |∇F| por mm
    wfun = pesos(a.mapa, N)
    granof = ruido(F.shape, 6 * res, np.random.default_rng(a.semilla + 7), octavas=2)
    granof = (granof - granof.mean()) / (granof.std() + 1e-9)

    m = a.margen
    def dentro(x, y):
        ok = (x > m) & (x < W - m) & (y > m) & (y < H - m)
        if a.forma != "rect":
            R = min(W, H) / 2 - m
            d = np.hypot(x - W / 2, y - H / 2)
            ok &= d < R
            if a.forma == "aro":
                ok &= d > R * 0.42
        return ok

    # ---- líneas de flujo con separación uniforme (siguen las bandas del líquido)
    gw_, gh_ = F.shape[1], F.shape[0]
    def muestra(A, x, y):
        return A[min(max(int(y * res), 0), gh_ - 1), min(max(int(x * res), 0), gw_ - 1)]
    Gn = G / np.percentile(G, 95)
    sep_max = a.separacion
    sep_min = max(2.3 * max(p["grosor"] for p in pens), sep_max * (1 - a.pliegue))
    def sep_en(x, y):                         # más juntas donde el líquido se pliega (gradiente fuerte)
        return sep_max - (sep_max - sep_min) * min(1.0, muestra(Gn, x, y))
    cell = sep_min / 2.5                       # rejilla de ocupación: guarda el id de la línea (0 = libre)
    occ = np.zeros((int(H / cell) + 2, int(W / cell) + 2), np.int32)
    discos = {}
    def disco(r):
        if r not in discos:
            yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
            discos[r] = (xx ** 2 + yy ** 2) <= r * r
        return discos[r]
    def libre(x, y, d, propia):
        cx, cy = int(x / cell), int(y / cell); r = int(np.ceil(d / cell))
        if cy - r < 0 or cx - r < 0 or cy + r + 1 > occ.shape[0] or cx + r + 1 > occ.shape[1]:
            return True
        blk = occ[cy - r:cy + r + 1, cx - r:cx + r + 1]
        hit = blk[disco(r)]
        return not np.any((hit != 0) & (hit != propia))
    def marcar(x, y, lid):
        occ[int(y / cell), int(x / cell)] = lid
    def dir_en(x, y):
        vx, vy = -muestra(gy, x, y), muestra(gx, x, y)   # tangente a las bandas
        n = np.hypot(vx, vy) + 1e-12
        return vx / n, vy / n
    paso = 0.5
    seeds = np.stack(np.meshgrid(np.arange(m, W - m, sep_min), np.arange(m, H - m, sep_min)), -1).reshape(-1, 2)
    rng.shuffle(seeds)
    curvas = []
    for sx, sy in seeds:
        if not dentro(np.array([sx]), np.array([sy]))[0] or not libre(sx, sy, sep_en(sx, sy), -1):
            continue
        lid = len(curvas) + 1
        mitad = []
        for signo in (1, -1):
            x, y, pts, pdx, pdy = sx, sy, [], None, None
            for _ in range(4000):
                dx, dy = dir_en(x, y)
                if pdx is not None and dx * pdx + dy * pdy < 0:
                    dx, dy = -dx, -dy
                if pdx is None and signo < 0:
                    dx, dy = -dx, -dy
                pdx, pdy = dx, dy
                x, y = x + dx * paso, y + dy * paso
                if not dentro(np.array([x]), np.array([y]))[0] or not libre(x, y, 0.8 * sep_en(x, y), lid):
                    break
                pts.append((x, y))
            mitad.append(pts)
        pts = mitad[1][::-1] + [(sx, sy)] + mitad[0]
        if len(pts) < 8:
            continue
        for (x, y) in pts:
            marcar(x, y, lid)
        curvas.append(np.array(pts))
    print(f"  {len(curvas)} líneas de flujo (separación {sep_min:.2f}-{sep_max:.2f} mm)")

    # ---- color: cada línea tiene un rango fijo; a lo largo de ella cambia de pluma según el mapa
    layers = [[] for _ in pens]
    ranks = np.random.default_rng(a.semilla + 3).random(len(curvas))
    for ci, c in enumerate(curvas):
        iy = np.clip((c[:, 1] * res).astype(int), 0, gh_ - 1); ix = np.clip((c[:, 0] * res).astype(int), 0, gw_ - 1)
        t = F[iy, ix]
        w = wfun(t) * a.cobertura                                    # (N, puntos)
        cum = np.cumsum(w, axis=0)
        r = ranks[ci] + a.grano * 0.12 * granof[iy, ix]               # grano: el umbral tiembla
        ink = np.full(len(c), -1)
        for k in range(N - 1, -1, -1):
            lo = cum[k - 1] if k else 0
            ink[(r >= lo) & (r < cum[k])] = k
        e = np.flatnonzero(np.diff(np.r_[-2, ink, -2]))
        for s0, s1 in zip(e[:-1], e[1:]):
            if ink[s0] >= 0 and s1 - s0 > 6:
                layers[ink[s0]].append(c[s0:min(s1 + 1, len(c))])
    for p, L in zip(pens, layers):
        print(f"  {p['nombre']}: {len(L)} trazos")
    names = [p["nombre"] for p in pens]
    plotlib.write_svg(a.salida, dict(zip(names, layers)), (W, H), colors={n: p["color"] for n, p in zip(names, pens)},
                      widths={n: p["grosor"] for n, p in zip(names, pens)})
    print(f"Preparar: plotter/preparar.sh {a.salida} {a.papel.lower()} " + ",".join(str(p['grosor']) for p in pens))


if __name__ == "__main__":
    main()
