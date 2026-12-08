#!/usr/bin/env python3
"""Series completas y ventanas descriptivas; no declara representatividad de Cd."""
from pathlib import Path
import sys,json,csv,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];PREP=ROOT;PROJECT=ROOT.parent;CASE=ROOT/'caso_O_extension'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'));from analizar_cd import leer_caso,resumen,recortar
from procesar_series import analyze

def save(fig,name):
 for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=170,bbox_inches='tight')
 plt.close(fig)
def main():
 basic=analyze(CASE,ROOT/'resultados/series',plots=False);series=leer_caso(CASE);a=np.array(series);end=a[-1,0];windows=[]
 for start,finish in [(.002,.01)]+[(i/100,(i+1)/100) for i in range(1,10)]+[(.05,.10),(.06,.10),(.07,.10),(.075,.10),(.08,.10)]:
  if finish>end+1e-10:continue
  mean,std,h1,h2=resumen(series,start,finish);part=np.asarray(recortar(series,a[:,0].tolist(),start,finish));t=part[:,0];y=part[:,1];dt=np.diff(t);v0=y[:-1];dv=np.diff(y);t0=t[:-1];duration=finish-start
  moment=float(np.sum(dt*(t0*v0+(t0*dv+dt*v0)/2+dt*dv/3)))/duration;slope=(moment-(start+finish)/2*mean)/(duration**2/12)
  windows.append(dict(start_s=start,end_s=finish,duration_s=duration,duration_D_over_U=duration*41.67/.2,Cd_time_mean_DESCRIPTIVE=mean,Cd_time_std=std,Cd_first_half=h1,Cd_second_half=h2,half_drift_percent=100*(h2-h1)/abs(mean),linear_change_over_window_percent=100*slope*duration/abs(mean),linear_detrended_std=float(np.sqrt(max(std**2-slope**2*duration**2/12,0))),Cd_min=float(y.min()),Cd_max=float(y.max()),samples=len(part),note='Diagnóstico de deriva; no equivale a promedio representativo ni independencia temporal.'))
 with (ROOT/'resultados/ventanas_descriptivas.csv').open('x',newline='') as out:
  w=csv.DictWriter(out,fieldnames=list(windows[0]));w.writeheader();w.writerows(windows)
 new=a[a[:,0]>.05];old=a[a[:,0]<=.05];restart=dict(last_pilot_time=float(old[-1,0]),last_pilot_Cd=float(old[-1,1]),first_restart_time=float(new[0,0]),first_restart_Cd=float(new[0,1]),relative_change_percent=float(100*(new[0,1]-old[-1,1])/abs(old[-1,1])))
 # El pico inicial se conserva y se muestra con escala simétrica logarítmica.
 fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
 axes[0].plot(a[:,0],a[:,1],lw=.8);axes[0].set_yscale('symlog',linthresh=1);axes[0].set(ylabel='Cd (symlog)',title='Historia completa: piloto y extensión, incluidos impulsos iniciales')
 mask=a[:,0]>=.0001;axes[1].plot(a[mask,0],a[mask,1],lw=1);axes[1].set(xlabel='Tiempo físico [s]',ylabel='Cd (escala lineal)',title='Detalle de la misma serie, t≥0,0001 s')
 for ax in axes:
  ax.axvline(.002,c='gray',ls='--',label='Reanudación 0,002 s');ax.axvline(.05,c='tab:orange',ls='--',label='Reanudación 0,05 s');ax.grid(alpha=.2);ax.legend()
 save(fig,'Cd_completo')
 fig,ax=plt.subplots(figsize=(9,4));ax.plot(new[:,0],new[:,1],lw=1);ax.set(xlabel='Tiempo físico [s]',ylabel='Cd instantáneo',title='Continuación de O desde 0,05 s; sin promedio representativo declarado');ax.grid(alpha=.2);save(fig,'Cd_extension')
 forces=np.genfromtxt(ROOT/'resultados/series/drag_components.csv',delimiter=',',names=True);m=forces['time_s']>=.002
 fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True,constrained_layout=True)
 for name,label in [('Fx_pressure_N','Presión'),('Fx_viscous_N','Viscosidad'),('Fx_total_N','Total')]:axes[0].plot(forces['time_s'][m],forces[name][m],label=label,lw=1)
 for name,label in [('Cd_pressure','Presión'),('Cd_viscous','Viscosidad')]:axes[1].plot(forces['time_s'][m],forces[name][m],label=label,lw=1)
 axes[0].set(ylabel='Fuerza x [N]',title='Componentes de arrastre en la extensión');axes[1].set(xlabel='Tiempo [s]',ylabel='Contribución a Cd');[ax.legend() for ax in axes];[ax.grid(alpha=.2) for ax in axes];save(fig,'fuerzas_componentes')
 events=[json.loads(v) for v in (CASE/'logs_extension/monitor.jsonl').read_text().splitlines()];steps=[e for e in events if e['event']=='step'];res=[e for e in events if e['event']=='resources'];t=np.array([e['time'] for e in steps]);co=np.array([e['co'] for e in steps]);continuity=np.array([e['continuity'] for e in steps]);dt=np.array([e['dt'] for e in steps])
 fig,axes=plt.subplots(3,1,figsize=(9,8),sharex=True,constrained_layout=True)
 axes[0].plot(t,co,lw=.7);axes[0].axhline(.5,c='gray',ls='--');axes[0].set(ylabel='Co máximo',title='Supervisión de cada paso de la extensión')
 for field in ['p','Ux','Uy','Uz','k','omega']:axes[1].semilogy(t,[e['residuals'].get(field,np.nan) for e in steps],label=field,lw=.7)
 axes[1].set(ylabel='Último residuo final');axes[1].legend(ncol=3)
 axes[2].semilogy(t,np.maximum(abs(continuity),1e-20),lw=.7);axes[2].set(xlabel='Tiempo físico [s]',ylabel='|Error global continuidad|');[ax.grid(alpha=.2) for ax in axes];save(fig,'estabilidad_numerica')
 fig,axes=plt.subplots(2,1,figsize=(8,5),sharex=True,constrained_layout=True);axes[0].plot([e['wall_s']/60 for e in res],[e['RSS_MiB'] for e in res]);axes[0].set(ylabel='RSS agregado [MiB]',title='Recursos muestreados cada 5 s');axes[1].plot([e['wall_s']/60 for e in res],[e['physical_s'] for e in res]);axes[1].set(xlabel='Tiempo real [min]',ylabel='Tiempo físico [s]');save(fig,'recursos')
 # Coste A/C a igual horizonte, maxCo y 4 MPI: dos modelos explícitos.
 observed=json.loads((CASE/'logs_extension/resultado.json').read_text());baseline={}
 for n in 'OAC':
  with (PROJECT/f'exploracion_geometrias/resultados/{n}/execution.csv').open() as f:r=list(csv.DictReader(f))
  x=np.array([float(v['time_s']) for v in r]);y=np.array([float(v['clock_s']) for v in r]);slopes=[float(np.polyfit(x[-size:],y[-size:],1)[0]) for size in [20,40,80,120]];baseline[n]=float(np.median(slopes))
 additional=end-.05;costs={}
 for n in 'AC':
  ratio=baseline[n]/baseline['O'];calibrated=observed['wall_s']*ratio*(end-.002)/additional;direct=baseline[n]*(end-.002);costs[n]=dict(target_s=end,start_s=.002,mpi_ranks=4,relative_short_pilot_cost_to_O=ratio,O_calibrated_seconds=calibrated,direct_short_pilot_seconds=direct,planning_upper_seconds=1.5*max(calibrated,direct),remaining_physical_s=end-.002,resources='RSS cap 4 GiB; secuencial, 4 MPI, mismo maxCo/modelo/esquemas; ninguna ejecución iniciada',limitation='Dos extrapolaciones, no intervalo estadístico. La geometría puede cambiar Δt y coste por paso.')
 summary=dict(series=basic,windows_descriptive=windows,restart=restart,first_time_s=float(a[0,0]),last_time_s=float(end),Cd_last_instantaneous=float(a[-1,1]),Cd_max_full=float(a[:,1].max()),Cd_min_full=float(a[:,1].min()),last_pressure_force_N=float(forces['Fx_pressure_N'][-1]),last_viscous_force_N=float(forces['Fx_viscous_N'][-1]),last_total_force_N=float(forces['Fx_total_N'][-1]),last_pressure_Cd=float(forces['Cd_pressure'][-1]),last_viscous_Cd=float(forces['Cd_viscous'][-1]),
  runtime=dict(steps=len(steps),Co_max=float(co.max()),Co_min=float(co.min()),deltaT_min=float(dt.min()),deltaT_max=float(dt.max()),continuity_global_abs_max=float(abs(continuity).max()),last_final_residual_max={f:max(e['residuals'].get(f,0) for e in steps) for f in ['p','Ux','Uy','Uz','k','omega']},alarms=[e for e in events if e['event']=='solicitud_writeNow'],checkpoint_reviews=[e for e in events if e['event']=='checkpoint_revision']),
  estimated_A_C_costs=costs,representative_Cd_mean=None,temporal_convergence_claim=False)
 (ROOT/'resultados/series_resumen.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
