#!/bin/bash
#SBATCH --job-name=espejo-malla
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=malla-%j.log

# Desde ~/Espejo_UC, enviar con sbatch piloto02.slurm
# Solo genera y mide una malla. Para repetir, pasar otro nombre nuevo como argumento.
cd "${SLURM_SUBMIT_DIR:?Enviar con sbatch desde Espejo_UC}" || exit 1
of=/usr/lib/openfoam/openfoam2412/etc/bashrc
[[ -r "$of" ]] || { echo "Falta $of en $(hostname)"; exit 1; }
source "$of"
set -eo pipefail
[[ "${WM_PROJECT_VERSION#v}" == 2412 ]] || { echo "Se requiere OpenCFD v2412"; exit 1; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
nombre=${1:-piloto02}
id=${SLURM_JOB_ID:?}
[[ "$nombre" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ && "$nombre" != piloto && $# -le 1 ]] || exit 2
c="$PWD/casos/$nombre"
[[ ! -e "$c" && ! -L "$c" ]] || { echo "Ya existe $c. Se conservó intacto. Para repetir usa otro nombre nuevo."; exit 2; }
[[ -f crear.py && -f ejecutar_2412.sh && -d modelo ]] || { echo 'Enviar desde Espejo_UC con crear.py, modelo y ejecutar_2412.sh'; exit 2; }
echo "Malla $nombre | trabajo $id | $(hostname) | $(date)"
trap 'echo "Prueba interrumpida. Revisa las últimas líneas de malla-$id.log y los registros de $c/logs."' ERR
python3 crear.py "$nombre"
python3 - "$c" <<'PY'
from pathlib import Path
import json,re,sys
from crear import signature
c=Path(sys.argv[1])
prev=signature(c)
# Verificar las entradas originales del mallado recibido (trabajo 968152).
if prev!='ee2bb15a39d59236b32b203d66c24501a7c600547840cd168e6c6f128a4d4e2e':
    raise SystemExit('La plantilla de malla difiere de la del piloto 968152. Revisar las entradas del caso nuevo.')
u=(c/'0/U').read_text()
for name in ('lateralProximo','"espejo.*"'):
    if not re.search(re.escape(name)+r'\s*\{\s*type\s+noSlip\s*;',u):
        raise SystemExit('Revisar noSlip en '+name)
changes=[
    ('level (5 5);','level (6 6);'),
    ('levels ((0.018 5) (0.055 4))','levels ((0.0035 6) (0.018 5) (0.055 4))'),
    ('    pasoLateral { type searchableBox;',
     '    franjaPared { type searchableBox; min (-2.11 -0.21 -1.11); max (10.01 -0.11 2.11); }\n    pasoLateral { type searchableBox;'),
    ('        pasoLateral { mode inside;',
     '        franjaPared { mode inside; levels ((1E15 1)); }\n        pasoLateral { mode inside;'),
    ('nSurfaceLayers 16;', 'nSurfaceLayers 13;'),
    ('expansionRatio 1.30;', 'expansionRatio 1.26;')
]
for f in ('snappyHexMeshDict','snappyCapas'):
    path=c/'system'/f
    s=path.read_text()
    for a,b in changes:
        if s.count(a)!=1: raise SystemExit('Revisar '+a+' en '+f)
        s=s.replace(a,b)
    path.write_text(s)
meta=c/'caso.json'
obj=json.loads(meta.read_text())
obj.update(firma_entradas_malla=signature(c),firma_base=prev,
    variante='Prueba 02. Espejo a nivel 6, 13 capas de 16 micras iniciales y razón 1.26. Franja lateral a nivel mínimo 1.',
    openfoam='OpenCFD v2412',cambios_malla=changes)
meta.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print(obj['variante'])
print('La pared próxima y el espejo conservan noSlip. Se mantienen los límites de calidad.')
PY
cat > "$c/medir_capas.py" <<'MEDICION'
"""Medición sobre la malla ASCII del espejo original. Solo biblioteca estándar."""
import array, collections, json, math, re, sys
from pathlib import Path
base = Path(sys.argv[1])
pm = base/'constant/polyMesh'
def data(name):
    b=(pm/name).read_bytes()
    if not re.search(rb'format\s+ascii;',b[:1800]): raise ValueError('Se requiere ASCII en '+name)
    m=re.search(rb'\n\s*(\d+)\s*\(',b)
    return int(m[1]),b[m.end():b.rindex(b')')]
def integers(name):
    n,b=data(name)
    v=array.array('i',map(int,b.split()))
    if len(v)!=n: raise ValueError(name)
    return v
def cellset(name):
    return set(integers('sets/'+name)) if (pm/'sets'/name).exists() else set()
def scalar(s,n):
    u=re.search(r'\bvalue\s+uniform\s+([^;]+);',s)
    if u:return [float(u[1])]*n
    m=re.search(r'\bvalue\s+nonuniform\s+(?:List<scalar>\s+)?(\d+)\s*\((.*?)\)\s*;',s,re.S)
    v=list(map(float,m[2].split()))
    if len(v)!=n or int(m[1])!=n:raise ValueError('Tamaño de campo de pared')
    return v
o=integers('owner')
nn=integers('neighbour')
det,conc,added=map(cellset,('underdeterminedCells','concaveCells','addedCells'))
field=(base/'0/nSurfaceLayers').read_text().split('boundaryField',1)[1]
walls={}
for name,body in re.findall(r'(?m)^\s*(espejo|lateralProximo)\s*\{([^{}]*)\}',(pm/'boundary').read_text()):
    n=int(re.search(r'nFaces\s+(\d+)',body)[1])
    f=int(re.search(r'startFace\s+(\d+)',body)[1])
    m=re.search(r'(?m)^\s*"?'+name+r'"?\s*\{([^{}]*)\}',field)
    for j,v in enumerate(scalar(m[1],n)):
        if v<0 or not v.is_integer(): raise ValueError('Número de capas inválido')
        walls[f+j]=(name,int(v))
if {v[0] for v in walls.values()}!={'espejo','lateralProximo'}:raise ValueError('Falta una pared')
targets=det|conc|{o[i] for i in walls}
cf=collections.defaultdict(list)
faces={}
nf,b=data('faces')
if nf!=len(o):raise ValueError('Número de caras')
cnt=0
for i,m in enumerate(re.finditer(rb'(\d+)\s*\(([^()]*)\)',b)):
    a=o[i]
    k=nn[i] if i<len(nn) else -1
    cnt+=1
    if a not in targets and k not in targets:continue
    ids=tuple(map(int,m[2].split()))
    if len(ids)!=int(m[1]):raise ValueError('Cara incompleta')
    faces[i]=ids
    if a in targets:cf[a].append((i,1))
    if k in targets:cf[k].append((i,-1))
if cnt!=nf:raise ValueError('Formato de caras')
del b
np,b=data('points')
p=[tuple(map(float,m[1].split())) for m in re.finditer(rb'\(([^()]*)\)',b)]
if len(p)!=np:raise ValueError('Número de puntos')
del b
def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def geom(ids):
    pts=[p[i] for i in ids]
    mid=tuple(sum(v)/len(v) for v in zip(*pts))
    sx=sy=sz=mx=my=mz=wt=0.
    for a,b in zip(pts,pts[1:]+pts[:1]):
        x,y,z=cross(sub(a,mid),sub(b,mid))
        w=math.sqrt(x*x+y*y+z*z)
        sx+=x;sy+=y;sz+=z;wt+=w
        mx+=w*(a[0]+b[0]);my+=w*(a[1]+b[1]);mz+=w*(a[2]+b[2])
    mag=math.sqrt(sx*sx+sy*sy+sz*sz)
    c=tuple((v/wt+u)/3 for v,u in zip((mx,my,mz),mid))
    return c,(sx/mag,sy/mag,sz/mag),mag/2
fg={i:geom(ids) for i,ids in faces.items()}
centers={}
for ci,items in cf.items():
    ref=fg[items[0][0]][0]
    vol=mx=my=mz=0.
    for i,sign in items:
        fc=sub(fg[i][0],ref)
        ids=faces[i]
        a=sub(p[ids[-1]],ref)
        for j in ids:
            b=sub(p[j],ref)
            v=sign*dot(fc,cross(a,b))
            vol+=v
            mx+=v*(fc[0]+a[0]+b[0]);my+=v*(fc[1]+a[1]+b[1]);mz+=v*(fc[2]+a[2]+b[2])
            a=b
    if vol<=0:raise ValueError('Volumen no positivo en '+str(ci))
    centers[ci]=tuple(x+y/(4*vol) for x,y in zip(ref,(mx,my,mz)))
rows=[]
for i,(name,n) in walls.items():
    c,normal,area=fg[i];ci=o[i]
    x,y,z=c
    d=-dot(sub(centers[ci],c),normal)*1e6
    pr=[dot(sub(p[j],c),normal) for f,_ in cf[ci] for j in faces[f]]
    span=(max(pr)-min(pr))*1e6
    if name=='espejo':
        zone='plana' if abs(x)<1e-4 and normal[0]<-.8 else 'curva'
    else:zone='lateral local' if -.3<=x<=.5 and abs(z)<=.2 else 'lateral resto'
    rows.append((zone,n,area,d,span,i,ci))
def quant(rows,idx,q):
    a=0;limit=sum(r[2] for r in rows)*q
    for r in sorted(rows,key=lambda r:r[idx]):
        a+=r[2]
        if a>=limit:return r[idx]
print('Cobertura ponderada por área. d = distancia normal al centro de la primera celda, en micrómetros.')
print('Zona                 caras   área m2   >=1 capa   >=12    d50      d95     d<=12    espesor<=24')
for label in ['espejo','curva','plana','lateral','lateral local']:
    rr=[r for r in rows if (r[0] in ('curva','plana') if label=='espejo' else r[0].startswith(label))]
    if not rr:raise ValueError('Zona vacía '+label)
    area=sum(r[2] for r in rr)
    def pct(f):return 100*sum(r[2] for r in rr if f(r))/area
    print('%-19s %6d %9.5f %8.2f%% %6s %9.2f %9.2f %7s %10s'%(label,len(rr),area,pct(lambda r:r[1]>0),
        ('%.2f%%'%pct(lambda r:r[1]>=12)) if 'lateral' not in label else '-',quant(rr,3,.5),quant(rr,3,.95),
        ('%.2f%%'%pct(lambda r:r[3]<=12)) if 'lateral' not in label else '-',
        ('%.2f%%'%pct(lambda r:r[4]<=24)) if 'lateral' not in label else '-'))
print('Lateral local incluye caras con centros en -0.30 <= x <= 0.50 m y |z| <= 0.20 m.')
print('Caras con capas',sum(r[1]>0 for r in rows),'de',len(rows),'  Suma de capas',sum(r[1] for r in rows),'  addedCells',len(added))
print('Centros con distancia normal no positiva',sum(r[3]<=0 for r in rows))
def distances(c):
    x,y,z=centers[c]; r=math.hypot(y,z)
    dm=abs(math.hypot(x,r)-.1) if x<0 else math.hypot(x,max(0,r-.1))
    return dm,abs(y+.2)
for name,ids in [('Determinante bajo',det),('Cóncavas',conc),('En ambos grupos',det&conc),('Unión',det|conc)]:
    ds=[distances(c) for c in ids]
    print('%s (conjuntos guardados) %d | en addedCells %d | a <=5 mm del espejo %d | a <=5 mm del lateral %d'%
          (name,len(ids),len(ids&added),sum(d[0]<=.005 for d in ds),sum(d[1]<=.005 for d in ds)))
print('Contrastar los conjuntos guardados con los mensajes de checkMesh. El y+ requiere resultados de flujo.')
MEDICION

echo '1/4 Generación de la malla y ajuste a la geometría'
bash ejecutar_2412.sh snap "$nombre"
pre="$c/logs/$id-snap/ampliada_previa.log"
echo '2/4 Control ampliado antes de agregar las capas'
# Aislar los conjuntos escritos por checkMesh para distinguir los dos controles.
python3 - "$c" "$pre" <<'PY'
from pathlib import Path
import shutil,subprocess,sys,tempfile
c,log=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory(dir=c) as tmp:
    tmp=Path(tmp)
    for d in ('system','constant','0'):shutil.copytree(c/d,tmp/d)
    with log.open('w') as f:
        rc=subprocess.run(['checkMesh','-constant','-allGeometry','-allTopology'],cwd=tmp,
                          stdout=f,stderr=subprocess.STDOUT).returncode
    print(log.read_text()[-1300:])
    if rc:raise SystemExit('Fallo al ejecutar checkMesh. Ver '+str(log))
PY
echo '3/4 Generación de capas y controles de calidad'
bash ejecutar_2412.sh capas "$nombre"
dir="$c/logs/$id-capas"
post="$dir/ampliada.log"
echo '4/4 Medición de cobertura y distancia al centro de la primera celda'
resumen="$PWD/resumen-$id.txt"
{
    echo "Caso $nombre | trabajo $id | OpenCFD v2412 | solo mallado"
    for etapa in antes despues; do
        f="$pre"
        if [[ "$etapa" == despues ]]; then f="$post"; fi
        echo "---- Control ampliado ($etapa de agregar capas) ----"
        grep -E '^[[:space:]]*cells:|Max aspect ratio|Mesh non-orthogonality Max|Max skewness|Cell determinant \(|\*\*\*|faces with concave angles between|Mesh OK|Failed .*mesh checks?' "$f"
        grep -Eq 'Mesh OK|Failed .*mesh checks?' "$f" || { echo "Control incompleto en $f"; exit 3; }
    done
    echo '---- Espesores reportados por snappyHexMesh ----'
    grep -A4 'overall thickness$' "$dir/capas.log" || true
    echo '---- Mediciones sobre la malla final ----'
    python3 "$c/medir_capas.py" "$c"
    echo 'Referencia de 968152. Área con capas en espejo 68.97%, curva 53.65%, plana 99.58%, lateral 2.70%.'
    echo 'Referencia de 968152. En la curva, 0% con 12 capas o más y distancia mediana de 436.92 micrómetros.'
    if grep -q 'Mesh OK' "$post"; then
        echo 'El control ampliado final pasó. Revisar también cobertura y distancias.'
    else
        echo 'ATENCIÓN. Persisten fallos en el control ampliado final. Revisar su ubicación y gravedad.'
    fi
    echo 'FIN DEL DIAGNÓSTICO. Revisar los resultados antes de simular. No se ejecutó pimpleFoam.'
} | tee "$resumen"
echo "Resumen guardado en $resumen"
