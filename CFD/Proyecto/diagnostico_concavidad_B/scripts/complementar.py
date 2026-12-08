#!/usr/bin/env python3
"""Agrega cruces y figuras; lee únicamente la malla y el diagnóstico existentes."""
from pathlib import Path
import sys,json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;CASE=PROJECT/'validacion_malla_B/ensayo_01/caso_B'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader
sys.path.insert(0,str(ROOT/'scripts'))
from localizar import cylinder_components

def read(name):
    rd=Reader(CASE/'constant/polyMesh'/name);return rd.array(rd.label)
def save(fig,name):
    for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)
def main():
    rows=list(csv.DictReader((ROOT/'resultados/celdas_localizadas.csv').open()));ids=np.array([int(v['cell_id']) for v in rows]);nc=228659
    owner=read('owner');neighbour=read('neighbour');level=read('cellLevel');o=owner[:len(neighbour)];l0=level[o];l1=level[neighbour]
    isflag=np.zeros(nc,bool);isflag[ids]=True;coarse=np.zeros(nc,bool);fine=np.zeros(nc,bool);pairs={}
    for a in range(5):
        mask=((l0==a)&(l1==a+1))|((l1==a)&(l0==a+1));c=np.where(l0[mask]<l1[mask],o[mask],neighbour[mask]);f=np.where(l0[mask]<l1[mask],neighbour[mask],o[mask]);coarse[c]=True;fine[f]=True
        pairs[f'{a}-{a+1}']=dict(flagged_coarse_count=int(isflag[np.unique(c)].sum()),flagged_fine_count=int(isflag[np.unique(f)].sum()))
    proof=np.array([v['planar_support_violation']=='True' for v in rows]);deficit=np.array([float(v['hull_volume_deficit_fraction']) for v in rows]);warped_witness=np.array([float(v['witness_face_warp_m'])>1e-6*float(v['cell_size_m']) for v in rows])
    sup=dict(max_neighbour_level_difference=int(abs(l0-l1).max()),flagged_on_coarse_side=int(coarse[ids].sum()),flagged_on_fine_side=int(fine[ids].sum()),level_pairs=pairs,
        warped_witness_face_count=int(warped_witness.sum()),positive_witness_over_warp_count=sum(float(v['witness_plane_distance_m'])>float(v['witness_face_warp_m'])+1e-9 for v in rows),
        geometry_by_location={name:dict(count=sum(v['location']==name for v in rows),planar_support_proofs=sum(v['location']==name and v['planar_support_violation']=='True' for v in rows),deficit_gt_0p1_percent=sum(v['location']==name and float(v['hull_volume_deficit_fraction'])>.001 for v in rows)) for name in sorted(set(v['location'] for v in rows))},
        worst_by_deficit=sorted(rows,key=lambda v:float(v['hull_volume_deficit_fraction']),reverse=True)[:10],
        worst_by_plane_cos=sorted(rows,key=lambda v:float(v['max_plane_cos']),reverse=True)[:10],
        note='Los pares pueden solaparse; lado grueso/fino es asociación topológica medida, no identificación temporal de la etapa causante.')
    (ROOT/'resultados/cruces.json').write_text(json.dumps(sup,indent=2)+'\n')
    xyz=np.array([[float(v[k]) for k in ['x_m','y_m','z_m']] for v in rows]);radius=np.hypot(xyz[:,1],xyz[:,2]);levels=np.array([int(v['level']) for v in rows]);added=np.array([v['added']=='True' for v in rows]);locations=np.array([v['location'] for v in rows])
    profile=np.loadtxt(PROJECT/'exploracion_geometrias/geometrias/perfil_B.csv',delimiter=',');px,pr=profile.T
    fig,ax=plt.subplots(figsize=(10,4));im=ax.scatter(xyz[:,0],radius,c=levels,cmap=plt.get_cmap('viridis',5),vmin=-.5,vmax=4.5,s=4);ax.plot(px,pr,'k-',lw=1.5);ax.plot([0,0],[0,.09],'k-');ax.set(xlabel='x [m]',ylabel='Radio al eje x [m]',title='9760 celdas marcadas: todas tocan interfaces de refinamiento',xlim=(-.25,1.45),ylim=(0,.38));fig.colorbar(im,ax=ax,ticks=range(5),label='Nivel de la celda marcada');ax.grid(alpha=.2);save(fig,'localizacion_niveles')
    fig,ax=plt.subplots(figsize=(9,4))
    for label,color in [('curva','#2878b5'),('borde','#d97822'),('tapa','#8951a5')]:
        m=locations==label;ax.scatter(xyz[m,0]*1000,radius[m]*1000,s=9,color=color,label=label+' (distancia ≤10 mm)')
    ax.scatter(xyz[added,0]*1000,radius[added]*1000,s=45,marker='x',c='red',label='24 celdas en capas');ax.plot(px*1000,pr*1000,'k-',lw=1.5);ax.plot([0,0],[0,90],'k-');ax.set(xlabel='x [mm]',ylabel='Radio [mm]',title='Detalle próximo al cuerpo; las categorías indican superficie más cercana',xlim=(-120,35),ylim=(0,120));ax.legend(fontsize=8);ax.grid(alpha=.2);save(fig,'detalle_cuerpo')
    fig,ax=plt.subplots(figsize=(10,4));im=ax.scatter(xyz[:,0],radius,c=np.maximum(deficit,1e-8),s=5,cmap='magma',norm=LogNorm(vmin=1e-8,vmax=.15));ax.plot(px,pr,'k-');ax.set(xlabel='x [m]',ylabel='Radio [m]',title='Déficit de volumen respecto de envolvente convexa (superficie facetada)',xlim=(-.25,1.45),ylim=(0,.38));fig.colorbar(im,ax=ax,label='(V_hull − V_fan)/V_hull');save(fig,'no_convexidad')
    xs=np.linspace(-.055,.04,550);rs=np.linspace(0,.13,450);X,R=np.meshgrid(xs,rs);xyzgrid=np.column_stack([X.ravel(),R.ravel(),np.zeros(X.size)]);comp,d=cylinder_components(xyzgrid);current=(d.reshape(X.shape)<=.004);tube=np.hypot(X+.005,R-.095)<=.012
    body=(X>=px.min())&(X<=0)&(R<=np.interp(X.ravel(),px,pr).reshape(X.shape));fig,axes=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    for ax,mask,title in zip(axes,[current,tube],['Actual: distancia ≤4 mm al cilindro','Propuesta: tubo de radio 12 mm alrededor del borde']):
        ax.contourf(X*1000,R*1000,np.where(mask&~body,1,np.nan),levels=[.5,1.5],colors=['#80b1d3']);ax.plot(px*1000,pr*1000,'k-');ax.plot([0,0],[0,90],'k-');ax.set(xlim=(-55,40),ylim=(0,130),xlabel='x [mm]',ylabel='Radio [mm]',title=title,aspect='equal')
    fig.suptitle('Selecciones auxiliares geométricas: no son nuevas mallas');save(fig,'refinamiento_auxiliar')
    print(json.dumps({k:v for k,v in sup.items() if not k.startswith('worst')},indent=2))
if __name__=='__main__':main()
