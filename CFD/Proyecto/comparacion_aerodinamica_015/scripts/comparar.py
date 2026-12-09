"""Comparación descriptiva de intervalos realmente simulados, sin CFD."""
from pathlib import Path
import json,csv,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from series import window,write
ROOT=Path(__file__).resolve().parents[1]
COLORS=dict(O='black',A='tab:blue',B='tab:red',C='tab:green')
LABELS=dict(O='O original',A='A curvatura suavizada',B='B borde redondeado · ensayo 02',C='C ojival')

def save(fig,name):
    for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=165,bbox_inches='tight')
    plt.close(fig)

def data(n,file):return list(csv.DictReader((ROOT/f'resultados/{n}/{file}').open()))
def series(n):return [(float(v['time_s']),float(v['Cd'])) for v in data(n,'Cd_t.csv')]

def compare_window(n,start,end):
    a=series(n)
    if start<a[0][0] or end>a[-1][0]+1e-12:return None
    out=window(a,start,min(end,a[-1][0]));rows=data(n,'fuerzas.csv')
    for field in ['Fx_pressure','Fx_viscous','Fx_total','Fy_total','Fz_total']:
        stats=window([(float(v['time_s']),float(v[field])) for v in rows],start,min(end,a[-1][0]))
        out[field+'_mean']=stats['mean'];out[field+'_std']=stats['std']
    return out

