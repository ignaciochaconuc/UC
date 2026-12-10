"""Reproduce las tablas y la figura a partir de ambos resúmenes originales.

Python 3.9 o superior. Usar --figura para dibujar con Matplotlib.
Los archivos comprimidos se leen en memoria sin extraer rutas al disco.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parent
AREA = 0.03140331153
Q = 0.5 * 1.184 * 41.67**2
START, END = 0.20, 0.30
ORDER = ["G_969203", "O_969200", "F_969204", "D_969201", "T_969205",
         "B_969277", "B_969274", "B_969275"]


def require(ok, context):
    if not ok:
        raise ValueError(context)


def near(a, b, context):
    require(math.isclose(float(a), float(b), rel_tol=1e-8, abs_tol=1e-11), context)


def archive(job):
    path = ROOT / f"resumen-{job}.tar.gz"
    hashes = {name: digest for digest, name in
              (line.split() for line in (ROOT / "SHA256SUMS").read_text().splitlines())}
    require(hashlib.sha256(path.read_bytes()).hexdigest() == hashes[path.name], path)
    with tarfile.open(path) as tar:
        return {m.name: tar.extractfile(m).read().decode() for m in tar if m.isfile()}


def csv_rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def write(name, rows):
    with (ROOT / name).open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def mean(series, lo, hi):
    # Integración trapezoidal con interpolación en los extremos del intervalo.
    require(series[0][0] <= lo < hi <= series[-1][0], "Falta cobertura temporal")
    terms = []
    for (x, y), (u, v) in zip(series, series[1:]):
        require(0 < u - x <= 5.01e-5 and math.isfinite(y + v), "Serie interrumpida")
        left, right = max(x, lo), min(u, hi)
        if left >= right:
            continue
        slope = (v - y) / (u - x)
        terms.append((right - left) * (y + slope * ((left + right) / 2 - x)))
    return math.fsum(terms) / (hi - lo)


def process():
    first, last = archive(969273), archive(969310)
    for name, val in first.items():
        if name.startswith("casos/"):
            require(last[name] == val, "Diferencia entre resúmenes en " + name)
    require("CANCELLED" in last["uc-969276.log"], "Revisar la corrida interrumpida")
    summary = {r["carpeta"]: r for r in csv_rows(last["comparacion_0.2_0.3.csv"])}
    require(set(summary) == set(ORDER), "Cambió el conjunto de casos")
    runs, pairs = {}, []
    for name in ORDER:
        folder = f"casos/{name}/"
        job = name.split("_")[1]
        require("\nFIN " in last[f"uc-{job}.log"], "Sin cierre " + name)
        meta = json.loads(last[folder + "caso.json"])
        r = summary[name]
        near(r["desde"], START, name)
        near(r["hasta"], END, name)
        series = [(float(z["t_s"]), float(z["Cd"]))
                  for z in csv_rows(last[folder + "analisis/Cd.csv"])]
        near(series[-1][0], END, name)
        cd = mean(series, START, END)
        near(cd, r["Cd"], name)
        for key, a, b in [("Cd_1", START, .25), ("Cd_2", .25, END)]:
            near(mean(series, a, b), r[key], name)
        area = meta.get("area_propia_m2", AREA)
        fx = float(r["Fx_N"])
        near(fx, Q * AREA * cd, name)
        near(fx, float(r["Fx_presion_N"]) + float(r["Fx_viscosa_N"]), name)
        geom = last[folder + "logs/ampliada.log"]
        wall = last[folder + f"logs/pared-{job}.txt"]
        patches = {s.split()[0]: s.split() for s in wall.splitlines()
                   if re.match(r"^(espejo|lateralProximo|plana)\s+\d", s)}
        def count(term):
            m = re.search(term + r".*number of cells:\s*(\d+)", geom)
            return int(m[1]) if m else 0
        runs[name] = dict(caso=name, referencia=meta.get("referencia", ""), **{
            k: r[k] for k in ("geometria", "malla", "dominio", "maxCo", "celdas", "desde", "hasta")
        }, area_frontal_m2=area, Cd_comun=cd, Cd_propio=cd * AREA / area,
            Fx_N=fx, presion_pct=100 * float(r["Fx_presion_N"]) / fx,
            Cd_comun_015_030=mean(series, .15, END), **{
                k: r[k] for k in ("Fx_presion_N", "Fx_viscosa_N", "sigma_temporal", "Cd_1", "Cd_2",
                                   "deriva_pct", "desbalance_max_pct", "Co_max", "dt_min_s", "dt_max_s",
                                   "residuo_p_final_max", "continuidad_global_final_abs_max",
                                   "avisos_bounding", "ampliado")
            }, concavas=count("Concave cells"), determinante_bajo=count("Cells with small determinant"),
            yplus_mediana_espejo=patches["espejo"][3], yplus_mediana_plana=patches["plana"][3],
            yplus_mediana_lateral=patches["lateralProximo"][3],
            area_espejo_yplus_5_a_30_pct=patches["espejo"][7].strip("%"),
            area_espejo_tres_capas_pct=re.search(r"espejo área .*con tres ([\d.]+)%", wall)[1])
        if meta["geometria"] != "B":
            continue
        b = runs[name]
        o = runs[b["referencia"]]
        require(all(o[k] == b[k] for k in ("malla", "dominio", "maxCo")), "Par incompatible")
        saved = o["Fx_N"] - b["Fx_N"]
        pressure = float(o["Fx_presion_N"]) - float(b["Fx_presion_N"])
        row = dict(malla=b["malla"], original=o["caso"], modificado=name,
                   celdas_O=o["celdas"], celdas_B=b["celdas"], Fx_O_N=o["Fx_N"], Fx_B_N=b["Fx_N"],
                   ahorro_N=saved, reduccion_Fx_pct=100 * saved / o["Fx_N"],
                   Cd_O=o["Cd_propio"], Cd_B_comun=b["Cd_comun"], Cd_B_propio=b["Cd_propio"],
                   reduccion_Cd_propio_pct=100 * (1 - b["Cd_propio"] / o["Cd_propio"]),
                   ahorro_presion_N=pressure, ahorro_viscoso_N=saved - pressure,
                   presion_en_ahorro_pct=100 * pressure / saved,
                   reduccion_Fx_015_030_pct=100 * (1 - b["Cd_comun_015_030"] / o["Cd_comun_015_030"]))
        check = csv_rows(last[folder + "analisis/diseno_0.2_0.3.csv"])
        require([v["carpeta"] for v in check] == [o["caso"], name], "Referencia incorrecta")
        near(row["reduccion_Fx_pct"], check[1]["reduccion_Fx_N_pct"], name)
        near(row["reduccion_Cd_propio_pct"], check[1]["reduccion_Cd_area_propia_pct"], name)
        pairs.append(row)
    write("casos.csv", list(runs.values()))
    write("comparacion_por_malla.csv", pairs)
    return pairs


def figure(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.size": 10, "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.spines.left": False,
                         "axes.edgecolor": "#9aa4ac", "text.color": "#142735",
                         "xtick.color": "#253440", "ytick.color": "#253440"})
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.65))
    fig.subplots_adjust(left=.062, right=.985, bottom=.14, top=.77, wspace=.23)
    for ax, title, keys, bounds, digs in [
        (axes[0], "(a)   Fuerza de arrastre media (N)", ("Fx_O_N", "Fx_B_N"), (6.0, 14.5), 2),
        (axes[1], r"(b)   $C_D$ medio con área frontal propia", ("Cd_O", "Cd_B_propio"), (.355, .417), 4)
    ]:
        ax.set_title(title, loc="left", fontsize=11, pad=10)
        ax.set_ylim(*bounds)
        ax.set_xlim(-.4, 2.4)
        ax.set_xticks(range(3), [r["malla"].capitalize() for r in rows])
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e0e5e9", lw=.7)
        ax.tick_params(length=0, pad=5)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: ("%g" % x).replace(".", ",")))
        for i, (key, label, color, marker, ls) in enumerate(zip(keys, ["Original (O)", "Modificado (B)"],
                ["#164b76", "#af430e"], ["o", "s"], ["-", "--"])):
            vals = [r[key] for r in rows]
            ax.plot(range(3), vals, ls=ls, color=color, marker=marker, lw=1.7, ms=6, label=label)
            for x, y in enumerate(vals):
                ax.annotate(f"{y:.{digs}f}".replace(".", ","), (x,y), xytext=(0,8 if not i else -9),
                            textcoords="offset points", ha="center", va="bottom" if not i else "top",
                            fontsize=9, color=color, bbox=dict(facecolor="white", edgecolor="none",pad=.6))
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    fig.savefig(ROOT / "comparacion.pdf", metadata={"CreationDate": None})
    fig.savefig(ROOT / "comparacion.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figura", action="store_true")
    args = parser.parse_args()
    rows = process()
    if args.figura:
        figure(rows)
    for p in rows:
        print("{malla} | reducción de fuerza {reduccion_Fx_pct:.3f} % | reducción de Cd propio {reduccion_Cd_propio_pct:.3f} %".format(**p))
