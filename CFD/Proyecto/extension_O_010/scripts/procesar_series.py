#!/usr/bin/env python3
"""CSV, gráficas y estadísticas sobre resultados existentes. Sin CFD ni promedios implícitos."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'exploracion_geometrias/scripts'))
from analizar_cd import leer_caso,resumen

NUMBER=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
QREF=.5*1.184*41.67**2*.03140331153

def csv_write(path,header,rows):
    with path.open('x',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)

def segments(case,function,filename):
    data={}
    files=sorted((case/'postProcessing'/function).glob('*/'+filename),key=lambda f:float(f.parent.name))
    for file in files:
        restart=float(file.parent.name);data={t:v for t,v in data.items() if t<=restart}
        for line in file.read_text().splitlines():
            if line.strip() and not line.startswith('#'):
                t=float(line.split()[0]);data[t]=line
    return data

def force_components(line):
    # Solo los vectores, no las cabeceras: forces(pressure viscous [porous]), moments(...).
    vectors=[list(map(float,re.findall(NUMBER,v))) for v in re.findall(r'\(([^()]+)\)',line)]
    assert len(vectors) in [4,6] and all(len(v)==3 for v in vectors),'Formato forces.dat desconocido'
    n=len(vectors)//2
    return vectors[0][0],vectors[1][0],vectors[2][0] if n==3 else 0.

def read_logs(case):
    project=Path(__file__).resolve().parents[2]
    logs=[project/'exploracion_geometrias/casos/O/logs/solver_smoke.log',project/'preparacion_extension_O/caso_O_extension/logs_extension/solver.log',case/'logs_extension/solver.log']
    residual=[];co=[];continuity=[];warnings=[];steps=[]
    time=0.
    for file in logs:
        for line in file.read_text(errors='replace').splitlines():
            m=re.match('Time = ('+NUMBER+')',line)
            if m:time=float(m[1])
            m=re.search('Courant Number mean: ('+NUMBER+') max: ('+NUMBER+')',line)
            if m:co.append((time,float(m[1]),float(m[2]),str(file)))
            m=re.search(r'Solving for (\w+), Initial residual = ('+NUMBER+'), Final residual = ('+NUMBER+r'), No Iterations (\d+)',line)
            if m:residual.append((time,m[1],float(m[2]),float(m[3]),int(m[4]),str(file)))
            m=re.search('time step continuity errors : sum local = ('+NUMBER+'), global = ('+NUMBER+')(?:, cumulative = ('+NUMBER+'))?',line)
            if m:continuity.append((time,float(m[1]),float(m[2]),float(m[3]) if m[3] else '',str(file)))
            m=re.search('ExecutionTime = ('+NUMBER+r') s\s+ClockTime = ('+NUMBER+')',line)
            if m:steps.append((time,float(m[1]),float(m[2]),str(file)))
            if 'FOAM FATAL' in line or 'bounding ' in line or re.search(r'\b(?:nan|inf)\b',line,re.I):warnings.append(line)
    return residual,co,continuity,warnings,steps

def analyze(case,out,start=None,end=None,plots=False):
    case=Path(case).resolve();out=Path(out);out.mkdir(parents=True,exist_ok=False)
    cd=leer_caso(case);csv_write(out/'Cd_t.csv',['time_s','Cd'],cd)
    force=segments(case,'fuerzas','forces.dat');cd_dict=dict(cd);forces=[];errors=[]
    for t,line in sorted(force.items()):
        fp,fv,por=force_components(line);total=fp+fv+por
        forces.append((t,fp,fv,por,total,fp/QREF,fv/QREF,total/QREF))
        if t in cd_dict:errors.append(abs(total/QREF-cd_dict[t])/max(1,abs(cd_dict[t])))
    csv_write(out/'drag_components.csv',['time_s','Fx_pressure_N','Fx_viscous_N','Fx_porous_N','Fx_total_N','Cd_pressure','Cd_viscous','Cd_from_forces'],forces)
    residual,co,cont,warnings,steps=read_logs(case)
    for name,head,rows in [('residuals',['time_s','field','initial','final','iterations','source_log'],residual),
        ('courant',['time_before_step_s','Co_mean','Co_max','source_log'],co),
        ('continuity',['time_s','local','global','cumulative','source_log'],cont),
        ('execution',['time_s','CPU_s','clock_s','source_log'],steps)]:csv_write(out/(name+'.csv'),head,rows)
    fluxes=[segments(case,n,'surfaceFieldValue.dat') for n in ['caudalEntrada','caudalSalida','caudalLaterales']]
    common=set.intersection(*(set(f) for f in fluxes))
    mass=[]
    for t in sorted(common):
        q=[float(f[t].split()[1]) for f in fluxes]
        mass.append((t,*q,100*abs(sum(q))/abs(q[0]) if q[0] else math.nan))
    csv_write(out/'mass_balance.csv',['time_s','Qin_m3_s','Qout_m3_s','Qside_m3_s','imbalance_percent'],mass)
    ys=segments(case,'yPlus','yPlus.dat')
    # Foundation14 suele denominar el archivo yPlus.dat o yPlus_<patch>.dat según objeto.
    if not ys:
        candidates=list((case/'postProcessing/yPlus').glob('*/*.dat'))
        if candidates:ys=segments(case,'yPlus',candidates[0].name)
    yrows=[]
    for t,line in sorted(ys.items()):
        v=line.split();yrows.append((t,v[1],*map(float,v[2:5])))
    csv_write(out/'yPlus_log.csv',['time_s','patch','min','max','mean_faces'],yrows)
    summary=dict(case=str(case),samples=len(cd),time_range_s=[cd[0][0],cd[-1][0]],
        force_Cd_relative_discrepancy_max=max(errors,default=None),
        forces_available=bool(forces),Co_max=max((row[2] for row in co),default=None),warnings=warnings,
        window_statistics=None,convergence_claim=False,
        note='La media requiere ventana explícita; ni residuos bajos ni retorno0 prueban convergencia aerodinámica. Balance limitado por precisión exportada.')
    if start is not None:
        end=cd[-1][0] if end is None else end
        m,s,m1,m2=resumen(cd,start,end)
        summary['window_statistics']=dict(start_s=start,end_s=end,Cd_time_mean=m,Cd_std_time=s,
            mean_first_half=m1,mean_second_half=m2,half_drift_percent=100*(m2-m1)/abs(m) if m else None)
    with (out/'summary.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
    if plots:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        def plot(name,series,ylabel,log=False):
            fig,ax=plt.subplots(figsize=(8,3.8))
            for label,rows in series:
                if rows:
                    x,y=zip(*rows);(ax.semilogy if log else ax.plot)(x,y,label=label,lw=.8)
            ax.set(xlabel='Tiempo [s]',ylabel=ylabel);ax.grid(alpha=.2)
            if len(series)>1:ax.legend()
            fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=160);plt.close(fig)
        plot('Cd',[('Cd',cd)],'Cd (transitorio incluido)')
        detail=[r for r in cd if r[0]>=max(.0001,cd[0][0])]
        plot('Cd_detail',[('Cd',detail)],'Cd; t≥0,0001 s solo para legibilidad')
        plot('drag_components',[('presión',[(v[0],v[5]) for v in forces]),('viscoso',[(v[0],v[6]) for v in forces])],'Contribuciones a Cd')
        plot('courant',[('Co máximo',[(v[0],v[2]) for v in co])],'Co máximo antes del ajuste')
        grouped=[]
        for field in sorted({r[1] for r in residual}):
            d={}
            for r in residual:
                if r[1]==field:d[r[0]]=max(d.get(r[0],0),r[2])
            grouped.append((field,sorted(d.items())))
        plot('residuals',grouped,'Máximo residuo inicial por paso',True)
        plot('yPlus_log',[('media por caras',[(v[0],v[4]) for v in yrows]),('máximo',[(v[0],v[3]) for v in yrows])],'y+')
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('case',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--start',type=float);p.add_argument('--end',type=float);p.add_argument('--plots',action='store_true')
    args=p.parse_args()
    if args.end is not None and args.start is None:p.error('--end requiere --start')
    print(json.dumps(analyze(args.case,args.out,args.start,args.end,args.plots),indent=2))
