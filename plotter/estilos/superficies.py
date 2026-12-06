"""Superficies abstractas: telas, relieves, facetas, moiré y composiciones de color tramado.

Técnicas (derivadas de las referencias en input/referencias/):
  tela      Líneas paralelas desplazadas por un campo de pliegues: se comprimen en las sombras y
            se abren en las luces -> tela/drapeado (Ranolph "SURFACES"). Nunca se cruzan.
  relieve   Perfiles de una superficie 3D proyectados en perspectiva oblicua, con líneas ocultas
            eliminadas (dendotmake "doodling in 3D", estilo Joy Division).
  facetas   Forma poliédrica: cada cara se trama con densidad según la luz y con ángulo propio
            (Ranolph "STEPS").
  moire     Curvas cerradas deformadas en dos colores ligeramente desfasadas -> interferencia
            (Ranolph "LIMINAL").
  bloques   Composición de rectángulos tramados en colores primarios con degradados de
            espaciado y líneas guía (chris bly).

Todas reciben plumas del catálogo (--plumas "Micron rojo,Micron negro 0.3") y respetan una
separación mínima entre líneas proporcional al grosor de cada pluma: el resultado pasa el
control de densidad. Ejemplos:
  python superficies.py tela -o tela.svg --papel A3 --plumas "Micron azul" --semilla 4
  python superficies.py bloques -o bloques.svg --plumas "Micron amarillo,Micron rojo,Micron azul,Micron negro 0.3"
"""
import argparse
import json
import os
import numpy as np
import plotlib

CAT = os.path.join(os.path.dirname(__file__), "..", "plumas.json")


# ---------------------------------------------------------------- utilidades
def plumas(spec):
    cat = json.load(open(CAT))["plumas"]
    out = []
    for name in [s.strip() for s in spec.split(",") if s.strip()]:
        exact = [p for p in cat if p["nombre"].lower() == name.lower()]
        cand = exact or [p for p in cat if name.lower() in p["nombre"].lower()]
        if not cand:
            raise SystemExit(f"Pluma no encontrada en el catálogo: {name}")
        cand.sort(key=lambda p: (abs(p["grosor"] - 0.3), len(p["nombre"])))
        out.append(cand[0])
    return out


def smooth_noise(shape, scale, rng, octaves=3):
    """Ruido suave (independiente de cv2) normalizado a [-1, 1]."""
    from scipy.ndimage import zoom
    h, w = shape
    acc = np.zeros(shape)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cells = max(3, int(max(h, w) / (scale / 2 ** o)))
        g = rng.standard_normal((cells, cells))
        z = zoom(g, (h / cells + 1e-9, w / cells + 1e-9), order=3)[:h, :w]
        acc[:z.shape[0], :z.shape[1]] += amp * z
        tot += amp; amp *= 0.5
    acc /= tot
    return acc / (np.abs(acc).max() + 1e-9)


def campo_pliegues(W, H, rng, n=5, res=1.0, ruido=0.25):
    """Altura h(x,y) en [-1,1] de una tela: pliegues alargados (crestas gaussianas curvadas)."""
    xs, ys = np.meshgrid(np.arange(0, W, res), np.arange(0, H, res))
    h = np.zeros_like(xs)
    for _ in range(n):
        cx, cy = rng.uniform(0.15, 0.85) * W, rng.uniform(0.15, 0.85) * H
        ang = rng.uniform(0, np.pi)
        L, Wd = rng.uniform(0.4, 1.0) * max(W, H), rng.uniform(0.04, 0.12) * min(W, H)
        bend = rng.uniform(-1.5, 1.5) / max(W, H)
        u = (xs - cx) * np.cos(ang) + (ys - cy) * np.sin(ang)
        v = -(xs - cx) * np.sin(ang) + (ys - cy) * np.cos(ang)
        v = v - bend * u ** 2                                  # cresta curvada
        h += rng.choice([-1, 1]) * rng.uniform(0.5, 1) * np.exp(-(v / Wd) ** 2) * np.exp(-(u / L) ** 2)
    h += ruido * smooth_noise(h.shape, max(W, H) / 3 / res, rng)
    return h / (np.abs(h).max() + 1e-9), xs, ys


