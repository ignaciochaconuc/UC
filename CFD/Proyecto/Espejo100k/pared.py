from pathlib import Path
import math,re,collections,gzip
from array import array
t=max((p for p in Path('.').iterdir() if p.is_dir() and re.fullmatch(r'0\.\d+',p.name)),key=lambda p:float(p.name))
print('Tiempo reconstruido',t)
fields=[p for p in t.iterdir() if p.is_file() and p.name.split(':')[-1] in ('yPlus','yPlus.gz')]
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
def boundary(f):
    if f.suffix=='.gz':
        with gzip.open(f,'rt') as h:return h.read().split('boundaryField',1)[1]
    return f.read_text().split('boundaryField',1)[1]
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
    g[name+" capas"].append((l,area))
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

for key in ('espejo','lateralProximo'):
    rr=g[key+' capas'];area=sum(a for v,a in rr)
    print(key,'área con al menos una capa %.2f%% y con tres %.2f%%'%tuple(100*sum(a for v,a in rr if v>=n)/area for n in (1,3)))
