"""Generador de bloques preservado del paquete original; sin ejecución CFD."""
import math
PASOS={}
FRONTERAS=("entrada","salida","lateralProximo","lateralLejano","inferior","superior")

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
