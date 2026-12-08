#!/usr/bin/env python3
"""Comparación estática entre los dos ensayos autorizados de B."""
from pathlib import Path
import sys,csv,json,re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];OLD=ROOT.parent/'ensayo_01';DOLD=PROJECT/'diagnostico_concavidad_B'
sys.path.insert(0,str(ROOT/'scripts'))
import localizar
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader

def load(p):return json.loads(p.read_text())
def save(fig,n):
    for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{n}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)
def main():
    o=load(OLD/'resultados/comparacion.json');n=load(ROOT/'resultados/malla_y_capas.json');do=load(DOLD/'resultados/diagnostico.json');dn=load(ROOT/'resultados/diagnostico.json');co=load(DOLD/'resultados/cruces.json');cn=load(ROOT/'resultados/cruces.json');ro=load(OLD/'auditoria/ejecucion.json');rn=load(ROOT/'auditoria/ejecucion.json')
    metrics=[]
    def add(name,a,b,unit=''):
        metrics.append(dict(metric=name,old=a,new=b,unit=unit,change_percent=100*(b/a-1) if a else None))
    for key in ['cells','non_orth_max_deg','non_orth_mean_deg','skewness_max','min_cell_determinant','min_face_weight','min_face_flatness','aspect_ratio_max','min_volume_ratio','min_volume_m3','concave_faces','concave_cells']:
        add(key,o['new_quality'][key],n['quality'][key])
    add('flagged_percent_of_cells',100*do['flagged_cells']/do['native_cells'],100*dn['flagged_cells']/dn['native_cells'],'%')
    top='cells_with_boundary_edge_or_vertex_inside_hull';a=do['geometry']['topological_convexity'][top];b=dn['geometry']['topological_convexity'][top]
    add('confirmed_nonconvex_count',a,b);add('confirmed_nonconvex_percent_of_cells',100*a/do['native_cells'],100*b/dn['native_cells'],'%')
    add('level5_cells',do['level_counts_all']['5'],dn['level_counts_all']['5'])
    add('total_sequence_seconds',ro['wall_seconds'],rn['wall_seconds'],'s')
    add('snappy_seconds',next(v for v in ro['commands'] if v['command'][0]=='snappyHexMesh')['wall_seconds'],next(v for v in rn['commands'] if v['command'][0]=='snappyHexMesh')['wall_seconds'],'s')
    add('peak_RSS_MiB',max(v['peak_aggregate_RSS_MiB'] for v in ro['commands']),max(v['peak_aggregate_RSS_MiB'] for v in rn['commands']),'MiB')
    with (ROOT/'resultados/comparacion_resumen.csv').open('x',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
    # Visualización del cambio efectivo de selección de nivel 5, leyendo solo VTK existente.
    figures=[];clouds=[]
    for label,case,diag in [('Ensayo 01',OLD/'caso_B',do),('Ensayo 02',ROOT/'caso_B',dn)]:
        localizar.CASE=case;xyz,vol=localizar.native_vtk();rd=Reader(case/'constant/polyMesh/cellLevel');levels=rd.array(rd.label);m=levels==5
        radius=np.hypot(xyz[:,1],xyz[:,2]);core=(xyz[:,0]>=.011)&(xyz[:,0]<=.019)&(radius<.07)
        clouds.append((label,xyz[m],dict(level5_in_downstream_core=int((m&core).sum()),native_cells_in_core=int(core.sum()),roi='0.011<=x<=0.019 m, r<0.070 m')))
    fig,axes=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    profile=np.loadtxt(PROJECT/'exploracion_geometrias/geometrias/perfil_B.csv',delimiter=',')
    for (label,xyz,_),ax in zip(clouds,axes):
        ax.scatter(xyz[:,0]*1000,np.hypot(xyz[:,1],xyz[:,2])*1000,s=1,alpha=.25,c='#176b91');ax.plot(profile[:,0]*1000,profile[:,1]*1000,'k-');ax.plot([0,0],[0,90],'k-');ax.set(xlim=(-55,40),ylim=(0,125),aspect='equal',xlabel='x [mm]',ylabel='Radio [mm]',title=label+': centros de celdas nivel 5')
    save(fig,'nivel5_comparacion')
    fig,ax=plt.subplots(figsize=(8,4));keys=list(co['level_pairs']);idx=np.arange(len(keys));width=.36
    ax.bar(idx-width/2,[co['level_pairs'][k]['flagged_coarse_count'] for k in keys],width,label='Ensayo 01');ax.bar(idx+width/2,[cn['level_pairs'][k]['flagged_coarse_count'] for k in keys],width,label='Ensayo 02');ax.set(xticks=idx,xticklabels=keys,xlabel='Interfaz de niveles',ylabel='Celdas marcadas en lado grueso',title='Concavidad en las transiciones (48 casos nuevos en capas quedan fuera)');ax.legend();ax.grid(axis='y',alpha=.2);save(fig,'concavidad_interfaces')
    fig,axes=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    for folder,label,ax in [(DOLD,'Ensayo 01',axes[0]),(ROOT,'Ensayo 02',axes[1])]:
        rows=list(csv.DictReader((folder/'resultados/celdas_localizadas.csv').open()));x=np.array([float(v['x_m']) for v in rows]);radius=np.array([float(v['radius_m']) for v in rows]);level=np.array([int(v['level']) for v in rows]);im=ax.scatter(x,radius,c=level,s=3,cmap=plt.get_cmap('viridis',5),vmin=-.5,vmax=4.5);ax.plot(profile[:,0],profile[:,1],'k-');ax.set(xlim=(-.25,1.45),ylim=(0,.38),xlabel='x [m]',ylabel='Radio [m]',title=label+f': {len(rows)} celdas marcadas')
    fig.colorbar(im,ax=list(axes),ticks=range(5),label='Nivel de refinamiento');save(fig,'localizacion_comparada')
    result=dict(metrics=metrics,old_layer_regions=o['new_layers']['regions'],new_layer_regions=n['layers']['regions'],old_quality=o['new_quality'],new_quality=n['quality'],old_diagnostic=do,new_diagnostic=dn,old_crosses=co,new_crosses=cn,
        actual_level5_downstream_core={label:stats for label,xyz,stats in clouds},STL_unchanged=True,layer_controls_unchanged=True,quality_thresholds_unchanged=True,CFD_executed=False,iterations_executed=1,execution_stopped=True)
    (ROOT/'resultados/comparacion_ensayos.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(metrics=metrics,actual_level5_downstream_core=result['actual_level5_downstream_core']),indent=2))
if __name__=='__main__':main()
