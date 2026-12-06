"""Capas líquidas superpuestas: varias láminas, cada una con su propio campo, técnica y colores.

Cada capa (de atrás hacia delante) define:
  modo     "flujo" (líneas de flujo equiespaciadas) o "curvas" (curvas de nivel, aspecto topográfico)
  semilla, escala, warp, giro          su campo líquido
  forma    umbral sobre su campo para recortar una lámina orgánica (null = página entera)
  mapa     [[t, "pluma"|"papel"], ...] mapa de gradiente de esa capa
  separacion, cobertura, grano
Superposición:
  "opaco"        cada lámina tapa a las de atrás, con borde y sombra proyectada (relieve de papel)
  "transparente" las láminas se cruzan; las tintas se multiplican (veladuras, tejido, moiré)

  python capas.py --preset hojas -o hojas.svg
  python capas.py --preset veladuras -o veladuras.svg
  python capas.py --spec mis_capas.json -o obra.svg
"""
import argparse
import json
import numpy as np
from scipy.ndimage import binary_erosion, binary_dilation, map_coordinates, shift as ndshift
import plotlib
from superficies import plumas
from liquido import campo, ruido

PRESETS = {
    "hojas": {
        "superposicion": "opaco", "sombra": {"pluma": "Micron negro 0.3", "dx": 7, "dy": 10, "cobertura": 1.0},
        "capas": [
            {"modo": "flujo", "semilla": 11, "escala": 300, "warp": 0.9, "giro": 60, "forma": None,
             "mapa": [[0, "Staedtler triplus cian"], [0.45, "Micron azul"], [0.7, "Staedtler triplus cian"], [1, "papel"]],
             "separacion": 1.15, "cobertura": 0.8},
            {"modo": "curvas", "semilla": 23, "escala": 220, "warp": 1.3, "giro": -20, "forma": 0.52,
             "mapa": [[0, "Micron rojo"], [0.5, "Micron naranja"], [0.8, "Micron rojo"], [1, "Micron naranja"]],
             "separacion": 1.0, "cobertura": 0.9},
            {"modo": "flujo", "semilla": 37, "escala": 180, "warp": 1.2, "giro": 10, "forma": 0.62,
             "mapa": [[0, "Micron negro 0.3"], [0.5, "Micron azul"], [0.8, "Micron negro 0.3"], [1, "Micron azul"]],
             "separacion": 0.85, "cobertura": 0.95},
        ]},
    "veladuras": {
        "superposicion": "transparente",
        "capas": [
            {"modo": "flujo", "semilla": 5, "escala": 280, "warp": 1.0, "giro": 35, "forma": 0.38,
             "mapa": [[0, "Micron amarillo"], [0.5, "Micron naranja"], [0.8, "Micron rojo"], [1, "Micron rojo"]],
             "separacion": 1.25, "cobertura": 0.95},
            {"modo": "curvas", "semilla": 9, "escala": 240, "warp": 1.2, "giro": -55, "forma": 0.42,
             "mapa": [[0, "Staedtler triplus cian"], [0.6, "Micron azul"], [1, "Micron azul"]],
             "separacion": 1.25, "cobertura": 0.95},
        ]},
    "noche": {
        "superposicion": "opaco", "sombra": {"pluma": "papel", "dx": 4, "dy": 6, "cobertura": 1.0}, "color_papel": "#15171c",
        "capas": [
            {"modo": "curvas", "semilla": 2, "escala": 260, "warp": 1.1, "giro": 35, "forma": None,
             "mapa": [[0, "papel"], [0.35, "Gelly Roll Moonlight azul"], [0.6, "Gelly Roll Moonlight turquesa"], [1, "Gelly Roll Moonlight azul"]],
             "separacion": 1.3, "cobertura": 0.8},
            {"modo": "flujo", "semilla": 41, "escala": 200, "warp": 1.3, "giro": -30, "forma": 0.6,
             "mapa": [[0.55, "Gelly Roll Moonlight rojo"], [0.72, "Gelly Roll Moonlight naranja"], [0.9, "Gelly Roll Moonlight rojo"], [0.97, "Gelly Roll blanco 0.5"], [1, "Gelly Roll blanco 0.5"]],
             "separacion": 1.2, "cobertura": 0.95},
        ]},
    "recortes": {
        "superposicion": "opaco",
        "sombra": {"pluma": "Micron negro 0.3", "dx": 6, "dy": 9, "modo": "trama", "angulo": 45, "paso": 1.0},
        "capas": [
            {"modo": "curvas", "semilla": 3, "escala": 320, "warp": 0.9, "giro": 70, "forma": None,
             "mapa": [[0, "Staedtler triplus cian"], [0.6, "Micron azul"], [1, "Staedtler triplus cian"]],
             "separacion": 1.3, "cobertura": 0.85},
            {"modo": "flujo", "semilla": 14, "escala": 260, "warp": 1.0, "giro": 20, "forma": 0.45,
             "mapa": [[0, "Micron amarillo"], [0.6, "Micron naranja"], [1, "Micron amarillo"]],
             "separacion": 1.1, "cobertura": 0.9},
            {"modo": "curvas", "semilla": 29, "escala": 220, "warp": 1.2, "giro": -15, "forma": 0.55,
             "mapa": [[0, "Micron rojo"], [0.7, "Micron naranja"], [1, "Micron rojo"]],
             "separacion": 1.1, "cobertura": 0.9},
            {"modo": "flujo", "semilla": 47, "escala": 190, "warp": 1.3, "giro": 5, "forma": 0.64,
             "mapa": [[0, "Micron azul"], [0.7, "Micron negro 0.3"], [1, "Micron azul"]],
             "separacion": 0.95, "cobertura": 0.95},
            {"modo": "curvas", "semilla": 61, "escala": 160, "warp": 1.4, "giro": 40, "forma": 0.74,
             "mapa": [[0, "Micron rojo"], [1, "Micron rojo"]], "separacion": 1.0, "cobertura": 0.9},
        ]},
    "veladuras_frias": {
        "superposicion": "transparente",
        "capas": [
            {"modo": "flujo", "semilla": 8, "escala": 280, "warp": 1.0, "giro": 30, "forma": 0.36,
             "mapa": [[0, "Micron azul real"], [0.55, "Micron azul"], [0.85, "Micron negro 0.3"], [1, "Micron negro 0.3"]],
             "separacion": 1.25, "cobertura": 0.95},
            {"modo": "curvas", "semilla": 19, "escala": 250, "warp": 1.2, "giro": -50, "forma": 0.4,
             "mapa": [[0, "Micron verde claro"], [0.55, "Micron verde"], [1, "Micron verde"]],
             "separacion": 1.25, "cobertura": 0.95},
        ]},
    "aro": {
        "superposicion": "opaco",
        "recorte": {"tipo": "aro", "radio": 0.37, "grosor": 0.46, "caida": 0.14, "goteos": 4, "largo": 0.95, "semilla": 5},
        "sombra": {"pluma": "Micron negro 0.3", "dx": 5, "dy": 8, "modo": "trama", "angulo": 45, "paso": 1.0},
        "capas": [
            {"modo": "curvas", "semilla": 12, "escala": 200, "warp": 1.1, "giro": 90, "forma": None,
             "mapa": [[0, "Micron azul"], [0.5, "Micron azul real"], [1, "Micron azul"]],
             "separacion": 1.05, "cobertura": 0.9},
            {"modo": "flujo", "semilla": 34, "escala": 150, "warp": 1.2, "giro": 0, "forma": 0.47,
             "mapa": [[0, "Micron verde"], [0.6, "Micron verde claro"], [0.9, "Micron verde"], [1, "Micron verde"]],
             "separacion": 0.95, "cobertura": 0.95},
            {"modo": "curvas", "semilla": 52, "escala": 120, "warp": 1.3, "giro": 45, "forma": 0.6,
             "mapa": [[0, "Micron negro 0.3"], [1, "Micron negro 0.3"]], "separacion": 1.0, "cobertura": 0.85},
        ]},
}


