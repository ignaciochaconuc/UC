#!/usr/bin/env python3
"""Comparación reproducible desde fuerzas originales; nunca ejecuta CFD.

Reemplaza únicamente resultados/comparacion*, resultados/ventanas_comparadas.csv,
resultados/coeficientes_areas.csv y figuras. No altera los datos O/A/C conservados.
"""
from pathlib import Path
import csv,json,re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analizar_cd import leer_caso
from series import segments,window,NUM
ROOT=Path(__file__).resolve().parents[1]
def write(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def forces(case):
    _,data=segments(case,'fuerzas','forces.dat');out=[]
    for t,line in sorted(data.items()):
        v=np.asarray([list(map(float,re.findall(NUM,s))) for s in re.findall(r'\(([^()]+)\)',line)])
        assert len(v) in [4,6];h=len(v)//2
        out.append(dict(time_s=t,Fx_pressure=v[0,0],Fx_viscous=v[1,0],Fx_total=v[:h,0].sum(),Fy_total=v[:h,1].sum(),Fz_total=v[:h,2].sum()))
    return out
def main():
    geo=json.loads((ROOT/'resultados/geometria.json').read_text());common=geo['common_reference_area_m2'];q=.5*1.184*41.67**2
    available={};force={};missing=[];rows=[];allcoeff=[];bins=[]
    for n in 'OABC':
        case=ROOT/'casos'/n
        if not list((case/'postProcessing/arrastre').glob('*/forceCoeffs.dat')):missing.append(n);continue
        available[n]=leer_caso(case);force[n]=forces(case)
        assert force[n],n
        area=geo['designs'][n]['projected_area_x_m2']
        ft={r['time_s']:r['Fx_total'] for r in force[n]}
        assert max(abs(cd-ft[t]/(q*common))/max(1,abs(cd)) for t,cd in available[n] if t in ft)<1e-5
        allcoeff.extend(dict(design=n,time_s=t,Cd_common=cd,Cd_own=cd*common/area,area_common_m2=common,area_own_m2=area) for t,cd in available[n])
        for i in range(15):
            a,b=i*.01,(i+1)*.01
            if a>=available[n][0][0] and b<=available[n][-1][0]+1e-12:
                bins.append(dict(design=n,**window(available[n],a,min(b,available[n][-1][0]))))
    shared_end=min((s[-1][0] for s in available.values()),default=0);start=.1
    comparable=bool(available) and shared_end>start and all(s[0][0]<=start for s in available.values())
    end=shared_end if comparable else min((s[-1][0] for n,s in available.items() if n!='B'),default=0)
    ref=None
    for n in 'OABC':
        area=geo['designs'][n]['projected_area_x_m2']
        late=n in available and available[n][-1][0]>=end and end>start
        r=dict(design=n,status='SIN_CFD' if n not in available else 'EXPLORATORIO' if late else 'TRANSITORIO_SIN_VENTANA_TARDIA',physical_end_s=available[n][-1][0] if n in available else 0,window_start_s=start if late else None,window_end_s=end if late else None,area_common_m2=common,area_own_m2=area,Cd_common_mean=None,Cd_own_mean=None,Cd_common_std=None,Cd_own_std=None,Fx_total_mean_N=None,Fx_total_std_N=None,Fx_pressure_mean_N=None,Fx_viscous_mean_N=None,Fy_mean_N=None,Fz_mean_N=None,change_Fx_vs_O_percent=None,change_Cd_common_vs_O_percent=None,change_Cd_own_vs_O_percent=None,half_drift_percent=None)
        if late:
            w=window(available[n],start,end);r.update(Cd_common_mean=w['mean'],Cd_common_std=w['std'],Cd_own_mean=w['mean']*common/area,Cd_own_std=w['std']*common/area,half_drift_percent=w['half_drift_percent'])
            for label,out in [('Fx_total','Fx_total_mean_N'),('Fx_pressure','Fx_pressure_mean_N'),('Fx_viscous','Fx_viscous_mean_N'),('Fy_total','Fy_mean_N'),('Fz_total','Fz_mean_N')]:r[out]=window([(v['time_s'],v[label]) for v in force[n]],start,end)['mean']
            r['Fx_total_std_N']=window([(v['time_s'],v['Fx_total']) for v in force[n]],start,end)['std']
            if n=='O':ref=r
            if ref:
                for key,out in [('Fx_total_mean_N','change_Fx_vs_O_percent'),('Cd_common_mean','change_Cd_common_vs_O_percent'),('Cd_own_mean','change_Cd_own_vs_O_percent')]:r[out]=100*(r[key]/ref[key]-1)
        rows.append(r)
    write(ROOT/'resultados/comparacion.csv',rows);write(ROOT/'resultados/coeficientes_areas.csv',allcoeff);write(ROOT/'resultados/ventanas_comparadas.csv',bins)
    wake={n:json.loads((ROOT/f'resultados/{n}/campos.json').read_text())['rows'][-1] for n in available if (ROOT/f'resultados/{n}/campos.json').exists()}
    report=dict(rows=rows,missing_designs=missing,all_four_comparable=not missing and comparable,window_description='Ventana común sólo de los diseños con CFD disponible; no incluye diseños sin datos.',wake_last_saved=wake,statistical_convergence_claim=False,winner=None,area_note='Cd propio = Cd común Acomún/Apropia. Para B Apropia/AO=0.6; reducir fuerza por reducir área no demuestra mejor coeficiente propio.')
    (ROOT/'resultados/comparacion.json').write_text(json.dumps(report,indent=2))
    figdir=ROOT/'resultados/figuras';figdir.mkdir(exist_ok=True)
    for own,title in [(False,'Cd con área común'),(True,'Cd con área propia')]:
        fig,ax=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
        for n,s in available.items():
            a=np.asarray(s);factor=common/geo['designs'][n]['projected_area_x_m2'] if own else 1
            for plot in ax:plot.plot(a[:,0],a[:,1]*factor,label=n,lw=1)
        ax[0].set_yscale('symlog',linthresh=1);ax[0].set_title(title+' · historia completa');ax[1].set_xlim(.1,max(end,.15));ax[1].set_ylim(0,1.05);ax[1].set_title('Ventana tardía disponible')
        for p in ax:
            if comparable:p.axvspan(start,end,alpha=.12,color='grey')
            p.set(xlabel='Tiempo [s]',ylabel='Cd');p.grid(alpha=.2);p.legend()
        fig.suptitle('B nuevo sin CFD' if 'B' in missing else 'Comparación exploratoria, sin validación de independencia')
        fig.savefig(figdir/('Cd_propio.png' if own else 'Cd_comun.png'),dpi=170);plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    for n,f in force.items():
        t=[v['time_s'] for v in f]
        ax[0].plot(t,[v['Fx_pressure'] for v in f],label=n+' presión');ax[0].plot(t,[v['Fx_viscous'] for v in f],ls='--',label=n+' viscoso')
        ax[1].plot(t,[v['Fy_total'] for v in f],label=n+' Fy');ax[1].plot(t,[v['Fz_total'] for v in f],ls='--',label=n+' Fz')
    for p in ax:p.set(xlabel='Tiempo [s]',ylabel='Fuerza [N]',xlim=(.1,max(end,.15)));p.grid(alpha=.2);p.legend(fontsize=8)
    ax[0].set_title('Arrastre por presión y viscosidad');ax[1].set_title('Fuerzas transversales')
    fig.savefig(figdir/'fuerzas.png',dpi=170);plt.close(fig)
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