def muestrear(F, x, y, res=1.0):
    from scipy.ndimage import map_coordinates
    return map_coordinates(F, [np.asarray(y) / res, np.asarray(x) / res], order=1, mode="nearest")


def silueta(W, H, rng, m, lobulos=5):
    """Contorno orgánico (blob) centrado: polígono shapely."""
    from shapely.geometry import Polygon
    t = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    r = np.ones_like(t)
    for k in range(2, 2 + lobulos):
        r += rng.uniform(0.02, 0.12) * np.cos(k * t + rng.uniform(0, 2 * np.pi))
    R = (min(W, H) / 2 - m) / r.max()
    return Polygon(np.c_[W / 2 + R * r * np.cos(t), H / 2 + R * r * np.sin(t)])


def tramar(poly, angulo, paso, desfase=0.0):
    """Líneas paralelas (ángulo en rad, separación paso mm) recortadas a un polígono."""
    from shapely.geometry import LineString
    if poly.is_empty or paso <= 0:
        return []
    c = np.array(poly.centroid.coords[0])
    d = np.array([np.cos(angulo), np.sin(angulo)]); n = np.array([-d[1], d[0]])
    R = np.hypot(*(np.array(poly.bounds[2:]) - poly.bounds[:2])) / 2 + paso
    out = []
    for off in np.arange(-R + desfase % paso, R, paso):
        p = c + n * off
        seg = LineString([p - d * R, p + d * R]).intersection(poly)
        for g in getattr(seg, "geoms", [seg]):
            if g.geom_type == "LineString" and g.length > 0.3:
                out.append(np.array(g.coords))
    return out


def salida(a, layers, pens, W, H):
    names = [f'{p["nombre"]}' for p in pens]
    lay = {n: layers[i] for i, n in enumerate(names) if i < len(layers) and layers[i]}
    plotlib.write_svg(a.salida, lay, (W, H), colors={n: p["color"] for n, p in zip(names, pens)},
                      widths={n: p["grosor"] for n, p in zip(names, pens)})
    print("Plumas por capa: " + ", ".join(f"{i + 1}={p['nombre']} {p['grosor']}" for i, p in enumerate(pens)))
    print(f"Preparar: plotter/preparar.sh {a.salida} {a.papel.lower()} " + ",".join(str(p["grosor"]) for p in pens))


# ---------------------------------------------------------------- técnicas
def tela(a, pens, W, H, rng):
    """Líneas verticales desplazadas en x por la altura de la tela (sin cruces)."""
    m = a.margen
    res = 1.0
    h, xs, ys = campo_pliegues(W, H, rng, n=a.pliegues, res=res)
    hx = np.gradient(h, res, axis=1)
    layers = []
    for li, pen in enumerate(pens):
        paso = a.paso or max(1.2, 3.2 * pen["grosor"])
        # amplitud máxima tal que las líneas nunca se acerquen a menos de 1.8x el grosor
        gap_min = 1.8 * pen["grosor"] / paso
        A = a.amplitud if a.amplitud else (1 - gap_min) / max(1e-6, -hx.min())
        A = min(A, (1 - gap_min) / max(1e-6, -hx.min()))
        fase = li * paso / len(pens) + li * a.desfase_capas
        ang = np.deg2rad(li * a.giro_capas)
        lines = []
        for x0 in np.arange(m + fase, W - m, paso):
            y = np.arange(m, H - m, 0.6)
            x = x0 + A * muestrear(h, np.full_like(y, x0), y, res)
            if ang:
                cx, cy = W / 2, H / 2
                x, y = cx + (x - cx) * np.cos(ang) - (y - cy) * np.sin(ang), cy + (x - cx) * np.sin(ang) + (y - cy) * np.cos(ang)
            ok = (x > m) & (x < W - m) & (y > m) & (y < H - m)
            if a.forma:                                         # recorta a una silueta
                from shapely.geometry import Point
                ok &= np.array([a._poly.contains(Point(px, py)) for px, py in zip(x, y)])
            edges = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
            for s0, s1 in zip(edges[::2], edges[1::2]):
                if s1 - s0 > 3:
                    lines.append(np.c_[x[s0:s1], y[s0:s1]])
        layers.append(lines)
        print(f"  capa {li + 1}: paso {paso:.2f} mm, amplitud {A:.1f} mm, {len(lines)} líneas")
    return layers