def pesos(mapa, t):
    ts = np.array([s[0] for s in mapa], float)
    out = {}
    for name in {s[1] for s in mapa if s[1] != "papel"}:
        out[name] = np.interp(t, ts, [1.0 if s[1] == name else 0.0 for s in mapa])
    return out


def lineas_flujo(F, gx, gy, G, region, res, W, H, sep_max, sep_min, rng):
    gh, gw = F.shape
    Gn = G / np.percentile(G, 95)
    cell = sep_min / 2.5
    occ = np.zeros((int(H / cell) + 2, int(W / cell) + 2), np.int32)
    discos = {}

    def idx(x, y):
        return min(max(int(y * res), 0), gh - 1), min(max(int(x * res), 0), gw - 1)

    def sep_en(x, y):
        return sep_max - (sep_max - sep_min) * min(1.0, Gn[idx(x, y)])

    def libre(x, y, d, propia):
        cx, cy = int(x / cell), int(y / cell); r = int(np.ceil(d / cell))
        if cy - r < 0 or cx - r < 0 or cy + r + 1 > occ.shape[0] or cx + r + 1 > occ.shape[1]:
            return True
        if r not in discos:
            yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; discos[r] = (xx ** 2 + yy ** 2) <= r * r
        hit = occ[cy - r:cy + r + 1, cx - r:cx + r + 1][discos[r]]
        return not np.any((hit != 0) & (hit != propia))

    seeds = np.stack(np.meshgrid(np.arange(1, W - 1, sep_min), np.arange(1, H - 1, sep_min)), -1).reshape(-1, 2)
    rng.shuffle(seeds)
    curvas, paso = [], 0.6
    for sx, sy in seeds:
        if not region[idx(sx, sy)] or not libre(sx, sy, sep_en(sx, sy), -1):
            continue
        lid = len(curvas) + 1
        mitades = []
        for signo in (1, -1):
            x, y, pts, pd = sx, sy, [], None
            for _ in range(3000):
                i = idx(x, y)
                dx, dy = -gy[i], gx[i]; n = np.hypot(dx, dy) + 1e-12; dx, dy = dx / n, dy / n
                if pd is None and signo < 0:
                    dx, dy = -dx, -dy
                if pd is not None and dx * pd[0] + dy * pd[1] < 0:
                    dx, dy = -dx, -dy
                pd = (dx, dy)
                x, y = x + dx * paso, y + dy * paso
                if not (0 < x < W and 0 < y < H) or not region[idx(x, y)] or not libre(x, y, 0.8 * sep_en(x, y), lid):
                    break
                pts.append((x, y))
            mitades.append(pts)
        pts = mitades[1][::-1] + [(sx, sy)] + mitades[0]
        if len(pts) < 8:
            continue
        for x, y in pts:
            occ[int(y / cell), int(x / cell)] = lid
        curvas.append(np.array(pts))
    return curvas


