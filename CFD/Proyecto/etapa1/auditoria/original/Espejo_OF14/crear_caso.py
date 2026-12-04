#!/usr/bin/env python3
"""Crea una prueba del espejo sin copiar tiempos de solucion ni resultados previos."""
import argparse
import math
import re
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent / "base"
PASOS = {"gruesa": 0.120, "media": 0.080, "fina": 0.056}
FRONTERAS = ("entrada", "salida", "lateralProximo", "lateralLejano", "inferior", "superior")
SISTEMA = ("blockMeshDict", "surfaceFeaturesDict", "snappyHexMeshDict", "meshQualityDict",
           "fvSchemes", "fvSolution", "controlDict", "functions", "promedioEjemplo",
           "decomposeParDict")
INICIALES = ("U", "p", "k", "omega", "nut")

def n_celdas(longitud, paso):
    return max(1, math.ceil(longitud / paso - 1e-10))

def bloque_de_fondo(malla, lateral):
    """La region y >= -0.20 siempre conserva los mismos vertices y subdivisiones."""
    paso = PASOS[malla]
    ys = [-0.20, 2.60]
    if lateral > 0.100000001:
        ys.insert(0, -0.10 - lateral)
    nx = n_celdas(12.10, paso)
    nz = n_celdas(3.20, paso)
    bloques = []
    caras = {nombre: [] for nombre in FRONTERAS}
    vertices = [(x, y, z) for y in ys
                for x, z in [(-2.10, -1.10), (10.0, -1.10), (10.0, 2.10), (-2.10, 2.10)]]
    for i in range(len(ys) - 1):
        a, b, c, d = range(4 * i, 4 * i + 4)
        e, f, g, h = range(4 * i + 4, 4 * i + 8)
        ny = n_celdas(ys[i + 1] - ys[i], paso)
        bloques.append(((a,b,f,e,d,c,g,h), (nx,ny,nz)))
        caras["entrada"].append((a,d,h,e))
        caras["salida"].append((b,f,g,c))
        caras["inferior"].append((a,e,f,b))
        caras["superior"].append((d,c,g,h))
        if i == 0:
            caras["lateralProximo"].append((a,b,c,d))
        if i == len(ys) - 2:
            caras["lateralLejano"].append((e,h,g,f))

    def grupo(numeros):
        return "(" + " ".join(f"{v:.10g}" for v in numeros) + ")"

    lines = ["FoamFile", "{", "    version 2.0;", "    format ascii;", "    class dictionary;",
             '    location "system";', "    object blockMeshDict;", "}", "",
             f"// Malla {malla}. Distancia nominal al lateral proximo: {lateral:g} m.",
             "scale 1;", "", "vertices", "("]
    lines.extend("    " + grupo(v) for v in vertices)
    lines.extend([");", "", "blocks", "("])
    lines.extend(f"    hex {grupo(v)} {grupo(n)} simpleGrading (1 1 1)" for v,n in bloques)
    lines.extend([");", "", "edges ();", "", "boundary", "("])
    for nombre, lista in caras.items():
        lines.extend([f"    {nombre}", "    {", "        type patch;", "        faces", "        ("])
        lines.extend("            " + grupo(cara) for cara in lista)
        lines.extend(["        );", "    }"])
    lines.extend([");", "", "mergePatchPairs ();", ""])
    return "\n".join(lines)

def poner(diccionario, clave, valor):
    texto, n = re.subn(r"(?m)^([ \t]*" + re.escape(clave) + r"[ \t]+)[^;\n]+;",
                       lambda m: m[1] + str(valor) + ";", diccionario)
    if n != 1:
        raise ValueError(f"Se esperaba una entrada {clave} en controlDict")
    return texto

def positivo(valor):
    v = float(valor)
    if not math.isfinite(v) or v <= 0:
        raise argparse.ArgumentTypeError("se requiere un valor positivo y finito")
    return v

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destino", type=Path, help="carpeta nueva de la prueba")
    p.add_argument("--malla", choices=PASOS, help="por defecto, media")
    p.add_argument("--lateral", type=positivo, help="distancia desde el espejo, en m (base 0.10)")
    p.add_argument("--dt", type=positivo, help="fija deltaT, en s, y desactiva el ajuste por Courant")
    p.add_argument("--fin", type=positivo, default=0.02, help="tiempo final, en s (por defecto 0.02)")
    p.add_argument("--misma-malla", type=Path, metavar="CASO", help="copia la polyMesh ya construida de CASO")
    args = p.parse_args()
    if args.misma_malla and (args.malla or args.lateral is not None):
        p.error("--misma-malla conserva el dominio y la malla de origen")
    if args.lateral is not None and args.lateral < 0.10:
        p.error("la extension lateral de esta familia parte en 0.10 m")
    if args.dt and args.dt > args.fin:
        p.error("--dt debe ser menor o igual a --fin")
    origen = args.misma_malla.resolve() if args.misma_malla else BASE
    if args.misma_malla:
        for archivo in ("constant/polyMesh/boundary", "logs/malla_lista", "logs/checkMesh.log"):
            if not (origen / archivo).is_file():
                p.error(f"Falta {archivo} en {origen}. Ejecuta bash Allmesh en ese caso primero.")
    destino = args.destino.resolve()
    if origen == destino or origen in destino.parents or destino in origen.parents:
        p.error("crea el caso nuevo fuera del directorio de origen")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.mkdir(exist_ok=False)
    try:
        for carpeta in ("0", "constant/geometry", "system"):
            (destino / carpeta).mkdir(parents=True)
        for ruta in ([Path("0") / item for item in INICIALES]
                     + [Path("system") / item for item in SISTEMA]
                     + [Path(s) for s in ("Allmesh", "Allrun", "espejo.foam", "constant/physicalProperties",
                                          "constant/momentumTransport", "constant/geometry/espejo.stl")]):
            shutil.copy2(origen / ruta, destino / ruta)
        if args.misma_malla:
            shutil.copytree(origen / "constant/polyMesh", destino / "constant/polyMesh")
            (destino / "logs").mkdir()
            for nombre in ("checkMesh.log", "malla_lista", "snappyHexMesh.log", "blockMesh.log", "surfaceCheck.log", "surfaceFeatures.log"):
                if (origen / "logs" / nombre).is_file():
                    shutil.copy2(origen / "logs" / nombre, destino / "logs" / nombre)
        else:
            (destino / "system/blockMeshDict").write_text(bloque_de_fondo(args.malla or "media", args.lateral or 0.10))
        ruta = destino / "system/controlDict"
        texto = poner(ruta.read_text(), "endTime", f"{args.fin:.12g}")
        if args.dt:
            for clave, valor in [("adjustTimeStep","no"), ("deltaT",f"{args.dt:.12g}"),
                                 ("maxDeltaT",f"{args.dt:.12g}"), ("writeControl","runTime")]:
                texto = poner(texto, clave, valor)
        ruta.write_text(texto)
    except BaseException:
        shutil.rmtree(destino)
        raise
    print(f"Caso preparado en {destino}")
    print("Ejecuta bash Allrun." if args.misma_malla else "Ejecuta bash Allmesh y luego bash Allrun.")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"No se pudo crear el caso: {exc}")
