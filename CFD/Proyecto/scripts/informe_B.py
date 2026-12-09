#!/usr/bin/env python3
"""Informe y figuras del B calculado; sólo posproceso de resultados existentes."""
from pathlib import Path
import json,csv,re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from series import window,segments
from analizar_cd import leer_caso,leer_archivo
from analizar_resultados import forces,main as compare
from resumir_mallas import boundary
from wall_stats import summarize
from stl_utils import read_stl
ROOT=Path(__file__).resolve().parents[1]
def dump(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False))
def csvwrite(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    c=ROOT/'casos/B';out=ROOT/'resultados/B';figdir=ROOT/'resultados/figuras';figdir.mkdir(exist_ok=True)
    assert not list(__import__('subprocess').run(['pgrep','-x','foamRun|mpirun'],capture_output=True,text=True).stdout.strip()),'Esperar al cierre del solver'
    geo=json.loads((ROOT/'resultados/geometria.json').read_text());common=geo['common_reference_area_m2'];own=geo['designs']['B']['projected_area_x_m2'];ratio=common/own
    stats=json.loads((out/'series.json').read_text());fields=json.loads((out/'campos.json').read_text());mesh=json.loads((out/'malla.json').read_text())
    serie=leer_caso(c);f=forces(c);last=fields['rows'][-1]['time_s'];end=serie[-1][0]
    # Independently verify the second native forceCoeffs object, including restarts.
    # Determine column by its actual header rather than assuming forceCoeffs layout.
    native={}
    for p in sorted((c/'postProcessing/arrastrePropio').glob('*/forceCoeffs.dat'),key=lambda p:float(p.parent.name)):
        part=leer_archivo(p);native={t:y for t,y in native.items() if t<=float(p.parent.name)};native.update(part)
    ownerr=max(abs(native[t]-cd*ratio)/max(1,abs(cd*ratio)) for t,cd in serie if t in native)
    assert ownerr<1e-8,ownerr
    frames=[];numsteps=[];continuity=[];runs=[]
    num=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
    for phase in ['piloto','extension']:
        p=c/f'logs_{phase}'
        if not p.exists():continue
        result=json.loads((p/'resultado.json').read_text());runs.append(dict(phase=phase,**result))
        for line in (p/'monitor.jsonl').read_text().splitlines():
            row=json.loads(line)
            if row['event']=='step':numsteps.append(row)
        time_now=0
        for line in (p/'solver.log').read_text().splitlines():
            m=re.match('Time = ('+num+')',line)
            if m:time_now=float(m[1])
            m=re.search('sum local = ('+num+'), global = ('+num+'), cumulative = ('+num+')',line)
            if m:continuity.append(dict(phase=phase,time_s=time_now,local=float(m[1]),global_error=float(m[2]),cumulative=float(m[3])))
    csvwrite(out/'continuidad_completa.csv',continuity)
    for a,b in [(0.001,.002),(.01,.02),(.02,.03),(.05,.075),(.075,.1),(.1,.125),(.125,.15),(.1,.15),(.1,.137680921053)]+([(max(.002,end-.01),end)] if end>.012 else []):
        if a<serie[0][0] or b>end+1e-12 or b<=a:continue
        b=min(b,end);w=dict(**window(serie,a,b));w['Cd_own_mean']=w['mean']*ratio;w['Cd_own_std']=w['std']*ratio
        for label in ['Fx_total','Fx_pressure','Fx_viscous']:
            v=window([(r['time_s'],r[label]) for r in f],a,b);w[label+'_mean_N']=v['mean'];w[label+'_std_N']=v['std']
        frames.append(w)
    csvwrite(out/'ventanas_ampliadas.csv',frames)
    distance=np.loadtxt(out/'distancia_pared.csv',delimiter=',',skiprows=1);areas=distance[:,5];rear=distance[:,2]>=-1e-5;layers=boundary(c/'0/nSurfaceLayers')
    yp=[]
    for row in fields['rows']:
        t=row['time_s'];p=min((x for x in c.iterdir() if x.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',x.name)),key=lambda x:abs(float(x.name)-t));values=boundary(p/'yPlus');assert len(values)==len(areas)
        for name,mask in [('total',np.ones(len(areas),bool)),('curva',~rear),('posterior',rear),('sin_capas',layers==0),('tres_capas',layers==3)]:
            if not mask.any():continue
            a=areas[mask];y=values[mask];yp.append(dict(time_s=t,region=name,**summarize(y,a),area_below5=float(a[y<5].sum()/a.sum()),area_5_30=float(a[(y>=5)&(y<30)].sum()/a.sum()),area_30_300=float(a[(y>=30)&(y<=300)].sum()/a.sum()),area_above300=float(a[y>300].sum()/a.sum())))
    csvwrite(out/'yPlus_regiones.csv',yp)
    compare();comparison=json.loads((ROOT/'resultados/comparacion.json').read_text());same=[r for r in comparison['rows'] if r['design']=='B'][0]
    comparisons_OB=[]
    if end>.1:
        obend=min(end,.15)
        for n in 'OB':
            s=leer_caso(ROOT/'casos'/n);vals=window(s,.1,obend);area=geo['designs'][n]['projected_area_x_m2'];force=forces(ROOT/'casos'/n)
            comparisons_OB.append(dict(design=n,**vals,Cd_own_mean=vals['mean']*common/area,Cd_own_std=vals['std']*common/area,Fx_mean_N=window([(r['time_s'],r['Fx_total']) for r in force],.1,obend)['mean']))
    complete=bool(runs[-1]['complete']) and abs(last-.15)<1e-10
    # Native snapshots at exactly matching times, never silently compare different instants.
    native={n:json.loads((ROOT/f'resultados/{n}/campos.json').read_text())['rows'] for n in 'OABC'}
    common_times=sorted(set.intersection(*[{r['time_s'] for r in native[n]} for n in 'OABC']))
    common_wake=[]
    if common_times:
        tc=common_times[-1]
        common_wake=[dict(design=n,**next(r for r in native[n] if r['time_s']==tc)) for n in 'OABC']
        csvwrite(out/'estela_tiempo_comun.csv',common_wake)
    result=dict(complete_015=complete,time_end_force_s=end,last_restartable_serial_s=last,solver_wall_s=sum(r['wall_s'] for r in runs),peak_aggregate_RSS_MiB=max(r['peak_RSS_MiB'] for r in runs),runs=runs,stats=stats,own_coefficient_relative_error_max=ownerr,windows=frames,comparison_OB= comparisons_OB,common_four=comparison['all_four_comparable'],B_common_window=same,yPlus_last=[r for r in yp if r['time_s']==last],yPlus_peak_saved=max((v for v in yp if v['region']=='total'),key=lambda v:v['max']),wake_common=common_wake,numerical_localization=fields['localized'],statistical_convergence_claim=False,mesh_accuracy_validated=False,definitive_Cd=None)
    if end>.1:
        late=window(serie,.1,end);relative_std=100*late['std']/abs(late['mean']);decades=[v for v in stats['windows'] if v['start_s']>=.1 and abs(v['end_s']-v['start_s']-.01)<1e-8]
        spread=100*(max(v['mean'] for v in decades)-min(v['mean'] for v in decades))/abs(late['mean']) if len(decades)>1 else None
        result['temporal_plateau_diagnostics']=dict(window=late,relative_std_percent=relative_std,consecutive_bin_mean_range_percent=spread,apparent_low_drift_plateau=abs(late['half_drift_percent'])<1 and relative_std<1,criterion='Tamiz descriptivo: deriva entre mitades y sigma/media menores de1%; no es prueba de estacionariedad ni convergencia estadística')
    if same['change_Fx_vs_O_percent'] is not None:
        result['observed_force_reduction_vs_O_percent']=-same['change_Fx_vs_O_percent'];result['observed_own_Cd_reduction_vs_O_percent']=-same['change_Cd_own_vs_O_percent']
    assert result['solver_wall_s']<=2700 and result['peak_aggregate_RSS_MiB']<4096
    dump(out/'informe.json',result)
    # Full history with a separate readable view after the initialization impulse.
    t,cd=np.asarray(serie).T
    fig,ax=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    for p in ax:p.plot(t,cd,label='Cd común');p.plot(t,cd*ratio,label='Cd propio');p.axvline(.002,color='grey',ls=':',label='Reinicio desde piloto');p.set(xlabel='Tiempo [s]',ylabel='Cd');p.grid(alpha=.2);p.legend()
    ax[0].set_yscale('symlog',linthresh=1);ax[0].set_title('Historia completa, incluido impulso inicial');ax[1].set_xlim(.002,max(end,.0021));mask=t>=.002;lo=min(cd[mask].min(),(cd*ratio)[mask].min());hi=max(cd[mask].max(),(cd*ratio)[mask].max());ax[1].set_ylim(lo-.05*(hi-lo),hi+.05*(hi-lo));ax[1].set_title('Evolución posterior al piloto')
    fig.savefig(figdir/'B_Cd_completo.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    for p in ax:
        for field,label in [('Fx_total','Total'),('Fx_pressure','Presión'),('Fx_viscous','Viscoso')]:p.plot([r['time_s'] for r in f],[r[field] for r in f],label=label,lw=1)
        p.set(xlabel='Tiempo [s]',ylabel='Arrastre [N]');p.legend();p.grid(alpha=.2)
    ax[0].set_yscale('symlog',linthresh=10);ax[0].set_title('Historia completa');ax[1].set_xlim(.002,max(end,.0021));ax[1].set_title('Después del piloto');vals=np.array([[r[k] for k in ['Fx_total','Fx_pressure','Fx_viscous']] for r in f if r['time_s']>=.002]);ax[1].set_ylim(min(0,vals.min())-.5,vals.max()+.5)
    fig.savefig(figdir/'B_arrastre.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(2,2,figsize=(11,7),constrained_layout=True);st=np.array([r['time'] for r in numsteps])
    ax[0,0].plot(st,[r['co'] for r in numsteps]);ax[0,0].axhline(.5,c='grey',ls=':');ax[0,0].set(ylabel='Courant máximo')
    for k in ['p','Ux','Uy','Uz','k','omega']:ax[0,1].semilogy(st,[max(1e-20,r['residuals'].get(k,0)) for r in numsteps],label=k,lw=.8)
    ax[0,1].set(ylabel='Último residuo final por paso');ax[0,1].legend(ncol=3)
    for phase in ['piloto','extension']:
        vals=[r for r in continuity if r['phase']==phase]
        ax[1,0].semilogy([r['time_s'] for r in vals],[max(abs(r['global_error']),1e-20) for r in vals],label=phase,lw=.7)
    ax[1,0].set(ylabel='|Continuidad global|');ax[1,0].legend()
    for n in 'OABC':
        w=native[n];ax[1,1].plot([r['time_s'] for r in w],[r['reversed_volume_m3'] for r in w],label=n,marker='.',ms=3)
    ax[1,1].set(ylabel='Volumen Ux<0 en ROI [m³]');ax[1,1].legend()
    for p in ax.flat:p.set_xlabel('Tiempo [s]');p.grid(alpha=.2)
    fig.savefig(figdir/'B_estabilidad_estela.png',dpi=180);plt.close(fig)
    cuts=sorted(out.glob('corte_*.npz'),key=lambda p:float(p.stem[6:]));fig,axs=plt.subplots(len(cuts),1,figsize=(10,2.4*len(cuts)),constrained_layout=True,squeeze=False)
    for p,ax in zip(cuts,axs[:,0]):
        d=np.load(p);pts=d['xyz'];tri=mtri.Triangulation(pts[:,0],pts[:,2],d['tri']);ux=d['U'][:,0]/41.67
        h=ax.tricontourf(tri,ux,levels=np.linspace(-.5,1.6,25),cmap='coolwarm',extend='both');ax.tricontour(tri,ux,levels=[0],colors='black',linewidths=.5);ax.set(xlim=(-.15,.8),ylim=(-.16,.16),aspect='equal',ylabel='Z [m]',title=f"B · plano Y=0 · t={float(p.stem[6:]):g}s");ax.set_xlabel('X [m]')
    fig.colorbar(h,ax=axs[:,0],label='Ux/Uentrada');fig.savefig(figdir/'B_estela_cortes.png',dpi=180);plt.close(fig)
    write_report(result,comparison,mesh,geo,continuity)
    print(json.dumps({k:v for k,v in result.items() if k in ['complete_015','time_end_force_s','solver_wall_s','peak_aggregate_RSS_MiB','observed_force_reduction_vs_O_percent','observed_own_Cd_reduction_vs_O_percent']},indent=2))
def write_report(r,comparison,mesh,geo,continuity):
    last=r['last_restartable_serial_s'];b=r['B_common_window'];stats=r['stats'];yp=r['yPlus_last'];total=next(v for v in yp if v['region']=='total');q=mesh['quality']
    lines=['# CFD exploratoria del nuevo B achatado','',f"Tiempo físico de fuerzas alcanzado: **{r['time_end_force_s']:.12g}s**; último campo serial reiniciable: **{last:.12g}s**. Solver acumulado: **{r['solver_wall_s']:.2f}s ({r['solver_wall_s']/60:.2f}min)**; pico RSS agregado muestreado: **{r['peak_aggregate_RSS_MiB']:.1f}MiB**. Cuatro MPI, OpenFOAM Foundation14 local. No se ejecutó el clúster, no se simuló O/A/C ni se modificaron su malla/entradas/resultados. No hubo regeneración de B.",'', '## Ejecución y controles','', '| Etapa | Tiempo alcanzado [s] | Solver [s] | Pico RSS [MiB] | Motivo de parada |','|---|---:|---:|---:|---|']
    for v in r['runs']:lines.append(f"| {v['phase']} | {v['physical_end_s']:.12g} | {v['wall_s']:.2f} | {v['peak_RSS_MiB']:.1f} | {v['reason'] or 'Objetivo alcanzado'} |")
    lines +=['',f"Courant máximo registrado: {stats['Co_max']:.6g}; máximo |error global de continuidad| en todos los correctores: {max(abs(v['global_error']) for v in continuity):.4g}; máximo error local de continuidad: {max(v['local'] for v in continuity):.4g}. La continuidad acumulada se conserva separada por reinicio en continuidad_completa.csv. El residuo final máximo de presión por paso fue {stats['final_residual_max']['p']:.4g}; resto de campos: "+', '.join(f"{k}={v:.3g}" for k,v in stats['final_residual_max'].items() if k!='p')+'.', '', f"Alarmas conservadas: {len(stats['alarms'])}. Campos guardados: finitos y k/omega positivos; inspección de tiempos guardados, complementada con guardas en cada paso del solver, no prueba de precisión espacial. Pico RSS muestreado incluye supervisor, MPI y procesos descendientes; no incluye otras aplicaciones del equipo. Muestreo0,25s, por lo que no resuelve picos más breves. El tiempo de posproceso no se carga al presupuesto de solver.",'', '![Cd completo](../resultados/figuras/B_Cd_completo.png)','', '![Fuerzas](../resultados/figuras/B_arrastre.png)','', '## Comparación aerodinámica','', 'U=41,67m/s, rho=1,184kg/m³, nu=1,5625e-5m²/s, mu=1,85e-5Pa·s; mismas condiciones de borde, URANS SST, PIMPLE y esquemas que O. Campos iniciales de tiempo0 del nuevo B; la continuación parte del estado0,002s y conserva los históricos backward.','', f"Área común={geo['common_reference_area_m2']:.12g}m²; área propia B={geo['designs']['B']['projected_area_x_m2']:.12g}m², 60 % de O. Cd propio=Cd común/0,6. Los dos objetos nativos forceCoeffs coinciden con esa transformación con discrepancia relativa máxima {r['own_coefficient_relative_error_max']:.3g}.",'', '| Caso | Ventana [s] | Fx total [N] | Presión [N] | Viscoso [N] | Cd común ±σ temporal | Cd propio ±σ temporal | ΔFx/O | ΔCd propio/O |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for v in comparison['rows']:
        if v['Cd_common_mean'] is None:lines.append(f"| {v['design']} | Sin ventana tardía comparable | — | — | — | — | — | — | — |");continue
        lines.append(f"| {v['design']} | {v['window_start_s']:.3f}–{v['window_end_s']:.12g} | {v['Fx_total_mean_N']:.6f} | {v['Fx_pressure_mean_N']:.6f} | {v['Fx_viscous_mean_N']:.6f} | {v['Cd_common_mean']:.7f} ±{v['Cd_common_std']:.7f} | {v['Cd_own_mean']:.7f} ±{v['Cd_own_std']:.7f} | {v['change_Fx_vs_O_percent']:+.3f}% | {v['change_Cd_own_vs_O_percent']:+.3f}% |")
    lines+=['', 'σ describe fluctuaciones temporales ponderadas; no es un intervalo de confianza ni una estimación de incertidumbre de malla. Las medias se integran con interpolación lineal entre muestras e incluyen sólo la ventana indicada. La historia completa conserva el impulso inicial de arranque y lo separa de las ventanas tardías.','', '| Ventana B [s] | Cd común | σ | Cd propio | Fx [N] | Deriva entre mitades [%] |','|---|---:|---:|---:|---:|---:|']
    for v in r['windows']:lines.append(f"| {v['start_s']:.6g}–{v['end_s']:.12g} | {v['mean']:.7f} | {v['std']:.7f} | {v['Cd_own_mean']:.7f} | {v['Fx_total_mean_N']:.6f} | {v['half_drift_percent']:+.4f} |")
    lines+=['', 'Las ventanas consecutivas0,01s adicionales están en resultados/ventanas_comparadas.csv. El arranque desde un campo uniforme con noSlip impone un impulso inicial de presión; los primeros pasos no representan resistencia estabilizada. No se declara convergencia estadística ni Cd definitivo. Una deriva pequeña durante pocas escalas convectivas no prueba muestreo suficiente ni independencia de paso temporal.','', '## Estela, pared y calidad','', '![Estabilidad y recirculación](../resultados/figuras/B_estabilidad_estela.png)','', '![Cortes de estela](../resultados/figuras/B_estela_cortes.png)','', 'ROI:0<x<1,3m, |y|,|z|<0,2m; recirculación definida por Ux<0. El máximo x con velocidad inversa en el núcleo es un indicador cuantizado de recirculación, no la longitud total de estela. Cortes interpolados en Y=0 para visualización; estadísticas volumétricas calculadas sobre celdas nativas.','', '| Diseño | Tiempo común guardado [s] | Volumen Ux<0 [m³] | Máximo x inverso central [m] |','|---|---:|---:|---:|']
    for v in r['wake_common']:lines.append(f"| {v['design']} | {v['time_s']:.12g} | {v['reversed_volume_m3']:.8f} | {v['central_reverse_xmax_m'] or 0:.6f} |")
    lines+=['',f"B mantiene {q['cells']}celdas, no ortogonalidad máxima{q['nonorth_max']:.3f}°, skewness máxima{q['skew_max']:.3f} de contorno y {q['concave_cells']}celdas marcadas por concavidad ({q['confirmed_nonconvex']}confirmadas por contraste geométrico). No se corrigió ni se validó esa malla durante CFD. Cobertura de capas:94,01 % total,79,32 % posterior; tres capas81,56 % total y56,91 % posterior. La discontinuidad de resolución junto a la tapa puede sesgar separación, presión de base y arrastre.",'', '| Región B al último campo | y+ p05 | Mediana | p95 | Máximo | Área y+>300 |','|---|---:|---:|---:|---:|---:|']
    for v in yp:lines.append(f"| {v['region']} | {v['p05_area']:.3f} | {v['p50_area']:.3f} | {v['p95_area']:.3f} | {v['max']:.3f} | {100*v['area_above300']:.3f}% |")
    peak=r['yPlus_peak_saved'];lines+=['',f"Entre los tiempos guardados, el máximo y+ fue{peak['max']:.2f} en t={peak['time_s']:.12g}s, con {100*peak['area_above300']:.4f}% del área por encima de300. La ausencia de y+>300 al final no elimina ese transitorio ni valida el tratamiento de pared."]
    local=[v for v in r['numerical_localization'] if v['time_s']==last];lines+=['', 'Tratamiento Spalding, kqR y omegaWallFunction, heredado de O; no es una resolución low-Re. Los valores y+ no certifican por sí solos la validez en flujo separado. La pérdida de capas posterior y las regiones con y+ elevado requieren validación espacial y de pared antes de atribuir precisión a diferencias pequeñas. Series por región y capa en yPlus_regiones.csv.','', 'Control espacial al último campo: '+ '; '.join(f"{v['region']}:Co máximo={v['Co_max']:.4f}, |U|máx={v['U_speed_max']:.3f}m/s, k mín={v['k_min']:.3g}, omega mín={v['omega_min']:.3g}, finitos={v['fields_finite']}" for v in local)+'.','', '## Interpretación y continuación','']
    if b['Cd_common_mean'] is not None:
        fx=b['change_Fx_vs_O_percent'];own=b['change_Cd_own_vs_O_percent']
        lines.append(f"En la ventana común disponible, la fuerza de B cambia {fx:+.3f}% respecto de O y su Cd propio cambia {own:+.3f}%. "+('Ambas magnitudes disminuyen en estos datos exploratorios.' if fx<0 and own<0 else 'Una fuerza menor no debe interpretarse como mejora del coeficiente propio.' if fx<0 else 'No se observa una reducción de fuerza respecto de O en esta ventana.'))
        lines +=['',f"Identidad de normalización: FxB/FxO={1+fx/100:.6f}=0,6×{1+own/100:.6f}. La reducción de fuerza y la reducción de Cd propio son magnitudes diferentes. La pequeña diferencia de Cd propio no puede declararse resuelta frente a una incertidumbre espacial todavía no cuantificada."]
    else:lines.append('B no alcanzó una ventana tardía comparable; no se establece clasificación aerodinámica entre cuatro diseños.')
    if 'temporal_plateau_diagnostics' in r:
        d=r['temporal_plateau_diagnostics'];w=d['window'];lines+=['',f"En0,1–{w['end_s']:.12g}s: sigma/media={d['relative_std_percent']:.4f}%, deriva entre mitades={w['half_drift_percent']:+.4f}%, y duración={w['duration_D_over_U']:.3f}tiempos convectivos D/U con D=0,2m. "+('Se observa una meseta de baja deriva y fluctuación según el tamiz descriptivo1%.' if d['apparent_low_drift_plateau'] else 'El tamiz descriptivo1% no identifica una meseta de baja deriva/fluctuación; el promedio depende aún del intervalo.')+' Este tamiz no demuestra estacionariedad estadística.']
    lines+=['', 'Ningún resultado constituye un ganador validado: faltan independencia de malla, paso temporal y dominio y muestreo estadístico suficiente. La baja fluctuación de una solución URANS casi estacionaria no demuestra que se reproduzca la dinámica física real de la estela. La geometría tiene40 % menos área frontal, de modo que esa contribución debe separarse del coeficiente basado en área propia. La siguiente validación relevante es sensibilidad de malla/pared; alargar solamente el tiempo no resolvería esa incertidumbre. Se detuvo al objetivo autorizado; no se continúa más allá de0,15s.','', 'Reinicio: casos/B conserva todos los campos seriales guardados, y el último checkpoint MPI0,15s con U,p,k,omega,nut,phi, históricos *_0, uniform/time y malla particionada. Tras verificar la reconstrucción completa se retiraron únicamente checkpoints MPI intermedios duplicados y VTK no usados; los campos físicos de todos los tiempos permanecen en formato nativo. Se conservan VTK de pared de todos los tiempos y de volumen en los cinco cortes seleccionados, además de curvas, figuras y datos de análisis. Manifiesto de retiradas: informes/limpieza_manifest.csv, resumen resultados/B/conservacion.json. Entradas originales congeladas en resultados/B/entradas_sha256.json; autorización exacta en informes/AUTORIZACION_B_actual.json. Los logs completos y eventos de supervisión se conservan en casos/B/logs_piloto y logs_extension.']
    (ROOT/'informes/informe_CFD_B.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
