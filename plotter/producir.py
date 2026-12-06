"""Produce una obra (o una serie) a partir de una receta JSON: genera, prepara, controla tinta,
renderiza vista previa y escribe la ficha. Es la herramienta que usa el agente.

  python plotter/producir.py plotter/recetas/tela_azul.json                 # una obra
  python plotter/producir.py plotter/recetas/tela_azul.json --semillas 1-6  # serie

Receta:
{
  "nombre": "SURFACES",                 # nombre de la serie
  "generador": "superficies",           # script en plotter/estilos/
  "tecnica": "tela",                    # primer argumento del generador (opcional)
  "papel": "A3",
  "plumas": ["Micron azul", "Micron verde claro"],
  "color_papel": "#fbf8f2",             # solo para la vista previa
  "parametros": {"pliegues": 5, "giro-capas": 2},
  "semilla": 4
}
Salida: obras/<nombre>/<nombre>_<semilla>.svg, _plot.svg, _preview.png, .json (ficha).
"""
import argparse
import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
CAT = json.load(open(os.path.join(RAIZ, "plumas.json")))["plumas"]
RENDER = os.path.join(RAIZ, "..", "herramientas", "render_preview.js")


def pluma(nombre):
    exact = [p for p in CAT if p["nombre"].lower() == nombre.lower()]
    cand = exact or [p for p in CAT if nombre.lower() in p["nombre"].lower()]
    cand.sort(key=lambda p: (abs(p["grosor"] - 0.3), len(p["nombre"])))
    if not cand:
        raise SystemExit(f"Pluma no encontrada: {nombre}")
    return cand[0]


def producir(r, semilla, outdir):
    nombre = r["nombre"].replace(" ", "_")
    base = os.path.join(outdir, f"{nombre}_{semilla:03d}")
    pens = [pluma(n) for n in r["plumas"]]
    cmd = [PY, os.path.join(RAIZ, "estilos", r["generador"] + ".py")]
    if r.get("tecnica"):
        cmd.append(r["tecnica"])
    cmd += ["-o", base + ".svg", "--papel", r.get("papel", "A3"), "--semilla", str(semilla)]
    if pens:
        cmd += ["--plumas", ",".join(p["nombre"] for p in pens)]
    for k, v in r.get("parametros", {}).items():
        if v is True:
            cmd.append(f"--{k}")
        elif v is not False and v is not None:
            cmd += [f"--{k}", str(v)]
    log = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.join(RAIZ, "estilos"))
    if log.returncode:
        print(log.stdout, log.stderr); raise SystemExit("Fallo del generador")
    if not pens:   # el generador decide las plumas (p.ej. capas.py): se leen de su salida
        import re as _re
        linea = [l for l in log.stdout.splitlines() if l.startswith("Plumas por capa")]
        pens = [pluma(_re.sub(r" [0-9.]+$", "", x.split("=", 1)[1])) for x in linea[0].split(": ", 1)[1].split(", ")] if linea else []
    grosores = ",".join(str(p["grosor"]) for p in pens)
    prep = subprocess.run(["bash", os.path.join(RAIZ, "preparar.sh"), base + ".svg", r.get("papel", "A3").lower(), grosores],
                          capture_output=True, text=True)
    ok = prep.returncode == 0
    tinta = [l for l in prep.stdout.splitlines() if "con tinta" in l and "Totals" in l]
    for f in (base + "_plot_densidad.png",):
        if ok and os.path.exists(f):
            os.remove(f)
    if os.path.exists(RENDER):
        subprocess.run(["node", RENDER, base + "_plot.svg", base + "_preview.png", r.get("color_papel", "#fbf8f2")],
                       capture_output=True)
    ficha = {"serie": r["nombre"], "semilla": semilla, "receta": r, "papel": r.get("papel", "A3"),
             "plumas_por_capa": [f"{i + 1}: {p['nombre']} {p['grosor']} mm" for i, p in enumerate(pens)],
             "control_tinta": "OK" if ok else "EXCESO DE TINTA - no plotear", "tinta": tinta,
             "archivo_plot": os.path.basename(base + "_plot.svg")}
    json.dump(ficha, open(base + ".json", "w"), ensure_ascii=False, indent=1)
    print(f"{'✅' if ok else '❌'} {base}_plot.svg  {tinta[0].split(':')[-1].strip() if tinta else ''}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("receta")
    ap.add_argument("--semillas", help="'4' o '1-6' o '1,5,9'")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "..", "obras"))
    a = ap.parse_args()
    r = json.load(open(a.receta))
    s = a.semillas or str(r.get("semilla", 1))
    seeds = list(range(int(s.split("-")[0]), int(s.split("-")[1]) + 1)) if "-" in s else [int(x) for x in s.split(",")]
    outdir = os.path.join(a.salida, r["nombre"].replace(" ", "_"))
    os.makedirs(outdir, exist_ok=True)
    res = [producir(r, sd, outdir) for sd in seeds]
    print(f"{sum(res)}/{len(res)} obras listas para plotear en {os.path.normpath(outdir)}")


if __name__ == "__main__":
    main()
