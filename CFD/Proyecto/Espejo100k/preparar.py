"""Genera una carpeta nueva, sin tocar casos anteriores. Solo Python estándar."""
from pathlib import Path
import hashlib,itertools,json,math,re,shutil,sys
R=Path(__file__).resolve().parent
CASOS='ODGFA'
def grupo(v):return '('+' '.join(map(str,v))+')'
def dominio(escala,largo):
    # Misma discretización en todos los bloques compartidos. Última/primera celda.
    # Tuplas (extremo derecho, divisiones nominales a escala unidad, razón).
    X=[(-.48,22,1/.58),(1.32,26,1),(3,23,.58)]
    Y=[(.4,9,1),(1,7,1.9)]
    Z=[(-.42,6,1/.58),(.42,12,1),(.9,6,.58)]
    start=[-2.1,-.2,-.9]
    if largo:
        X.append((10,30,5));Y.append((2.6,9,2))
        Z.insert(0,(-.9,3,1));start[2]=-1.1;Z.append((2.1,10,2))
    axes=[X,Y,Z]
    xyz=[[s]+[b[0] for b in a] for s,a in zip(start,axes)]
    vertices=list(itertools.product(*xyz));blocks=[];nc=0
    faces={k:[] for k in ('entrada','salida','lateralProximo','lateralLejano','inferior','superior')}
    for ijk in itertools.product(*(range(len(a)) for a in axes)):
        spec=[a[j] for a,j in zip(axes,ijk)]
        nn=[max(1,math.floor(e[1]*escala+.5)) for e in spec];nc+=math.prod(nn)
        ids=[vertices.index(tuple(a[q+d] for a,q,d in zip(xyz,ijk,v))) for v in
             [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
        blocks.append('hex '+grupo(ids)+' '+grupo(nn)+' simpleGrading '+grupo(e[2] for e in spec))
        for k,(name,seq) in enumerate(zip(faces,[(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2),(0,3,2,1),(4,5,6,7)])):
            d=k//2
            if ijk[d]==(len(axes[d])-1 if k%2 else 0):faces[name].append(grupo(ids[i] for i in seq))
    s='FoamFile {version 2.0; format ascii; class dictionary; object blockMeshDict;}\nscale 1;\n'
    s+='vertices\n(\n'+'\n'.join(map(grupo,vertices))+'\n);\nblocks\n(\n'+'\n'.join(blocks)+'\n);\nedges ();\nboundary\n(\n'
    for name,ff in faces.items():
        typ='wall' if name=='lateralProximo' else 'patch'
        s+=name+' { type '+typ+'; faces '+grupo(ff)+'; }\n'
    return s+');\nmergePatchPairs ();\n',nc

def crear(tag,c):
    if tag not in list(CASOS):raise SystemExit('Elegir O, D, G, F o A')
    c.mkdir(parents=True,exist_ok=False)
    (c/'logs').mkdir();(c/'0').mkdir();(c/'constant/triSurface').mkdir(parents=True)
    (c/'espejo.foam').touch()
    base=R/'base'
    for name in ['U','p','k','omega','nut']:shutil.copy2(base/'0'/name,c/'0'/name)
    for name in ['transportProperties','turbulenceProperties']:shutil.copy2(base/'constant'/name,c/'constant'/name)
    geo='A' if tag=='A' else 'O'
    stl=R/'geo/A.stl' if geo=='A' else base/'constant/triSurface/espejo.stl'
    shutil.copy2(stl,c/'constant/triSurface/espejo.stl')
    shutil.copytree(base/'system',c/'system')
    f=c/'system/controlDict';f.write_text(f.read_text().replace('writeCompression on;','writeCompression off;'))
    s,n=dominio({'G':.79,'F':1.26}.get(tag,1.),tag=='D')
    (c/'system/blockMeshDict').write_text(s)
    meta=dict(caso=tag,geometria=geo,dominio='amplio' if tag=='D' else 'compacto',malla={'G':'gruesa','F':'fina'}.get(tag,'media'),celdas_fondo=n,maxCo=.5,fin_s=.30,promedios_desde_s=.20,procesos=8)
    (c/'caso.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':crear(sys.argv[1],Path(sys.argv[2]))