def relieve(a, pens, W, H, rng):
    """Perfiles horizontales de una superficie, vista oblicua, sin líneas ocultas."""
    m = a.margen
    h, xs, ys = campo_pliegues(W, H, rng, n=a.pliegues, res=1.0, ruido=0.15)
    pen = pens[0]
    paso = a.paso or max(1.5, 4 * pen["grosor"])
    alto = a.amplitud or 0.18 * H
    xg = np.arange(m, W - m, 0.5)
    horizonte = np.full(len(xg), np.inf)
    rows = np.arange(m + alto, H - m, paso)[::-1]                   # de delante (abajo) hacia atrás
    vis = []
    for y0 in rows:
        z = muestrear(h, xg, np.full_like(xg, y0 * 0.85))
        z = (z + 1) / 2
        env = np.sin(np.clip((xg - m) / (W - 2 * m), 0, 1) * np.pi) ** 0.7
        yp = y0 - alto * z * env
        visible = yp < horizonte - 0.15
        horizonte = np.minimum(horizonte, yp)
        edges = np.flatnonzero(np.diff(np.r_[0, visible.astype(int), 0]))
        for s0, s1 in zip(edges[::2], edges[1::2]):
            if s1 - s0 > 2:
                vis.append(np.c_[xg[s0:s1], yp[s0:s1]])
    print(f"  {len(rows)} perfiles, paso {paso:.2f} mm")
    return [vis]


def facetas(a, pens, W, H, rng):
    """Poliedro de caras planas; cada cara tramada según la luz, cada color con su luz."""
    from scipy.spatial import Delaunay
    from shapely.geometry import Polygon
    m = a.margen
    blob = silueta(W, H, rng, m + 10, lobulos=3)
    bx0, by0, bx1, by1 = blob.bounds
    pts = [np.array(p) for p in blob.exterior.coords[::12]]
    while len(pts) < a.caras + len(blob.exterior.coords[::12]):
        p = np.array([rng.uniform(bx0, bx1), rng.uniform(by0, by1)])
        from shapely.geometry import Point
        if blob.buffer(-15).contains(Point(*p)):
            pts.append(p)
    P = np.array(pts)
    hz, _, _ = campo_pliegues(W, H, rng, n=3, res=2.0, ruido=0.1)      # alturas coherentes: papel plegado
    z = (muestrear(hz, P[:, 0], P[:, 1], 2.0) + rng.uniform(-0.25, 0.25, len(P))) * 0.5 * min(W, H)
    tri = Delaunay(P)
    luces = [np.array([np.cos(t), np.sin(t), 0.9]) for t in np.linspace(-2.4, 0.8, len(pens))]
    layers = [[] for _ in pens]
    for s in tri.simplices:
        poly = Polygon(P[s]).intersection(blob)
        if poly.is_empty or poly.area < 4:
            continue
        a3 = np.c_[P[s], z[s]]
        nrm = np.cross(a3[1] - a3[0], a3[2] - a3[0]); nrm /= np.linalg.norm(nrm) + 1e-9
        if nrm[2] < 0:
            nrm = -nrm
        grad = np.array([nrm[0], nrm[1]])
        # casi paralelas en todo el objeto (lectura de "tejido"), girando un poco con la cara
        ang = a.angulo_trama + 0.35 * np.tanh(2 * (np.arctan2(grad[1], grad[0]) % np.pi - np.pi / 2))
        for li, pen in enumerate(pens):
            luz = luces[li] / np.linalg.norm(luces[li])
            b = np.clip(nrm @ luz, 0, 1)                            # 1 = muy iluminada
            cov = a.tinta * (0.12 + 0.88 * (1 - b) ** 1.6)                          # cobertura de tinta deseada
            if cov < 0.03:
                continue
            paso = max(pen["grosor"] / cov, 2.2 * pen["grosor"])
            layers[li] += tramar(poly.buffer(-a.junta), ang + li * np.deg2rad(a.giro_capas * 10), paso, rng.uniform(0, paso))
    if a.contorno:
        layers[-1].append(np.array(blob.exterior.coords))
    print(f"  {len(tri.simplices)} caras")
    return layers