def main():
    summaries={n:json.loads((ROOT/f'resultados/{n}/series.json').read_text()) for n in 'OABC'}
    fields={n:json.loads((ROOT/f'resultados/{n}/campos.json').read_text()) for n in 'OABC'}
    curves={n:np.asarray(series(n)) for n in 'OABC'}
    end=min(v[-1,0] for v in curves.values())
    priority={n:compare_window(n,.1,.15) for n in 'OABC'}
    shared_start=max(.002,end-.02)
    shared={n:compare_window(n,shared_start,end) for n in 'OABC'} if end>shared_start else {}
    oac_end=min(curves[n][-1,0] for n in 'OAC')
    oac_late={n:compare_window(n,.1,oac_end) for n in 'OAC'} if oac_end>.12 else {}
    for group in [priority,shared,oac_late]:
        baseline=group.get('O')
        if baseline:
            for n,v in group.items():
                if v:v['delta_percent_vs_O_same_window']=100*(v['mean']/baseline['mean']-1)
    rows=[]
    for n,v in summaries.items():
        fixed=priority[n];tail=v['windows'][-1] if v['windows'] else None
        rows.append(dict(design=n,end_s=v['time_end_s'],solver_wall_s=v['solver_wall_s'],peak_RSS_MiB=v['peak_RSS_MiB'],
            mesh_cells=fields[n]['mesh_cells'],Cd_last=v['Cd_last'],
            Cd_mean_010_015=fixed['mean'] if fixed else None,Cd_std_010_015=fixed['std'] if fixed else None,
            delta_percent_vs_O_010_015=fixed.get('delta_percent_vs_O_same_window') if fixed else None,
            Fx_pressure_mean_010_015=fixed['Fx_pressure_mean'] if fixed else None,
            Fx_viscous_mean_010_015=fixed['Fx_viscous_mean'] if fixed else None,
            own_last_window_start=tail['start_s'] if tail else None,
            own_last_window_end=tail['end_s'] if tail else None,
            own_last_window_Cd_mean=tail['mean'] if tail else None,
            own_last_window_Cd_std=tail['std'] if tail else None,
            own_last_window_half_drift_percent=tail['half_drift_percent'] if tail else None,
            last_saved_wake_time=fields[n]['rows'][-1]['time_s'],
            last_saved_reverse_volume_m3=fields[n]['rows'][-1]['reversed_volume_m3'],
            statistical_convergence_proven=False))
    write(ROOT/'resultados/comparacion.csv',rows)
    write(ROOT/'resultados/ventana_comun_disponible.csv',[dict(design=n,**v) for n,v in shared.items() if v])
    write(ROOT/'resultados/ventana_tardia_OAC.csv',[dict(design=n,**v) for n,v in oac_late.items() if v])
    # A full record, one shared convention, no extrapolation or discarded impulses.
    fig,axes=plt.subplots(3,1,figsize=(11,11),constrained_layout=True)
    for n,a in curves.items():
        axes[0].plot(a[:,0],a[:,1],c=COLORS[n],label=LABELS[n],lw=.85)
        m=a[:,0]>=.002;axes[1].plot(a[m,0],a[m,1],c=COLORS[n],lw=1)
        m=a[:,0]>=.08;axes[2].plot(a[m,0],a[m,1],c=COLORS[n],lw=1)
    axes[0].set_yscale('symlog',linthresh=1);axes[0].set(ylabel='Cd · symlog',title='Historia completa de los cuatro diseños; impulsos iniciales conservados');axes[0].legend(fontsize=9)
    axes[1].set(ylabel='Cd · lineal',title='Detalle desde 0,002 s')
    axes[2].set(xlabel='Tiempo físico [s]',ylabel='Cd · lineal',title='Detalle final y ventana candidata común')
    axes[2].set_xlim(.08,.15)
    for ax in axes:ax.grid(alpha=.2);ax.axvspan(.1,.15,color='gold',alpha=.12)
    axes[0].set_xlim(0,.15);axes[1].set_xlim(0,.15);save(fig,'Cd_comparativo')
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
    for n,summary in summaries.items():
        bins={}
        for w in summary['windows']:
            if abs(w['end_s']-w['start_s']-.01)<1e-9 and abs(w['start_s']*100-round(w['start_s']*100))<1e-8 and abs(w['end_s']*100-round(w['end_s']*100))<1e-8:
                bins[w['start_s']]=w
        windows=[bins[k] for k in sorted(bins)];t=[(v['start_s']+v['end_s'])/2 for v in windows]
        axes[0].errorbar(t,[v['mean'] for v in windows],yerr=[v['std'] for v in windows],label=n,c=COLORS[n],marker='o',ms=3,capsize=2,lw=.9)
        axes[1].plot(t,[v['half_drift_percent'] for v in windows],label=n,c=COLORS[n],marker='o',ms=3,lw=.9)
    axes[0].set(ylabel='Cd medio y σ temporal',title='Ventanas consecutivas de 0,01 s · σ incluye deriva, no es incertidumbre de la media')
    axes[1].set(xlabel='Centro de ventana [s]',ylabel='Cambio entre mitades [%]');axes[1].set_yscale('symlog',linthresh=1);axes[1].axhline(0,c='gray',lw=.6)
    for ax in axes:ax.grid(alpha=.2);ax.legend();ax.set_xlim(0,.15)
    save(fig,'ventanas_consecutivas')
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
    for n in 'OABC':
        f=data(n,'fuerzas.csv');t=np.array([float(v['time_s']) for v in f]);m=t>=.002
        for ax,field in zip(axes,['Fx_pressure','Fx_viscous']):ax.plot(t[m],[float(v[field]) for v in f if float(v['time_s'])>=.002],c=COLORS[n],label=n,lw=1)
    axes[0].set(ylabel='Arrastre de presión [N]',title='Componentes del arrastre · mismas condiciones y referencia');axes[1].set(ylabel='Arrastre viscoso [N]',xlabel='Tiempo físico [s]')
    for ax in axes:ax.grid(alpha=.2);ax.legend();ax.set_xlim(0,.15)
    save(fig,'fuerzas_presion_viscosas')
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
    for n in 'OABC':
        f=data(n,'fuerzas.csv');t=np.array([float(v['time_s']) for v in f]);m=t>=.002
        for ax,field in zip(axes,['Fy_total','Fz_total']):ax.plot(t[m],[float(v[field]) for v in f if float(v['time_s'])>=.002],c=COLORS[n],label=n,lw=1)
    axes[0].set(ylabel='Fy [N]',title='Fuerzas transversales');axes[1].set(ylabel='Fz [N]',xlabel='Tiempo físico [s]')
    for ax in axes:ax.grid(alpha=.2);ax.legend();ax.set_xlim(0,.15)
    save(fig,'fuerzas_transversales')
    fig,axes=plt.subplots(4,3,figsize=(13,10),constrained_layout=True)
    for i,n in enumerate('OABC'):
        r=data(n,'estabilidad.csv');t=[float(v['time_s']) for v in r]
        for j,key in enumerate(['co','res_p','continuity']):
            y=np.array([float(v[key]) for v in r]);ax=axes[i,j]
            if j:ax.semilogy(t,np.maximum(abs(y),1e-20),c=COLORS[n],lw=.6)
            else:ax.plot(t,y,c=COLORS[n],lw=.6);ax.axhline(.5,ls='--',color='gray',lw=.5)
            ax.set(title=n+' · '+['Courant máximo','último residuo final p','|continuidad global|'][j]);ax.grid(alpha=.2)
            if i==3:ax.set_xlabel('Tiempo físico [s]')
    save(fig,'estabilidad_comparativa')
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
    for n in 'OABC':
        r=fields[n]['rows'];axes[0].plot([v['time_s'] for v in r],[1e6*v['reversed_volume_m3'] for v in r],'-o',ms=2,c=COLORS[n],label=n)
        axes[1].plot([v['time_s'] for v in r],[v['central_reverse_xmax_m'] for v in r],'-o',ms=2,c=COLORS[n],label=n)
    axes[0].set(ylabel='Volumen Ux<0 [cm³]',title='Estela: misma región de observación; volúmenes nativos')
    axes[1].set(ylabel='Extremo central por celdas [m]',xlabel='Tiempo físico [s]')
    for ax in axes:ax.grid(alpha=.2);ax.legend()
    save(fig,'estelas_indicadores')
    # Compare cuts at one shared saved time; final individual times are never mixed.
    from campos import helper
    vtk_paths={n:{float(p.stem[len(n)+1:]):p for p in (ROOT/f'casos/{n}/VTK').glob(f'{n}_*.vtk')} for n in 'OABC'}
    common=set.intersection(*(set(v) for v in vtk_paths.values()));cut_time=max(common) if common else None
    if cut_time is not None:
        choices=[];folder=ROOT/'resultados/cortes_comunes';folder.mkdir(exist_ok=True)
        for n in 'OABC':
            (xyz,tri,values),profile=helper.vtk_cut_and_profiles(vtk_paths[n][cut_time])
            path=folder/f'{n}_{cut_time:g}.npz';np.savez_compressed(path,xyz=xyz,tri=tri,U=values['U'],p=values['p'])
            np.savetxt(folder/f'{n}_{cut_time:g}_perfiles.csv',profile,delimiter=',',header='x_m,y_m,z_m,Ux,Uy,Uz,p_kinematic,Ux_over_Uinf,valid')
            choices.append({cut_time:path})
        fig,axes=plt.subplots(2,2,figsize=(12,7),sharex=True,sharey=True,constrained_layout=True)
        for ax,n,paths in zip(axes.flat,'OABC',choices):
            d=np.load(paths[cut_time]);xyz=d['xyz'];tri=d['tri'];u=d['U'];tr=mtri.Triangulation(xyz[:,0],xyz[:,2],tri)
            im=ax.tripcolor(tr,u[:,0]/41.67,shading='gouraud',vmin=-.4,vmax=1.3,cmap='coolwarm')
            ax.set(title=f'{LABELS[n]} · t={cut_time:g} s',xlim=(-.15,.7),ylim=(-.2,.2),xlabel='x [m]',ylabel='z [m]');ax.set_aspect('equal')
        fig.colorbar(im,ax=axes.ravel().tolist(),label='Ux/U∞ · corte y=0');save(fig,'estela_corte_comun')
        fig,axes=plt.subplots(2,2,figsize=(12,7),sharex=True,sharey=True,constrained_layout=True)
        pressure=[np.load(paths[cut_time])['p']*1.184 for paths in choices];pmin=min(v.min() for v in pressure);pmax=max(v.max() for v in pressure)
        for ax,n,paths,pressure_field in zip(axes.flat,'OABC',choices,pressure):
            d=np.load(paths[cut_time]);xyz=d['xyz'];tr=mtri.Triangulation(xyz[:,0],xyz[:,2],d['tri'])
            im=ax.tripcolor(tr,pressure_field,shading='gouraud',vmin=pmin,vmax=pmax,cmap='coolwarm')
            ax.set(title=f'{LABELS[n]} · t={cut_time:g} s',xlim=(-.15,.7),ylim=(-.2,.2),xlabel='x [m]',ylabel='z [m]');ax.set_aspect('equal')
        fig.colorbar(im,ax=axes.ravel().tolist(),label='Presión relativa [Pa] · corte y=0');save(fig,'presion_corte_comun')
    result=dict(priority_window_s=[.1,.15],priority_descriptive=priority,all_completed_priority_window=all(v is not None for v in priority.values()),
        available_common_window_s=[shared_start,end],available_common_descriptive=shared,
        late_OAC_window_s=[.1,oac_end] if oac_late else None,late_OAC_descriptive=oac_late,
        common_wake_cut_time_s=cut_time,definitive_winner=None,statistical_convergence_proven=False,
        note='Todas las medias son descriptivas. La representatividad se evalúa en el informe; ninguna extrapolación.')
    (ROOT/'resultados/comparacion.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(rows,indent=2))

if __name__=='__main__':main()