def lineas_curvas(F, G, region, res, sep_min, rng):
    """Curvas de nivel, aclaradas donde se aprietan demasiado (nunca más juntas que sep_min)."""
    from skimage.measure import find_contours
    dlev = sep_min * np.percentile(G[region], 50) if region.any() else 0.01
    niveles = np.arange(dlev / 2, 1, dlev)
    rank = rng.permutation(len(niveles)) / max(1, len(niveles))
    out = []
    for li, lev in enumerate(niveles):
        for c in find_contours(np.where(region, F, np.nan), lev):
            if len(c) < 8 or np.isnan(c).any():
                continue
            g = map_coordinates(G, [c[:, 0], c[:, 1]], order=1)
            keep = rank[li] < np.clip(dlev / g / sep_min, 0, 1)
            e = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0]))
            for s0, s1 in zip(e[::2], e[1::2]):
                if s1 - s0 > 6:
                    out.append(c[s0:s1, ::-1] / res)
    return out


def recorte_aro(xs, ys, W, H, cfg, rng):
    """Aro de borde orgánico con goteos que caen desde su parte baja."""
    cx, cy = W / 2, H * cfg.get("centro_y", 0.42)
    R = min(W, H) * cfg.get("radio", 0.36)
    grosor = R * cfg.get("grosor", 0.38)
    th = np.arctan2(ys - cy, xs - cx); d = np.hypot(xs - cx, ys - cy)
    ond = sum(rng.uniform(0.02, 0.05) * np.cos(k * th + rng.uniform(0, 6.3)) for k in (3, 5, 7))
    r_out = R * (1 + ond); r_in = (R - grosor) * (1 + 0.6 * ond)
    abajo = np.clip(np.sin(th), 0, 1)                       # y crece hacia abajo
    r_out = r_out * (1 + cfg.get("caida", 0.12) * abajo ** 2)   # la mitad baja cede
    m = (d < r_out) & (d > r_in)
    for _ in range(cfg.get("goteos", 4)):                   # goteos: lenguas que se afinan al caer
        ang = rng.uniform(0.15, 0.85) * np.pi
        x0 = cx + R * 0.97 * np.cos(ang); y0 = cy + R * 0.97 * np.sin(ang) * (1 + cfg.get("caida", 0.12))
        L = R * rng.uniform(0.35, cfg.get("largo", 0.9)); w0 = grosor * rng.uniform(0.25, 0.45)
        f = np.clip((ys - y0) / L, 0, 1)
        ancho = w0 * (1 - f) ** 0.8 + w0 * 0.25 * np.exp(-((ys - y0 - L) / (w0 * 0.5)) ** 2)   # gota al final
        m |= (ys > y0 - w0) & (ys < y0 + L + w0 * 0.4) & (np.abs(xs - x0) < ancho)
    from scipy.ndimage import gaussian_filter                 # bordes redondeados, líquidos
    res = (xs.shape[1] - 1) / max(xs[0, -1], 1e-9)
    return gaussian_filter(m.astype(float), cfg.get("suavizado", 3.5) * res) > 0.5


