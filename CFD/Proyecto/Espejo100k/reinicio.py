"""Solo si la última escritura está cerrada y coincide en todas las particiones."""
from pathlib import Path as P
import gzip,math,re,sys,json,shutil,subprocess
n,end,jid=sys.argv[1:];n=int(n);end=float(end)
if n!=json.loads(P('caso.json').read_text())['procesos'] or not .01<=end<=2 or abs(end*100-round(end*100))>1e-8:raise SystemExit('Revisar tareas y tiempo final.')
times=set()
def leer(f,full=False):
    if not f.exists():f=f.with_name(f.name+'.gz')
    with (gzip.open if f.suffix=='.gz' else open)(f,'rb') as h:
        s=h.read()
    if b'FoamFile' not in s[:2048] or not re.search(rb'//\s*\*{10,}\s*//\s*$',s[-2048:]):raise SystemExit('Archivo incompleto '+str(f))
    if full:return s.decode()
for i in range(n):
    p=P('processor'+str(i));t=max((d for d in p.iterdir() if d.is_dir() and re.fullmatch(r'0\.\d+',d.name)),key=lambda d:float(d.name))
    times.add(t.name)
    for k in 'U p k omega nut phi U_0 k_0 omega_0 phi_0'.split():leer(t/k)
    if float(t.name)>.200001:
        for k in ('UMean','pMean'):leer(t/k)
    if i==0:state=t/'uniform/time'
if len(times)!=1 or float(t.name)>=end-1e-10:raise SystemExit('Tiempos distintos o meta alcanzada. Para visualizar un estado ya guardado, reconstruir sin repetir el cálculo.')
if not state.exists() and not state.with_name('time.gz').exists():state=P(t.name)/'uniform/time'
dt=float(re.search(r'(?m)^\s*deltaT\s+([0-9.eE+-]+)',leer(state,True))[1])
if not 0<dt<=5.01e-5:raise SystemExit('Revisar deltaT')
f='system/controlDict';shutil.copy2(f,'logs/antes-'+jid)
for k,v in dict(startFrom='startTime',startTime=t.name,endTime=end,deltaT=dt,stopAt='endTime').items():
    subprocess.run(['foamDictionary',f,'-entry',k,'-set',str(v)],check=True)
print('Reinicio desde',t.name,'hasta',end)
