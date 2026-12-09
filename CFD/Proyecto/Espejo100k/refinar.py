"""Refina en x el núcleo de la estela, alrededor del cierre de la recirculación."""
import re,sys,math
from pathlib import Path
p=Path('constant/polyMesh')
def data(f):
    s=f.read_text()
    return re.split(r'\n\s*\d+\s*\(',s,maxsplit=1)[1].split('\n)')[0]
pts=[tuple(map(float,x.split())) for x in re.findall(r'\((.*?)\)',data(Path('0/C')))]
n=int(sys.argv[1])-len(pts) if sys.argv[1]!="region" else None
if n is not None and n<=0:raise SystemExit('La malla de entrada ya alcanza o supera el objetivo.')
def score(v):
    x,y,z=v
    return ((x-.265)/.130)**2+(y/.080)**2+(z/.080)**2
candidates=[(round(score(v),7),i) for i,v in enumerate(pts) if .11<v[0]<.47 and abs(v[1])<.13 and abs(v[2])<.13]
if n is None:n=sum(d<=2.9085257 for d,i in candidates)
selected=sorted(candidates)[:n]
if len(selected)!=n:raise SystemExit('Faltan celdas candidatas en la estela.')
print('Celdas iniciales',len(pts),'seleccionadas',n,'distancia elíptica máxima',selected[-1][0])
for k in range(3):
    a=[pts[i][k] for _,i in selected];print('xyz'[k],min(a),max(a))
(p/'sets').mkdir(exist_ok=True)
(p/'sets/nucleo').write_text('FoamFile { version 2.0; format ascii; class cellSet; location "constant/polyMesh/sets"; object nucleo; }\n%d\n(\n'%n+'\n'.join(str(i) for _,i in selected)+'\n)\n')
