#!/usr/bin/env python3
"""Extrae registros reales del piloto; no calcula un Cd convergido."""
import csv,json,re,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
case=Path(sys.argv[1]); out=case/'diagnostico'; out.mkdir(exist_ok=True)
text=(case/'logs/solver.log').read_text(errors='replace')
time=0.; residual=[]; co=[]; cont=[]; execution=[]
num=r'([-+\deE.]+)'
for line in text.splitlines():
 m=re.match(r'Time = '+num,line)
 if m: time=float(m[1])
 m=re.search(r'Courant Number mean: '+num+r' max: '+num,line)
 if m: co.append((time,float(m[1]),float(m[2])))
 m=re.search(r'Solving for (\w+), Initial residual = '+num+r', Final residual = '+num+r', No Iterations '+num,line)
 if m: residual.append((time,m[1],float(m[2]),float(m[3]),int(float(m[4]))))
 m=re.search(r'time step continuity errors : sum local = '+num+r', global = '+num+r', cumulative = '+num,line)
 if m: cont.append((time,*map(float,m.groups())))
 m=re.search(r'ExecutionTime = '+num+r' s  ClockTime = '+num,line)
 if m: execution.append((time,float(m[1]),float(m[2])))
for name,header,rows in [('residuos',['t','campo','inicial','final','iteraciones'],residual),('courant',['t_previo','Co_medio','Co_max'],co),('continuidad',['t','local','global','acumulado'],cont),('ejecucion',['t','CPU_s','reloj_s'],execution)]:
 with (out/(name+'.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(rows)
fig,ax=plt.subplots(figsize=(9,4))
for field in sorted(set(r[1] for r in residual)):
 rows=[r for r in residual if r[1]==field]
 # Show maximum initial residual over the solves within each physical step.
 data={}
 for t,_,ini,fin,it in rows:data[t]=max(data.get(t,0),ini)
 ax.semilogy(list(data),list(data.values()),label=field,lw=.8)
ax.set(xlabel='Tiempo [s]',ylabel='Máximo residuo inicial por paso');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'residuos.png',dpi=160);plt.close(fig)
if co:
 a=np.array(co);fig,ax=plt.subplots(figsize=(8,3));ax.plot(a[:,0],a[:,2]);ax.axhline(.7,color='r',ls='--');ax.set(xlabel='Tiempo previo al ajuste de Δt [s]',ylabel='Co máximo');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'courant.png',dpi=160);plt.close(fig)
def load_flux(name):
 data={}
 for f in sorted((case/'postProcessing'/name).glob('*/*.dat')):
  for l in f.read_text().splitlines():
   if l.strip() and not l.startswith('#'):
    v=l.split();data[float(v[0])]=float(v[1])
 return data
qi,qo,ql=[load_flux(n) for n in ['caudalEntrada','caudalSalida','caudalLaterales']]
mass=[(t,qi[t],qo[t],ql.get(t,0),100*abs(qi[t]+qo[t]+ql.get(t,0))/abs(qi[t])) for t in sorted(qi.keys()&qo.keys())]
with (out/'balance_masa.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['t','Qin_m3_s','Qout_m3_s','Qlaterales_m3_s','desbalance_porcentaje']);w.writerows(mass)
if mass:
 a=np.array(mass);fig,ax=plt.subplots(figsize=(8,3));ax.semilogy(a[:,0],np.maximum(a[:,-1],1e-16));ax.set(xlabel='Tiempo [s]',ylabel='Desbalance global [%]');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'balance_masa.png',dpi=160);plt.close(fig)
s={'tiempo_final':execution[-1][0] if execution else None,'pasos_completados':len(execution),'Co_max_registrado':max((r[2] for r in co),default=None),'balance_max_porcentaje':max((r[-1] for r in mass),default=None),'balance_final_porcentaje':mass[-1][-1] if mass else None,'continuidad_final':cont[-1] if cont else None,'ejecucion_final':execution[-1] if execution else None,'residuos_finales':{f:[r for r in residual if r[1]==f][-1] for f in sorted(set(r[1] for r in residual))},'advertencias':[l for l in text.splitlines() if any(k in l for k in ['bounding','FOAM FATAL','nan','SIGFPE','Warning'])]}
(out/'resumen.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
