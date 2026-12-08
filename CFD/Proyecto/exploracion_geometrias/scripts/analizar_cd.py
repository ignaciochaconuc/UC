#!/usr/bin/env python3
"""Exporta Cd(t) y compara ventanas fisicas de una o varias pruebas de OpenFOAM."""
import argparse
import csv
import math
import sys
from bisect import bisect_left, bisect_right
from pathlib import Path

def leer_archivo(archivo):
    columnas, datos = None, {}
    with archivo.open() as f:
        for numero, linea in enumerate(f, 1):
            linea = linea.strip()
            if not linea:
                continue
            if linea.startswith("#"):
                encabezado = linea.lstrip("# ").split()
                if encabezado[:1] == ["Time"] and "Cd" in encabezado:
                    columnas = encabezado.index("Time"), encabezado.index("Cd")
                continue
            if columnas is None:
                raise ValueError(f"{archivo}:{numero}: no aparece un encabezado Time ... Cd.")
            trozos = linea.split()
            try:
                t, cd = (float(trozos[i]) for i in columnas)
            except (ValueError, IndexError) as err:
                raise ValueError(f"{archivo}:{numero}: fila incompleta o no numerica.") from err
            if not math.isfinite(t) or not math.isfinite(cd):
                raise ValueError(f"{archivo}:{numero}: tiempo o Cd no finito.")
            datos[t] = cd
    return datos

def leer_caso(caso):
    ruta = caso / "postProcessing/arrastre"
    segmentos = sorted(((float(f.parent.name), f) for f in ruta.glob("*/forceCoeffs.dat")),
                       key=lambda item: item[0])
    datos = {}
    for reinicio, archivo in segmentos:
        nuevos = leer_archivo(archivo)
        if nuevos:
            # Descarta la rama antigua posterior al instante desde el cual se reanudo.
            datos = {t: cd for t, cd in datos.items() if t <= reinicio}
            datos.update(nuevos)
    if len(datos) < 2:
        raise ValueError(f"{caso}: faltan datos en {ruta}/<tiempo>/forceCoeffs.dat.")
    return sorted(datos.items())

def recortar(serie, tiempos, inicio, fin):
    if not (tiempos[0] <= inicio < fin <= tiempos[-1]):
        raise ValueError(f"Ventana fuera de la serie [{tiempos[0]:g}, {tiempos[-1]:g}] s.")
    def valor(t):
        j = bisect_left(tiempos, t)
        if tiempos[j] == t:
            return serie[j][1]
        t0, y0 = serie[j - 1]
        t1, y1 = serie[j]
        return y0 + (y1 - y0) * (t - t0) / (t1 - t0)
    return [(inicio, valor(inicio)), *serie[bisect_right(tiempos, inicio):bisect_left(tiempos, fin)],
            (fin, valor(fin))]

def media(serie):
    duracion = serie[-1][0] - serie[0][0]
    return math.fsum((b - a) * (x + y) * 0.5 for (a,x),(b,y) in zip(serie, serie[1:])) / duracion

def resumen(serie, desde, hasta):
    tiempos = [t for t, _ in serie]
    trozo = recortar(serie, tiempos, desde, hasta)
    m = media(trozo)
    # Integral exacta del cuadrado de la fluctuacion interpolada linealmente.
    integral = math.fsum((t1-t0)*((x-m)**2+(x-m)*(y-m)+(y-m)**2)/3
                         for (t0,x),(t1,y) in zip(trozo,trozo[1:]))
    mitad = (desde + hasta) / 2
    return (m, math.sqrt(max(0.0,integral)/(hasta-desde)),
            media(recortar(serie, tiempos, desde, mitad)), media(recortar(serie, tiempos, mitad, hasta)))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("casos", nargs="+", type=Path)
    p.add_argument("--desde", type=float, help="inicio de la ventana estadistica, en s")
    p.add_argument("--hasta", type=float, help="fin comun de la ventana, en s")
    p.add_argument("--grafico", action="store_true", help="guarda Cd_t.png en cada caso; requiere matplotlib")
    args = p.parse_args()
    if args.hasta is not None and args.desde is None:
        p.error("indica --desde junto con --hasta")
    casos = [(c, leer_caso(c)) for c in args.casos]
    fin = args.hasta if args.hasta is not None else min(s[-1][0] for _,s in casos)
    resumenes = []
    if args.desde is not None:
        for caso, serie in casos:
            try:
                resumenes.append(resumen(serie, args.desde, fin))
            except ValueError as err:
                raise ValueError(f"{caso}: {err}") from err
    for caso, serie in casos:
        with (caso / "Cd_t.csv").open("w", newline="") as f:
            escritor = csv.writer(f)
            escritor.writerow(["tiempo_s", "Cd"])
            escritor.writerows(serie)
        print(f"{caso}/Cd_t.csv  ({len(serie)} muestras, {serie[0][0]:g} a {serie[-1][0]:g} s)")
    if args.grafico:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError as err:
            raise ValueError("Los CSV estan listos. Para generar PNG se requiere matplotlib.") from err
        for i,(caso, serie) in enumerate(casos):
            fig, ax = plt.subplots(figsize=(8, 3.8), constrained_layout=True)
            t, cd = zip(*serie)
            ax.plot(t, cd, color="#176787", lw=1.1, label="Espejo original")
            if resumenes:
                ax.axvspan(args.desde, fin, color="#e3b85e", alpha=0.22, label="Ventana de promedio")
                ax.hlines(resumenes[i][0], args.desde, fin, color="#8a4d16", label="Media temporal")
                ax.legend(frameon=False)
            ax.set(xlabel="Tiempo [s]", ylabel="Coeficiente de arrastre, $C_D$")
            ax.grid(alpha=0.22)
            fig.savefig(caso / "Cd_t.png", dpi=180)
            plt.close(fig)
    if resumenes:
        print(f"Ventana comun: {args.desde:g} a {fin:g} s")
        print("Caso | Cd medio | desviacion temporal | media 1a mitad | media 2a mitad | cambio vs. 1er caso")
        referencia = resumenes[0][0]
        for (caso,_),(m,sigma,m1,m2) in zip(casos, resumenes):
            diferencia = f"{100*(m-referencia)/referencia:+.3f}%" if referencia else "n/d"
            print(f"{caso} | {m:.7g} | {sigma:.5g} | {m1:.7g} | {m2:.7g} | {diferencia}")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
