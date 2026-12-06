"""Aro derretido: toro 3D con pliegues de tela, que cede y gotea hacia abajo sin perder su forma.

Capas (una por pluma):
  1  líneas longitudinales (recorren el aro): volumen por compresión, técnica "tela"
  2  la misma familia con ~6 % más líneas: el cruce con la capa 1 crea moiré
  3  tercera familia solo en la sombra: profundidad
Las líneas ocultas se eliminan con un z-buffer y cada familia se aclara automáticamente donde
sus líneas se aprietan en pantalla (siluetas), para no saturar el papel.

  python aro.py -o aro.svg --papel A3 --plumas "Micron azul,Micron verde,Micron negro 0.3" --semilla 3
"""
import argparse
import numpy as np
import plotlib
from superficies import plumas


def superficie(u, v, a, rng_params):
    """Punto 3D del aro derretido para parámetros u (alrededor del aro) y v (alrededor del tubo)."""
    R, r = a.radio, a.tubo
    folds, drips = rng_params
    # pliegues de tela: ondas que viajan en diagonal sobre el tubo
    rr = r * np.ones_like(u)
    for k, amp, ph, tw in folds:
        rr = rr + r * amp * np.sin(k * u + tw * v + ph)
    # el tubo se ensancha abajo (la masa cae)
    bajo = np.clip(-np.sin(u), 0, 1)
    rr = rr * (1 + a.ensanche * bajo ** 2)
    x = (R + rr * np.cos(v)) * np.cos(u)
    y = (R + rr * np.cos(v)) * np.sin(u)
    z = rr * np.sin(v)
    # gravedad: hundimiento general de la mitad inferior + cara inferior del tubo más blanda
    caida = a.derretir * R * (bajo ** 1.6) * (0.6 + 0.4 * np.clip(-np.cos(v) * np.sin(u), 0, 1))
    # goteos: lóbulos que estiran hacia abajo solo la cara inferior del tubo
    for uc, w, L in drips:
        du = np.angle(np.exp(1j * (u - uc)))
        lado = np.clip(np.cos(v) * -np.sign(np.sin(u)) + 0.2, 0, 1) ** 1.5
        caida = caida + L * R * np.exp(-(du / w) ** 2) * lado
    y = y - caida
    return np.stack([x, y, z], -1)


