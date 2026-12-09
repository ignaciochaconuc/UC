#!/bin/bash
#SBATCH --job-name=espejo04
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=p04-%j.log

# Prueba de pared con URANS SST. Enviar desde ~/Espejo_UC con sbatch piloto04.slurm
# También admite --ntasks=1, 2, 4, 8 o 12 al enviar. La etapa de malla es serial.
script=$(readlink -f "$0")
cd "${SLURM_SUBMIT_DIR:?Enviar desde Espejo_UC}" || exit 1
of=/usr/lib/openfoam/openfoam2412/etc/bashrc
[[ -r "$of" ]] || { echo "No se encuentra $of en $(hostname)"; exit 1; }
source "$of"
set -eo pipefail
[[ "${WM_PROJECT_VERSION#v}" == 2412 ]] || { echo 'Se requiere OpenCFD v2412.'; exit 1; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
id=${SLURM_JOB_ID:?}
n=${SLURM_NTASKS:-1}
root=$PWD
c="$root/casos/piloto04_$id"
res="$root/resumen-p04-$id.txt"
[[ $# == 0 && ! -e "$c" && ! -L "$c" && ! -e "$res" ]] || { echo 'Se requiere un trabajo nuevo, sin argumentos. Se conservan todos los casos.'; exit 2; }
etapa=preparacion
fallo() {
    rc=$?
    trap - ERR
    echo "PRUEBA INCOMPLETA en $etapa (salida $rc). Revisar las últimas líneas de p04-$id.log." | tee -a "$res"
    exit "$rc"
}
trap fallo ERR
echo "Piloto 04 | trabajo $id | $(hostname) | $(date) | $n CPU | $c" | tee "$res"
for bin in snappyHexMesh checkMesh pimpleFoam foamDictionary; do command -v "$bin"; done
if (( n>1 )); then
    command -v decomposePar
    command -v reconstructPar
    if ! command -v mpirun >/dev/null && [[ -x /usr/lib64/openmpi/bin/mpirun ]]; then
        export PATH="/usr/lib64/openmpi/bin:$PATH"
    fi
    command -v mpirun || { echo 'No se encontró mpirun. Revisar el entorno MPI del nodo.' | tee -a "$res"; false; }
    mpirun --version
fi
python3 - "$c" "$n" <<'PY'
from pathlib import Path
import re,shutil,sys,json
from crear import signature
c=Path(sys.argv[1]);n=int(sys.argv[2])
split={1:'1 1 1',2:'2 1 1',4:'2 2 1',8:'2 2 2',12:'3 2 2',16:'4 2 2'}
if n not in split:raise SystemExit('Usar 1, 2, 4, 8, 12 o 16 tareas.')
b=c.parent/'piloto02';pre=b/'antes_capas'
sig=signature(b)
if any((b/f).read_text().strip()!=sig for f in ('snap.ok','capas.ok')):
    raise SystemExit('Las entradas de piloto02 cambiaron. Revisar antes de reutilizar su malla.')
c.mkdir()
shutil.copytree(b/'system',c/'system')
shutil.copytree(b/'constant',c/'constant',ignore=shutil.ignore_patterns('polyMesh'))
shutil.copytree(pre/'polyMesh',c/'constant/polyMesh',ignore=shutil.ignore_patterns('sets'))
shutil.copytree(pre/'0',c/'0')
(c/'espejo.foam').touch()
if signature(c)!=sig:raise SystemExit('No coincide la copia de los diccionarios de piloto02.')
meta=json.loads((b/'caso.json').read_text())
def edit(f,changes):
    p=c/f;s=p.read_text()
    for a,b in changes:
        if s.count(a)!=1:raise SystemExit('Revisar '+f+' y la entrada '+a)
        s=s.replace(a,b)
    p.write_text(s)
for patch in ('lateralProximo','"espejo.*"'):
    if not re.search(re.escape(patch)+r'\s*\{\s*type\s+noSlip\s*;',(c/'0/U').read_text()):
        raise SystemExit('Revisar noSlip en '+patch)
    if not re.search(re.escape(patch)+r'\s*\{\s*type\s+omegaWallFunction\s*;',(c/'0/omega').read_text()):
        raise SystemExit('Revisar omega en '+patch)
changes=[('firstLayerThickness 1.6e-5;','firstLayerThickness 0.00045;'),
         ('expansionRatio 1.26;','expansionRatio 1.20;'),
         ('minThickness 8e-6;','minThickness 0.00010;'),
         ('nSurfaceLayers 13;','nSurfaceLayers 3;')]
for f in ('system/snappyCapas','system/snappyHexMeshDict'):
    edit(f,changes)
    if 'nBufferCellsNoExtrude 0;' not in (c/f).read_text():raise SystemExit('Usar la plantilla de piloto02.')
edit('0/nut',[('nutLowReWallFunction','nutUSpaldingWallFunction')])
edit('0/k',[('"espejo.*"      { type fixedValue; value uniform 0; }','"espejo.*"      { type kqRWallFunction; value $internalField; }')])
f=c/'system/controlDict';s=f.read_text()
ctrl=dict(startFrom='startTime',startTime='0',stopAt='endTime',endTime='0.0048',
          deltaT='2e-7',adjustTimeStep='yes',maxCo='0.5',maxDeltaT='2e-5',
          writeControl='adjustableRunTime',writeInterval='0.0008',purgeWrite='0',
          writeFormat='ascii',writeCompression='off')
for k,v in ctrl.items():
    s,num=re.subn(r'(?m)^'+k+r'\s+[^;]+;',k+' '+v+';',s)
    if num!=1:raise SystemExit('Revisar '+k)
f.write_text(s)
(c/'system/decomposeParDict').write_text('FoamFile { version 2.0; format ascii; class dictionary; object decomposeParDict; }\nnumberOfSubdomains %d;\nmethod hierarchical;\nhierarchicalCoeffs { n (%s); delta 0.001; order xyz; }\n'%(n,split[n]))
meta.update(nombre=c.name,base_antes_capas='piloto02/antes_capas',firma_piloto02=sig,
            firma_entradas_malla=signature(c),malla_de=None,fin_s=.0048,control=ctrl,tareas=n,
            cambios_malla=meta.get('cambios_malla',[])+changes,
            variante='Ensayo URANS SST con Spalding en ambas paredes. No se presupone y+ cercano a 1.',
            pared_espejo=dict(U='noSlip',k='kqRWallFunction',omega='omegaWallFunction',nut='nutUSpaldingWallFunction'),
            estado_inicial='Campos iniciales de tiempo cero adaptados al tratamiento de pared')
(c/'caso.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('Se reutilizó la malla antes de capas. Se mantiene noSlip en espejo y lateral.')
PY
cd "$c"
cp "$script" trabajo.slurm
cat > medir.py <<'MEDIR'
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
print('Fracción de superficie con capas y distancia normal al centro de la primera celda (micrómetros).')
print('Zona                  caras    área m2   con capa   completas    d50       d95')
issues=[]
for label in ['espejo','curva','plana','lateral','lateral local']:
    rr=[r for r in rows if (r[0] in ('curva','plana') if label=='espejo' else r[0].startswith(label))]
    if not rr:raise ValueError('Zona vacía '+label)
    area=sum(r[2] for r in rr)
    want=8 if label.startswith('lateral') else 3
    cover=100*sum(r[2] for r in rr if r[1]>0)/area
    full=100*sum(r[2] for r in rr if r[1]==want)/area
    print('%-19s %6d %9.5f %8.2f%% %9.2f%% %9.2f %9.2f'%(label,len(rr),area,cover,full,quant(rr,3,.5),quant(rr,3,.95)))
    if label in ('curva','plana','lateral') and cover==0:issues.append('Sin capas en '+label)
print('Lateral local incluye caras con centros en -0.30 <= x <= 0.50 m y |z| <= 0.20 m.')
if any(r[3]<=0 for r in rows):issues.append('Distancia no positiva en una pared.')
if sum(r[1] for r in rows)!=len(added):print('Aviso. Revisar diferencia entre nSurfaceLayers y addedCells.')
def distances(c):
    x,y,z=centers[c]; r=math.hypot(y,z)
    dm=abs(math.hypot(x,r)-.1) if x<0 else math.hypot(x,max(0,r-.1))
    return dm,abs(y+.2)
for name,ids in [('Determinante bajo',det),('Cóncavas',conc),('En ambos grupos',det&conc),('Unión',det|conc)]:
    ds=[distances(c) for c in ids]
    print('%s (conjuntos guardados) %d | en addedCells %d | a <=5 mm del espejo %d | a <=5 mm del lateral %d'%
          (name,len(ids),len(ids&added),sum(d[0]<=.005 for d in ds),sum(d[1]<=.005 for d in ds)))
print('Contrastar los conjuntos guardados con los mensajes de checkMesh. El y+ requiere resultados de flujo.')

if issues:raise SystemExit(' / '.join(issues))
MEDIR
cat > evaluar.py <<'EVALUAR'
"""Mediciones de arranque en el espejo original. Solo Python estándar, OpenFOAM ASCII."""
from pathlib import Path
import math,re,sys,collections
from array import array
s=Path('solver.log').read_text(errors='replace')
num=r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?'
def found(rx):return re.findall(rx,s,re.M)
ts=found(r'^Time = ('+num+r')\s*$')
co=list(map(float,found(r'Courant Number mean:\s*\S+\s+max:\s*('+num+r')')))
dt=list(map(float,found(r'^deltaT\s*=\s*('+num+r')')))
print('Pasos registrados',len(ts),'| último tiempo (s)',ts[-1] if ts else 'sin datos')
if not ts or not math.isclose(float(ts[-1]),.0048,rel_tol=1e-6) or not found(r'^End\s*$'):
    raise SystemExit('No se alcanzó el tiempo previsto. Revisar solver.log.')
for field in ('k','omega'):
    bounds=[float(z) for z in found(r'^[ \t]*bounding '+field+r', min:\s*('+num+r')')]
    if bounds:print('Acotaciones de',field,len(bounds),'| mínimo informado',min(bounds),'| veces con mínimo negativo',sum(z<0 for z in bounds))
if co:print('Courant máximo registrado %.5g | último máximo %.5g | objetivo adaptativo 0.5'%(max(co),co[-1]))
if dt:print('Último paso temporal %.5g s | mínimo %.5g s'%(dt[-1],min(dt)))
print('Avisos de acotación de campos (bounding)',len(found(r'^\s*bounding\s+')))
for name in ('Ux','Uy','Uz','p','k','omega'):
    x=found(r'Solving for '+name+r', Initial residual = (\S+), Final residual = (\S+), No Iterations (\d+)')
    if x:
        a,b,n=x[-1]
        if not all(math.isfinite(float(v)) for v in (a,b)):raise SystemExit('Residuo no finito en '+name)
        print('Última resolución de %-5s | residuo inicial %.3g | final %.3g | iteraciones %s'%(name,float(a),float(b),n))
for pat in (r'^time step continuity errors[^\n]*',r'^ExecutionTime = [^\n]*'):
    x=found(pat)
    if x:print(x[-1])
warn=found(r'^.*(?:FOAM Warning|FOAM WARNING|cannot find|Cannot find|Unknown function type).*$')
if warn:print('Revisar avisos en solver.log',len(warn),warn[-1][:160])
t=max((p for p in Path('.').iterdir() if p.is_dir() and re.fullmatch(num,p.name) and float(p.name)>0),key=lambda p:float(p.name),default=None)
if t is None or not math.isclose(float(t.name),float(ts[-1]),rel_tol=1e-6):raise SystemExit('Falta la escritura del último tiempo.')
print('Tiempo guardado',t.name,'s | U*t/D = %.4g para D = 0.20 m'%(41.67*float(t.name)/.2))
def dat(folder):
    files=sorted(Path('postProcessing',folder).glob('*/*.dat'))
    for f in files:
        lines=f.read_text(errors='replace').splitlines()
        values=[x for x in lines if x.strip() and not x.lstrip().startswith('#')]
        if values:yield lines,values[-1].split()
cd=[]
for lines,row in dat('arrastre'):
    heads=[x.lstrip('# ').split() for x in lines if re.match(r'^#\s*Time\s+',x)]
    if not heads or 'Cd' not in heads[-1]:continue
    j=heads[-1].index('Cd')
    cd=[(float(z[0]),float(z[j])) for s0 in lines if s0.strip() and not s0.lstrip().startswith('#') for z in [s0.split()]]
    break
if cd:
    if not all(math.isfinite(y) and math.isfinite(x) for x,y in cd):raise SystemExit('Cd o tiempo no finito.')
    Path('Cd_arranque.csv').write_text('t_s,Cd\n'+''.join('%.13g,%.13g\n'%r for r in cd))
    print('Cd de arranque. Muestras cercanas a los tiempos de escritura. No son valores convergidos.')
    for i in range(1,7):
        x,y=min(cd,key=lambda a:abs(a[0]-.0008*i))
        print('t = %.7g s   Cd instantáneo = %.7g'%(x,y))
    if abs(cd[-1][0]-.0048)>1e-8:print('Aviso. Revisar el último tiempo de Cd.')
else:print('Aviso. No se identificó la columna Cd. Revisar postProcessing/arrastre.')
qi=next(dat('Qentrada'),None);qo=next(dat('Qsalida'),None)
if qi and qo and float(qi[1][0])==float(qo[1][0]):
    a,b=float(qi[1][-1]),float(qo[1][-1])
    print('Caudales con signo en t=%s s | entrada %.6g | salida %.6g m3/s'%(qi[1][0],a,b))
    if a:print('Desbalance relativo instantáneo %.5g %%'%(100*abs(a+b)/abs(a)))
else:print('Aviso. Revisar los monitores Qentrada y Qsalida.')
fields=[p for p in t.iterdir() if p.is_file() and p.name.split(':')[-1]=='yPlus']
if len(fields)!=1:raise SystemExit('Falta un campo yPlus identificable en '+str(t)+'. Revisar monitores y solver.log.')
pm=Path('constant/polyMesh')
def scalar(s,name,n):
    m=re.search(r'(?m)^\s*"?'+re.escape(name)+r'"?\s*\{([^{}]*)\}',s)
    if not m:raise ValueError('Falta el parche '+name)
    u=re.search(r'\bvalue\s+uniform\s+([^;]+);',m[1])
    if u:v=[float(u[1])]*n
    else:
        z=re.search(r'\bvalue\s+nonuniform\s+(?:List<scalar>\s+)?(\d+)\s*\((.*?)\)\s*;',m[1],re.S)
        if not z or int(z[1])!=n:raise ValueError('Campo no reconocido en '+name)
        v=list(map(float,z[2].split()))
    if len(v)!=n or any(x<0 or not math.isfinite(x) for x in v):raise ValueError('Valores de pared inválidos en '+name)
    return v
def boundary(f):return f.read_text().split('boundaryField',1)[1]
y=boundary(fields[0]);layers=boundary(Path('0/nSurfaceLayers'))
targets={}
for name,body in re.findall(r'(?m)^\s*(espejo|lateralProximo)\s*\{([^{}]*)\}',(pm/'boundary').read_text()):
    n=int(re.search(r'nFaces\s+(\d+)',body)[1]);i=int(re.search(r'startFace\s+(\d+)',body)[1])
    for j,(v,l) in enumerate(zip(scalar(y,name,n),scalar(layers,name,n))):
        targets[i+j]=(name,v,int(l))
def raw(f):
    b=(pm/f).read_bytes()
    if not re.search(rb'format\s+ascii;',b[:1800]):raise ValueError('Se requiere malla ASCII')
    m=re.search(rb'\n\s*(\d+)\s*\(',b)
    return int(m[1]),b[m.end():b.rindex(b')')]
np,b=raw('points')
p=array('d',map(float,b.replace(b'(',b' ').replace(b')',b' ').split()))
if len(p)!=3*np:raise ValueError('Número de puntos')
nf,b=raw('faces')
g=collections.defaultdict(list)
for i,m in enumerate(re.finditer(rb'(\d+)\s*\(([^()]*)\)',b)):
    if i not in targets:continue
    name,v,l=targets.pop(i)
    q=[p[3*k:3*k+3] for k in map(int,m[2].split())]
    if len(q)!=int(m[1]):raise ValueError('Cara incompleta')
    x=sum(a[0] for a in q)/len(q)
    ax=ay=az=0.
    for a,h in zip(q,q[1:]+q[:1]):
        ax+=a[1]*h[2]-a[2]*h[1];ay+=a[2]*h[0]-a[0]*h[2];az+=a[0]*h[1]-a[1]*h[0]
    mag=math.sqrt(ax*ax+ay*ay+az*az);area=mag/2
    if area<=0:raise ValueError('Área nula')
    g[name].append((v,area))
    if name=='espejo':
        zone='plana' if abs(x)<1e-4 and ax/mag<-.8 else 'curva'
        g[zone].append((v,area))
        if zone=='curva':g['curva '+('sin capas' if not l else '1 a 2 capas' if l<3 else '3 capas')].append((v,area))
if targets or not {'espejo','curva','plana','lateralProximo'}<=g.keys():raise ValueError('Faltan caras o zonas de pared')
print('y+ del último tiempo, ponderado por área. Los intervalos describen la distribución y no bastan para validar la pared.')
print('Zona                  área m2     p05     p50     p95      máx.     <5   [5,30)  [30,300]    >300')
for key in ['espejo','curva','plana','lateralProximo','curva sin capas','curva 1 a 2 capas','curva 3 capas']:
    if key not in g:continue
    rr=sorted(g[key]);total=sum(a for v,a in rr)
    def quant(f):
        c=0
        for v,a in rr:
            c+=a
            if c>=f*total:return v
    def pct(fn):return 100*sum(a for v,a in rr if fn(v))/total
    vals=[pct(lambda v:v<5),pct(lambda v:5<=v<30),pct(lambda v:30<=v<=300),pct(lambda v:v>300)]
    print('%-19s %9.5f %7.2g %7.2g %7.2g %8.3g  '%(key,total,quant(.05),quant(.5),quant(.95),rr[-1][0])+' '.join('%6.2f%%'%a for a in vals))
if max(v for v,a in g['espejo'])==0:raise SystemExit('yPlus nulo en todo el espejo. Revisar el cálculo.')
print('FIN DE LA PRUEBA. Revisar calidad, tratamiento de pared, evolución del flujo y costo antes de prolongar.')
EVALUAR
mkdir logs
etapa=mallado
echo '1/3 Mallado. El espejo solicita tres capas de 0.450, 0.540 y 0.648 mm. Pared lateral sin cambios.' | tee -a "$res"
for f in system/{snappyCapas,controlDict,decomposeParDict} 0/{U,k,omega,nut}; do foamDictionary "$f" >/dev/null; done
snappyHexMesh -dict system/snappyCapas -overwrite 2>&1 | tee logs/capas.log
etapa=calidad
for tipo in estandar calidad ampliada; do
    args=(-constant)
    case "$tipo" in
        calidad) args+=(-meshQuality);;
        ampliada) args+=(-allGeometry -allTopology);;
    esac
    checkMesh "${args[@]}" 2>&1 | tee "logs/$tipo.log"
    echo "Control $tipo" | tee -a "$res"
    grep -E '^[[:space:]]*cells:|Max aspect ratio|Mesh non-orthogonality Max|Max skewness|Cell determinant \(|\*\*\*|Mesh OK|Failed .*mesh checks?' "logs/$tipo.log" | tee -a "$res"
    if [[ "$tipo" != ampliada ]]; then grep -q 'Mesh OK' "logs/$tipo.log"; fi
done
grep -A4 'overall thickness$' logs/capas.log | tee -a "$res" || true
python3 - <<'PY' | tee -a "$res"
import re
from pathlib import Path
s=Path('logs/ampliada.log').read_text()
if 'Mesh OK' not in s:
    fail=re.search(r'Failed (\d+) mesh checks?',s)
    errors=[x for x in s.splitlines() if '***' in x]
    if not fail or len(errors)!=int(fail[1]) or any(not ('Cells with small determinant' in x or 'Concave cells' in x) for x in errors):
        raise SystemExit('Detenido por fallos adicionales. Revisar logs/ampliada.log.')
    print('Persisten observaciones de calidad. El cálculo solo servirá como prueba de la estrategia de pared.')
vol=re.search(r'Min volume\s*=\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)',s)
if not vol or float(vol[1])<=0:raise SystemExit('Revisar volúmenes.')
a=[x for x in Path('logs/capas.log').read_text().splitlines() if x.startswith('Extruding ')]
if not a or 'Removed extrusion at 0 faces' not in a[-1]:raise SystemExit('Revisar la última iteración de capas.')
PY
python3 medir.py . | tee -a "$res"
etapa=descomposicion
echo '2/3 URANS de prueba hasta 0.0048 s. Se guardan campos cada 0.0008 s.' | tee -a "$res"
if (( n>1 )); then
    decomposePar -time 0 2>&1 | tee logs/dividir.log
    etapa=flujo
    mpirun -np "$n" pimpleFoam -parallel 2>&1 | tee solver.log
    etapa=reconstruccion
    reconstructPar -latestTime 2>&1 | tee logs/reconstruir.log
else
    etapa=flujo
    pimpleFoam 2>&1 | tee solver.log
fi
etapa=mediciones
echo '3/3 Diagnóstico del último tiempo. Los tiempos intermedios de una corrida paralela quedan en processor*.' | tee -a "$res"
python3 evaluar.py | tee -a "$res"
echo "Fin $(date). Resumen en $res"