def trama(mask, res, W, H, angulo, paso):
    """Rayado recto recortado a una máscara (para sombras)."""
    d = np.array([np.cos(angulo), np.sin(angulo)]); n = np.array([-d[1], d[0]])
    R = np.hypot(W, H); c = np.array([W / 2, H / 2]); t = np.arange(-R / 2, R / 2, 0.5)
    out = []
    gh, gw = mask.shape
    for off in np.arange(-R / 2, R / 2, paso):
        P = c + n * off + t[:, None] * d
        ok = (P[:, 0] > 0) & (P[:, 0] < W) & (P[:, 1] > 0) & (P[:, 1] < H)
        k = np.zeros(len(P), bool)
        k[ok] = mask[np.clip((P[ok, 1] * res).astype(int), 0, gh - 1), np.clip((P[ok, 0] * res).astype(int), 0, gw - 1)]
        e = np.flatnonzero(np.diff(np.r_[0, k.astype(int), 0]))
        for s0, s1 in zip(e[::2], e[1::2]):
            if s1 - s0 > 3:
                out.append(P[s0:s1])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--salida", default="capas.svg")
    ap.add_argument("--papel", default="A3"); ap.add_argument("--horizontal", action="store_true")
    ap.add_argument("--preset", choices=PRESETS, default="hojas")
    ap.add_argument("--spec", help="JSON con la misma estructura que los presets")
    ap.add_argument("--semilla", type=int, default=0, help="se suma a la semilla de cada capa (variaciones)")
    ap.add_argument("--plumas", help="ignorado (las plumas salen de los mapas); compatibilidad con producir.py")
    ap.add_argument("--grano", type=float, default=0.3)
    ap.add_argument("--margen", type=float, default=18)
    ap.add_argument("--hueco", type=float, default=1.2, help="opaco: aire entre una lámina y lo que tapa (mm)")
    a = ap.parse_args()

    spec = json.load(open(a.spec)) if a.spec else PRESETS[a.preset]
    W, H = plotlib.paper(a.papel, a.horizontal)
    res = 2.0
    shape = (int(H * res), int(W * res))
    ys, xs = np.mgrid[0:shape[0], 0:shape[1]] / res
    marco = (xs > a.margen) & (xs < W - a.margen) & (ys > a.margen) & (ys < H - a.margen)
    rec = spec.get("recorte")
    if rec and rec.get("tipo") == "aro":
        marco &= recorte_aro(xs, ys, W, H, rec, np.random.default_rng(rec.get("semilla", 1) + a.semilla))

    # campos y láminas
    capas = []
    for c in spec["capas"]:
        rng = np.random.default_rng(c["semilla"] + a.semilla)
        F = campo(W, H, res, rng, c.get("escala", 250), c.get("warp", 1.1), np.deg2rad(c.get("giro", 30)))
        gy, gx = np.gradient(F, 1 / res)
        G = np.hypot(gx, gy) + 1e-6
        mask = marco.copy() if c.get("forma") is None else (marco & (F > c["forma"]))
        capas.append(dict(c=c, F=F, gx=gx, gy=gy, G=G, mask=mask))

    opaco = spec.get("superposicion", "opaco") == "opaco"
    hueco_px = max(1, int(a.hueco * res))
    sombra = spec.get("sombra")
    por_pluma = {}
    granof = ruido(shape, 6 * res, np.random.default_rng(99 + a.semilla), octavas=2)
    granof = (granof - granof.mean()) / (granof.std() + 1e-9)

    for i, L in enumerate(capas):
        region = L["mask"].copy()
        delante = np.zeros(shape, bool)
        if opaco:
            for M in capas[i + 1:]:
                delante |= M["mask"]
            region &= ~binary_dilation(delante, iterations=hueco_px)
        zona_sombra = np.zeros(shape, bool)
        if opaco and sombra and delante.any():
            proy = ndshift(delante.astype(float), (sombra["dy"] * res, sombra["dx"] * res), order=0) > 0.5
            zona_sombra = proy & region
        c = L["c"]
        rng = np.random.default_rng(c["semilla"] + a.semilla + 1000)
        pen_list = plumas(",".join(sorted({s[1] for s in c["mapa"] if s[1] != "papel"})))
        grosor = max(p["grosor"] for p in pen_list)
        sep_max = c.get("separacion", 1.0)
        sep_min = max(2.3 * grosor, sep_max * 0.7)
        if c.get("modo", "flujo") == "flujo":
            curvas = lineas_flujo(L["F"], L["gx"], L["gy"], L["G"], region, res, W, H, sep_max, sep_min, rng)
        else:
            curvas = lineas_curvas(L["F"], L["G"], region, res, sep_min, rng)
        ranks = rng.random(len(curvas))
        cov = c.get("cobertura", 0.9)
        nombres = {p["nombre"].lower(): p["nombre"] for p in pen_list}
        n_tr = 0
        for ci, cv in enumerate(curvas):
            iy = np.clip((cv[:, 1] * res).astype(int), 0, shape[0] - 1); ix = np.clip((cv[:, 0] * res).astype(int), 0, shape[1] - 1)
            t = L["F"][iy, ix]
            w = pesos(c["mapa"], t)
            keys = sorted(w)
            cum = np.cumsum([w[k] * cov for k in keys], axis=0)
            r = ranks[ci] + a.grano * 0.12 * granof[iy, ix]
            ink = np.array([None] * len(cv), dtype=object)
            for k in range(len(keys) - 1, -1, -1):
                lo = cum[k - 1] if k else 0
                ink[(r >= lo) & (r < cum[k])] = keys[k]
            if sombra is not None and zona_sombra.any() and sombra.get("modo") != "trama":
                sh = zona_sombra[iy, ix] & (ranks[ci] < sombra.get("cobertura", 0.9))
                ink[sh] = sombra["pluma"]
            cambios = np.flatnonzero(np.r_[True, ink[1:] != ink[:-1], True])
            for s0, s1 in zip(cambios[:-1], cambios[1:]):
                pen = ink[s0]
                if pen is not None and pen != "papel" and s1 - s0 > 4:
                    por_pluma.setdefault(pen, []).append(cv[s0:min(s1 + 1, len(cv))]); n_tr += 1
        if opaco and c.get("forma") is not None:                     # borde de la lámina
            from skimage.measure import find_contours
            borde = binary_erosion(L["mask"], iterations=1) if True else L["mask"]
            principal = keys[0] if curvas else pen_list[0]["nombre"]
            for cc in find_contours((L["mask"] & ~binary_dilation(delante, iterations=hueco_px)).astype(float), 0.5):
                if len(cc) > 30:
                    por_pluma.setdefault(principal, []).append(cc[::2, ::-1] / res)
        if sombra is not None and sombra.get("modo") == "trama" and zona_sombra.any():
            ts = trama(zona_sombra, res, W, H, np.deg2rad(sombra.get("angulo", 45)), sombra.get("paso", 1.0))
            por_pluma.setdefault(sombra["pluma"], []).extend(ts)
            print(f"    sombra rayada: {len(ts)} trazos")
        print(f"  capa {i + 1} ({c.get('modo', 'flujo')}): {len(curvas)} curvas, {n_tr} trazos")

    nombres = list(por_pluma)
    pens = plumas(",".join(nombres))
    orden = sorted(range(len(pens)), key=lambda k: -np.mean([int(pens[k]["color"][j:j + 2], 16) for j in (1, 3, 5)]))
    lay = {pens[k]["nombre"]: por_pluma[nombres[k]] for k in orden}          # claro -> oscuro
    plotlib.write_svg(a.salida, lay, (W, H), colors={pens[k]["nombre"]: pens[k]["color"] for k in orden},
                      widths={pens[k]["nombre"]: pens[k]["grosor"] for k in orden})
    print("Plumas por capa: " + ", ".join(f"{j + 1}={pens[k]['nombre']} {pens[k]['grosor']}" for j, k in enumerate(orden)))
    print(f"Preparar: plotter/preparar.sh {a.salida} {a.papel.lower()} " + ",".join(str(pens[k]['grosor']) for k in orden))


if __name__ == "__main__":
    main()