def moire(a, pens, W, H, rng):
    """Anillos cerrados deformados; cada capa con un desfase pequeño -> moiré."""
    m = a.margen
    t = np.linspace(0, 2 * np.pi, 720)
    Rmax = min(W, H) / 2 - m
    lobs = [(k, rng.uniform(0.03, 0.12), rng.uniform(0, 2 * np.pi)) for k in range(2, 6)]
    layers = []
    for li, pen in enumerate(pens):
        paso = a.paso or max(1.2, 3.5 * pen["grosor"])
        rings = []
        n = int(Rmax * 0.92 / paso)
        for i in range(1, n):
            f = i / n
            r = np.ones_like(t)
            for k, amp, ph in lobs:
                r += amp * np.cos(k * t + ph + f * a.torsion + li * a.desfase_capas)
            r = r / (1 + sum(l[1] for l in lobs))
            cx = W / 2 + li * a.desplazamiento * np.cos(f * 3)
            cy = H / 2 + li * a.desplazamiento * np.sin(f * 3)
            rings.append(np.c_[cx + Rmax * f * r * np.cos(t), cy + Rmax * f * r * np.sin(t) * 1.15])
        layers.append(rings)
        print(f"  capa {li + 1}: {len(rings)} anillos, paso {paso:.2f} mm")
    return layers


def bloques(a, pens, W, H, rng):
    """Rectángulos tramados (colores primarios) con degradados, sobre una rejilla con guías."""
    from shapely.geometry import box
    m = a.margen + 15
    rects = [(m, m, W - m, H - m)]
    for _ in range(a.divisiones):                                    # subdivisión tipo Mondrian
        i = int(np.argmax([(r[2] - r[0]) * (r[3] - r[1]) * rng.uniform(0.6, 1.4) for r in rects]))
        x0, y0, x1, y1 = rects.pop(i)
        if (x1 - x0) > (y1 - y0) * rng.uniform(0.7, 1.3):
            c = x0 + (x1 - x0) * rng.uniform(0.3, 0.7); rects += [(x0, y0, c, y1), (c, y0, x1, y1)]
        else:
            c = y0 + (y1 - y0) * rng.uniform(0.3, 0.7); rects += [(x0, y0, x1, c), (x0, c, x1, y1)]
    layers = [[] for _ in pens]
    negro = len(pens) - 1                                             # la última pluma = estructura
    angs = [np.deg2rad(v) for v in (60, 120, 45, 135, 30, 150)]
    for (x0, y0, x1, y1) in rects:
        if rng.random() < a.vacio:
            continue
        colores = list(range(len(pens) - 1)) or [0]
        li = int(rng.choice(colores)) if rng.random() > a.negro else negro
        pen = pens[li]
        base = max(pen["grosor"] / a.tinta, 2.2 * pen["grosor"])
        if rng.random() < 0.35:                                       # bloques solapados / desplazados
            dx, dy = rng.uniform(-0.2, 0.2) * (x1 - x0), rng.uniform(-0.2, 0.2) * (y1 - y0)
            x0, x1, y0, y1 = x0 + dx, x1 + dx, y0 + dy, y1 + dy
        ang = angs[int(rng.integers(len(angs)))]
        poly = box(x0 + 0.8, y0 + 0.8, x1 - 0.8, y1 - 0.8)
        # degradado: el espaciado crece a lo largo del rectángulo (zona densa -> zona abierta)
        k = int(rng.integers(3, 6))
        for j in range(k):
            f0, f1 = j / k, (j + 1) / k
            sub = box(x0 + 0.8, y0 + (y1 - y0) * f0, x1 - 0.8, y0 + (y1 - y0) * f1) if rng.random() < 0.5 \
                else box(x0 + (x1 - x0) * f0, y0 + 0.8, x0 + (x1 - x0) * f1, y1 - 0.8)
            layers[li] += tramar(sub.intersection(poly), ang, base * (1 + 1.6 * j / k))
        if rng.random() < a.sombras:                                  # sombra en negro (profundidad)
            pn = pens[negro]
            layers[negro] += tramar(box(x0, y0, x0 + (x1 - x0) * 0.25, y1), ang + np.pi / 2,
                                    max(pn["grosor"] / (a.tinta * 0.7), 2.5 * pn["grosor"]))
    for (x0, y0, x1, y1) in rects:                                    # guías que se salen
        if rng.random() < 0.6:
            e = rng.uniform(5, 25)
            li = int(rng.integers(len(pens)))
            if rng.random() < 0.5:
                layers[li].append(np.array([[x0 - e, y0], [x1 + e, y0]]))
            else:
                layers[li].append(np.array([[x0, y0 - e], [x0, y1 + e]]))
    if a.contorno:                                                    # círculo de composición
        t = np.linspace(0, 2 * np.pi, 400)
        R = min(W, H) / 2 - m + 5
        layers[negro].append(np.c_[W / 2 + R * np.cos(t), H / 2 + R * np.sin(t)])
    print(f"  {len(rects)} bloques")
    return layers