def girar(P, ax, ay):
    ca, sa, cb, sb = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    x, z = x * cb + z * sb, -x * sb + z * cb           # giro vertical (tres cuartos)
    y, z = y * ca - z * sa, y * sa + z * ca            # inclinación (vista desde arriba)
    return np.stack([x, y, z], -1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--salida", default="aro.svg")
    ap.add_argument("--papel", default="A3"); ap.add_argument("--horizontal", action="store_true")
    ap.add_argument("--plumas", default="Micron azul,Micron verde,Micron negro 0.3")
    ap.add_argument("--semilla", type=int, default=3)
    ap.add_argument("--radio", type=float, default=80, help="radio del aro (mm, antes de encajar)")
    ap.add_argument("--tubo", type=float, default=24, help="radio del tubo (mm)")
    ap.add_argument("--derretir", type=float, default=0.22, help="hundimiento de la mitad inferior (fracción del radio)")
    ap.add_argument("--goteos", type=int, default=4)
    ap.add_argument("--largo-goteo", type=float, default=0.9, help="largo máx. de los goteos (fracción del radio)")
    ap.add_argument("--ensanche", type=float, default=0.35, help="ensanche del tubo abajo")
    ap.add_argument("--pliegues", type=int, default=4)
    ap.add_argument("--inclinacion", type=float, default=38, help="grados: vista desde arriba")
    ap.add_argument("--giro", type=float, default=-18, help="grados: giro tres cuartos")
    ap.add_argument("--lineas", type=int, default=180, help="líneas longitudinales (capa 1, antes de aclarar)")
    ap.add_argument("--secciones", type=int, default=0, help="anillos del tubo añadidos a la última capa (0 = no)")
    ap.add_argument("--moire", type=float, default=1.06, help="proporción de líneas verde/azul (1.03-1.12): crea el moiré")
    ap.add_argument("--corte", type=float, default=0.5, help="altura (0 arriba, 1 abajo) donde cambia el color")
    ap.add_argument("--franja", type=float, default=0.22, help="ancho de la franja donde conviven ambos colores (moiré)")
    ap.add_argument("--sep", default="1.0,1.15,1.2", help="separación mínima en pantalla por capa (mm)")
    ap.add_argument("--sombra", type=float, default=0.38, help="la capa 3 aparece donde la luz < este valor")
    ap.add_argument("--margen", type=float, default=22)
    a = ap.parse_args()

    rng = np.random.default_rng(a.semilla)
    W, H = plotlib.paper(a.papel, a.horizontal)
    pens = plumas(a.plumas)
    folds = [(int(rng.integers(5, 13)), rng.uniform(0.02, 0.05), rng.uniform(0, 2 * np.pi), rng.choice([-2, -1, 1, 2]))
             for _ in range(a.pliegues)]
    drips = [(rng.uniform(-np.pi * 0.85, -np.pi * 0.15), rng.uniform(0.07, 0.16), rng.uniform(0.35, 1.0) * a.largo_goteo)
             for _ in range(a.goteos)]
    prm = (folds, drips)
    ax, ay = np.deg2rad(a.inclinacion), np.deg2rad(a.giro)

    def proyectar(u, v):
        return girar(superficie(u, v, a, prm), ax, ay)

    # --- encaje en el papel y z-buffer
    U, V = np.meshgrid(np.linspace(0, 2 * np.pi, 3200, endpoint=False), np.linspace(0, 2 * np.pi, 640, endpoint=False))
    P = proyectar(U, V)
    mn, mx = P[..., :2].reshape(-1, 2).min(0), P[..., :2].reshape(-1, 2).max(0)
    s = min((W - 2 * a.margen) / (mx[0] - mn[0]), (H - 2 * a.margen) / (mx[1] - mn[1]))
    off = np.array([(W - (mx[0] - mn[0]) * s) / 2, (H - (mx[1] - mn[1]) * s) / 2])

    def pantalla(Q):                                    # mm en el papel (y hacia abajo), profundidad (mayor = más cerca)
        xy = (Q[..., :2] - mn) * s
        return np.stack([off[0] + xy[..., 0], H - off[1] - xy[..., 1]], -1), Q[..., 2] * s

    res = 3.0
    gw, gh = int(W * res) + 1, int(H * res) + 1
    zb = np.full(gh * gw, -np.inf)
    xy, z = pantalla(P)
    ix = np.clip((xy[..., 0] * res).astype(int), 0, gw - 1); iy = np.clip((xy[..., 1] * res).astype(int), 0, gh - 1)
    np.maximum.at(zb, (iy * gw + ix).ravel(), z.ravel())
    zb = zb.reshape(gh, gw)
    from scipy.ndimage import maximum_filter
    zb = maximum_filter(zb, size=3)

    def visible(xy, z, eps=1.2):
        ix = np.clip((xy[..., 0] * res).astype(int), 0, gw - 1); iy = np.clip((xy[..., 1] * res).astype(int), 0, gh - 1)
        return z >= zb[iy, ix] - eps

    # luz para la sombra (normal por diferencias finitas)
    luz = np.array([-0.5, 0.6, 0.62]); luz /= np.linalg.norm(luz)

    def brillo(u, v):
        e = 1e-3
        Pu = proyectar(u + e, v) - proyectar(u - e, v)
        Pv = proyectar(u, v + e) - proyectar(u, v - e)
        n = np.cross(Pu, Pv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        n = n * np.sign(n[..., 2:3] + 1e-9)            # hacia el espectador
        return np.clip(n @ luz, 0, 1)

    def familia(Uf, Vf, sep, extra=None):
        """Uf, Vf: (N lineas, T puntos). Devuelve polilíneas visibles, aclaradas por separación en pantalla."""
        xy, z = pantalla(proyectar(Uf, Vf))
        d = np.linalg.norm(np.roll(xy, -1, axis=0) - xy, axis=-1)          # distancia a la línea vecina
        N = len(Uf)
        idx = np.arange(N)[:, None]
        nivel = np.ceil(np.log2(np.maximum(sep / np.maximum(d, 1e-6), 1))).astype(int)
        keep = (idx % (2 ** np.clip(nivel, 0, 10))) == 0
        m = keep & visible(xy, z)
        if extra is not None:
            m &= extra
        lines = []
        for i in range(N):
            e = np.flatnonzero(np.diff(np.r_[0, m[i].astype(int), 0]))
            for s0, s1 in zip(e[::2], e[1::2]):
                if s1 - s0 > 3:
                    lines.append(xy[i, s0:s1])
        return lines

    seps = [float(x) for x in a.sep.split(",")]
    T = 1800
    t = np.linspace(0, 2 * np.pi, T)

    def longitudinales(n, fase, sep, extra_fn=None):
        vv = np.linspace(0, 2 * np.pi, n, endpoint=False) + fase
        Uf, Vf = np.tile(t, (n, 1)), np.repeat(vv[:, None], T, 1)
        return familia(Uf, Vf, sep, extra=None if extra_fn is None else extra_fn(Uf, Vf))

    # Moiré: azul y verde son la misma familia con un número de líneas ligeramente distinto.
    # reparto del color en vertical: arriba capa 1, abajo (lo que cae) capa 2, franja común = moiré
    y0p, y1p = H - off[1] - (mx[1] - mn[1]) * s, H - off[1]
    ruido_b = np.random.default_rng(a.semilla + 99).uniform(0, 2 * np.pi, 3)

    def zona(Uf, Vf):
        xy, _ = pantalla(proyectar(Uf, Vf))
        yn = (xy[..., 1] - y0p) / (y1p - y0p)
        borde = a.corte + 0.06 * np.sin(3 * Uf + ruido_b[0]) + 0.04 * np.sin(5 * Uf + ruido_b[1])
        return yn - borde                                # <0 arriba, >0 abajo

    b = a.franja / 2
    layers = [longitudinales(a.lineas, 0.0, seps[0], lambda U_, V_: zona(U_, V_) < b),
              longitudinales(int(a.lineas * a.moire), 0.37, seps[1], lambda U_, V_: zona(U_, V_) > -b)]
    if len(pens) > 2:                                   # negro: tercera familia, solo en la sombra
        layers.append(longitudinales(int(a.lineas * (2 - a.moire)), 0.71, seps[2],
                                     lambda Uf, Vf: brillo(Uf, Vf) < a.sombra))
    if a.secciones:                                     # opcional: anillos del tubo en la última capa
        uu = np.linspace(0, 2 * np.pi, a.secciones, endpoint=False)
        t2 = np.linspace(0, 2 * np.pi, 500)
        layers[-1] += familia(np.repeat(uu[:, None], 500, 1), np.tile(t2, (a.secciones, 1)), seps[-1] * 2)
    names = [p["nombre"] for p in pens]
    lay = {n: L for n, L in zip(names, layers)}
    plotlib.write_svg(a.salida, lay, (W, H), colors={n: p["color"] for n, p in zip(names, pens)},
                      widths={n: p["grosor"] for n, p in zip(names, pens)})
    for n, L in lay.items():
        print(f"  {n}: {len(L)} trazos")
    print(f"Preparar: plotter/preparar.sh {a.salida} {a.papel.lower()} " + ",".join(str(p['grosor']) for p in pens))


if __name__ == "__main__":
    main()
