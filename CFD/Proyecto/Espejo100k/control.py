"""Controles previos. Los defectos de calidad conocidos quedan visibles."""
import re
from pathlib import Path as P
s=P('logs/ampliada.log').read_text()
if 'Mesh OK' not in s:
    fail=re.search(r'Failed (\d+) mesh checks?',s)
    errors=[x for x in s.splitlines() if '***' in x]
    if not fail or len(errors)!=int(fail[1]) or any(not ('Cells with small determinant' in x or 'Concave cells' in x) for x in errors):
        raise SystemExit('Hay fallos adicionales. Revisar logs/ampliada.log.')
    print('ADVERTENCIA. Consultar el detalle anterior del control ampliado. Resultado provisional. Localizar los conjuntos y revisar sensibilidad.')
m=re.search(r'Min volume\s*=\s*([0-9.eE+-]+)',s)
if not m or not float(m[1].rstrip('.'))>0 or not re.search(r'Number of regions:\s*1\s',s):raise SystemExit('Revisar volumen mínimo o regiones.')
b=P('constant/polyMesh/boundary').read_text()
for wall in ('lateralProximo','espejo'):
    m=re.search(r'(?m)^\s*'+wall+r'\s*\{([^}]+)\}',b)
    if not m or not re.search(r'type\s+wall\s*;',m[1]) or int(re.search(r'nFaces\s+(\d+)',m[1])[1])<=0:raise SystemExit('Revisar pared '+wall)
if not P('0/nSurfaceLayers').is_file():raise SystemExit('Falta nSurfaceLayers. Inspeccionar extrusión.')