TECNICAS = {"tela": tela, "relieve": relieve, "facetas": facetas, "moire": moire, "bloques": bloques}
PLUMAS_DEF = {"tela": "Micron azul", "relieve": "Micron negro 0.3", "facetas": "Staedtler triplus cian,Micron morado",
              "moire": "Micron rojo,Micron negro 0.3",
              "bloques": "Micron amarillo,Micron rojo,Micron azul,Micron negro 0.3"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tecnica", choices=TECNICAS)
    ap.add_argument("-o", "--salida", default="superficie.svg")
    ap.add_argument("--papel", default="A3"); ap.add_argument("--horizontal", action="store_true")
    ap.add_argument("--plumas", help="nombres del catálogo separados por coma (una capa por pluma)")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--margen", type=float, default=20)
    ap.add_argument("--paso", type=float, help="separación base entre líneas (mm); por defecto según la pluma")
    ap.add_argument("--amplitud", type=float, help="tela: desplazamiento máx. (mm) · relieve: altura (mm)")
    ap.add_argument("--pliegues", type=int, default=5)
    ap.add_argument("--caras", type=int, default=7, help="facetas: puntos interiores (menos = caras más grandes)")
    ap.add_argument("--angulo-trama", type=float, default=0.12, help="facetas: ángulo base de la trama (rad)")
    ap.add_argument("--junta", type=float, default=0.6, help="facetas: hueco entre caras (mm); 0 = sin hueco")
    ap.add_argument("--tinta", type=float, default=0.4, help="cobertura máxima de tinta por capa (0-1)")
    ap.add_argument("--divisiones", type=int, default=14, help="bloques: número de cortes")
    ap.add_argument("--vacio", type=float, default=0.25, help="bloques: probabilidad de bloque sin tramar")
    ap.add_argument("--negro", type=float, default=0.15, help="bloques: probabilidad de bloque en la última pluma")
    ap.add_argument("--sombras", type=float, default=0.35, help="bloques: probabilidad de sombra tramada")
    ap.add_argument("--giro-capas", type=float, default=2.0, help="tela: giro (grados) entre capas -> moiré")
    ap.add_argument("--desfase-capas", type=float, default=0.6)
    ap.add_argument("--desplazamiento", type=float, default=4.0, help="moire: separación de centros entre capas (mm)")
    ap.add_argument("--torsion", type=float, default=2.5, help="moire: giro de los lóbulos de dentro a fuera")
    ap.add_argument("--forma", action="store_true", help="tela: recortar a una silueta orgánica")
    ap.add_argument("--contorno", action="store_true", help="dibujar contorno / círculo de composición")
    a = ap.parse_args()

    rng = np.random.default_rng(a.semilla)
    W, H = plotlib.paper(a.papel, a.horizontal)
    pens = plumas(a.plumas or PLUMAS_DEF[a.tecnica])
    if a.forma:
        a._poly = silueta(W, H, rng, a.margen + 10)
    print(f"{a.tecnica} · {a.papel} · semilla {a.semilla}")
    layers = TECNICAS[a.tecnica](a, pens, W, H, rng)
    salida(a, layers, pens, W, H)


if __name__ == "__main__":
    main()
