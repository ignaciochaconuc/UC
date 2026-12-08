#!/usr/bin/env python3
"""Estadística descriptiva de ventanas y fuerzas; sin asumir estacionariedad."""
from pathlib import Path
import sys,csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;CASE=ROOT/'caso_O_extension'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from analizar_cd import resumen,recortar
from procesar_series import segments

def save(fig,name):
 for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=170,bbox_inches='tight')
 plt.close(fig)
def main():
 basic=json.loads((ROOT/'resultados/series_resumen.json').read_text());windows=basic['windows_descriptive'];forces=list(csv.DictReader((ROOT/'resultados/series/drag_components.csv').open()));fields=json.loads((ROOT/'resultados/campos_y_estela.json').read_text());coeffs=segments(CASE,'arrastre','forceCoeffs.dat')
 coefficients=[]
 for t,line in sorted(coeffs.items()):
  a=list(map(float,line.split()));coefficients.append(dict(time_s=t,Cm=a[1],Cd=a[2],Cl=a[3]))
 with (ROOT/'resultados/coeficientes_completos.csv').open('x',newline='') as out:
  w=csv.DictWriter(out,fieldnames=list(coefficients[0]));w.writeheader();w.writerows(coefficients)
 result=[]
 for v in windows:
  row=dict(v);a=v['start_s'];b=v['end_s']
  for key in ['Fx_pressure_N','Fx_viscous_N','Fx_total_N']:
   series=[(float(r['time_s']),float(r[key])) for r in forces];m,s,h1,h2=resumen(series,a,b);row[key+'_mean']=m;row[key+'_std']=s
  for key in ['Cl','Cm']:
   series=[(r['time_s'],r[key]) for r in coefficients];m,s,h1,h2=resumen(series,a,b);row[key+'_mean']=m;row[key+'_std']=s;row[key+'_first_half']=h1;row[key+'_second_half']=h2
  row['Cd_CV_percent_including_drift']=100*v['Cd_time_std']/abs(v['Cd_time_mean_DESCRIPTIVE']);row['Cd_CV_percent_linear_detrended']=100*v['linear_detrended_std']/abs(v['Cd_time_mean_DESCRIPTIVE'])
  result.append(row)
 with (ROOT/'resultados/ventanas_fuerzas_y_fluctuaciones.csv').open('x',newline='') as out:
  w=csv.DictWriter(out,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
 consecutive=[v for v in result if abs(v['duration_s']-.01)<1e-9];last=[v for v in consecutive if v['start_s']>=.05-1e-10]
 for i,v in enumerate(last):v['change_from_previous_bin_percent']=None if i==0 else 100*(v['Cd_time_mean_DESCRIPTIVE']/last[i-1]['Cd_time_mean_DESCRIPTIVE']-1)
 # Cambios de estela en los últimos dos intervalos completos de 10 ms.
 wake=[];wr=fields['rows'];end=basic['last_time_s']
 for start in [.05,.06,.07,.08,.09]:
  finish=round(start+.01,12)
  if finish>end+1e-10:continue
  a=min(wr,key=lambda r:abs(r['time_s']-start));b=min(wr,key=lambda r:abs(r['time_s']-finish))
  wake.append(dict(start_s=a['time_s'],end_s=b['time_s'],reverse_volume_change_percent=100*(b['reversed_volume_m3']/a['reversed_volume_m3']-1),reverse_extent_start_m=a['central_reverse_xmax_m'],reverse_extent_end_m=b['central_reverse_xmax_m']))
 fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,constrained_layout=True)
 mid=np.array([(v['start_s']+v['end_s'])/2 for v in consecutive]);means=np.array([v['Cd_time_mean_DESCRIPTIVE'] for v in consecutive]);std=np.array([v['Cd_time_std'] for v in consecutive]);detr=np.array([v['linear_detrended_std'] for v in consecutive])
 axes[0].plot(mid,means,'o-');axes[0].set(ylabel='Media temporal descriptiva Cd',title='Ventanas consecutivas de 0,01 s; no barras de incertidumbre')
 axes[1].plot(mid,std,'o-',label='σ temporal, incluye deriva');axes[1].plot(mid,detr,'o-',label='σ tras retirar tendencia lineal');axes[1].set(ylabel='Desviación de Cd');axes[1].legend()
 axes[2].plot(mid,[v['half_drift_percent'] for v in consecutive],'o-');axes[2].axhline(0,c='gray',lw=.7);axes[2].set(xlabel='Centro de ventana [s]',ylabel='Diferencia de mitades [%]');[ax.grid(alpha=.2) for ax in axes];save(fig,'ventanas_consecutivas')
 fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True,constrained_layout=True);a=np.array([[v['time_s'],v['Cd'],v['Cl'],v['Cm']] for v in coefficients]);m=a[:,0]>=.002
 axes[0].plot(a[m,0],a[m,2]);axes[0].set(ylabel='Cl instantáneo',title='Componente transversal: indicador adicional del desarrollo del flujo')
 axes[1].plot(a[m,0],a[m,3]);axes[1].set(xlabel='Tiempo [s]',ylabel='Cm instantáneo');[ax.grid(alpha=.2) for ax in axes];save(fig,'coeficientes_transversales')
 # Registro completo de estabilidad: piloto y ambas continuaciones.
 residuals=list(csv.DictReader((ROOT/'resultados/series/residuals.csv').open()));cont=list(csv.DictReader((ROOT/'resultados/series/continuity.csv').open()));courant=list(csv.DictReader((ROOT/'resultados/series/courant.csv').open()))
 fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,constrained_layout=True)
 axes[0].plot([float(v['time_before_step_s']) for v in courant],[float(v['Co_max']) for v in courant],lw=.6);axes[0].axhline(.5,c='gray',ls='--');axes[0].set(ylabel='Co máximo antes de paso',title='Historia numérica completa desde el piloto')
 for field in ['p','Ux','Uy','Uz','k','omega']:
  d={float(v['time_s']):float(v['final']) for v in residuals if v['field']==field};points=sorted(d.items());axes[1].semilogy([v[0] for v in points],[v[1] for v in points],label=field,lw=.6)
 axes[1].set(ylabel='Último residuo final');axes[1].legend(ncol=3)
 d={float(v['time_s']):abs(float(v['global'])) for v in cont};points=sorted(d.items());axes[2].semilogy([v[0] for v in points],[max(v[1],1e-20) for v in points],lw=.6);axes[2].set(xlabel='Tiempo [s]',ylabel='|Error global continuidad|')
 for ax in axes:ax.axvline(.002,c='gray',ls=':');ax.axvline(.05,c='tab:orange',ls=':');ax.grid(alpha=.2)
 save(fig,'estabilidad_completa')
 summary=dict(windows=result,consecutive_after_005=last,wake_changes=wake,final_coefficients=coefficients[-1],definitive_Cd_mean=None,statistical_convergence_claim=False,temporal_discretization_convergence=False,
  method='Integrales temporales de interpolación lineal: paso adaptativo. σ temporal no equivale a incertidumbre de una media; detrend lineal no prueba estacionariedad. No se calculan IC ni frecuencias de desprendimiento con evidencia insuficiente.')
 (ROOT/'resultados/diagnostico_estadistico.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
