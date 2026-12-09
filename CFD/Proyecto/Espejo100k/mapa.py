"""Transfiere la información de capas después del corte interno de la estela."""
import re,shutil
from pathlib import Path as P
pm=P('constant/polyMesh')
def valores(f):
    s=f.read_text()
    m=re.search(r'\n\s*(\d+)\s*\(',s)
    return int(m[1]),s[m.end():s.rindex(')')]
def borde(p):
    i=int(re.search(r'startFace\s+(\d+)',(p/'boundary').read_text())[1])
    return re.findall(r'\d+\s*\(([^()]+)\)',valores(p/'faces')[1])[i:]
prev=P('intermedio')
if borde(prev)!=borde(pm):raise SystemExit('Cambió la numeración de las caras exteriores. Revisar los campos de capas.')
n,raw=valores(P('0/polyMesh/cellMap'));idx=list(map(int,raw.split()))
if len(idx)!=n:raise SystemExit('Mapa incompleto')
for name in ('nSurfaceLayers','thickness','thicknessFraction'):
    f=P('0')/name;s=f.read_text()
    if re.search(r'internalField\s+uniform\s',s):continue
    m=re.search(r'(internalField\s+nonuniform\s+List<scalar>\s+)(\d+)\s*\((.*?)\)\s*;',s,re.S)
    if not m:raise SystemExit('Formato inesperado en '+name)
    old=m[3].split()
    if len(old)!=int(m[2]) or min(idx)<0 or max(idx)>=len(old):raise SystemExit('Mapa inconsistente')
    f.write_text(s[:m.start()]+m[1]+str(n)+'\n(\n'+'\n'.join(old[i] for i in idx)+'\n);'+s[m.end():])
# Los niveles de snappy y sus conjuntos pertenecen a la topología anterior.
for f in ('cellLevel','pointLevel','level0Edge','surfaceIndex','sets'):
    if (pm/f).exists():shutil.move(str(pm/f),str(prev/f))
for f in ['C','Cx','Cy','Cz','polyMesh']:
    if (P('0')/f).exists():shutil.move('0/'+f,str(prev/f))
print('Se transfirieron los campos de capas a',n,'celdas. Se conservó la numeración exterior.')
