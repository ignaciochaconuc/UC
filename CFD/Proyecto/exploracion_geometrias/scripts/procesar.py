#!/usr/bin/env python3
"""Compara solo intervalos realmente disponibles; no promedia el arranque."""
from pathlib import Path
import json,csv,argparse
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from posprocesar import analyze
from analizar_cd import leer_caso
from wall_stats import analyze as wall_analyze
from medir_pared import measure
ROOT=Path(__file__).resolve().parents[1]
COLORS=['#323f4b','#176b91','#db7b24','#8a4e99']

def cut(path):
    r=vtk.vtkUnstructuredGridReader();r.SetFileName(str(path));r.ReadAllScalarsOn();r.ReadAllVectorsOn();r.Update();g=r.GetOutput()
    cc=vtk.vtkCellCenters();cc.SetInputData(g);cc.Update();centers=vtk_to_numpy(cc.GetOutput().GetPoints().GetData())
    co=vtk_to_numpy(g.GetCellData().GetArray('Co'));i=int(np.argmax(co))
    limitation=dict(Co_field_max=float(co[i]),location_m=centers[i].tolist(),
        note='Co recalculado con phi final y dt guardado; puede diferir del Co previo al paso del log.')
    cp=vtk.vtkCellDataToPointData();cp.SetInputData(g)
    plane=vtk.vtkPlane();plane.SetOrigin(0,0,0);plane.SetNormal(0,1,0)
    cutter=vtk.vtkCutter();cutter.SetInputConnection(cp.GetOutputPort());cutter.SetCutFunction(plane)
    tr=vtk.vtkTriangleFilter();tr.SetInputConnection(cutter.GetOutputPort());tr.Update();d=tr.GetOutput()
    xyz=vtk_to_numpy(d.GetPoints().GetData());tri=vtk_to_numpy(d.GetPolys().GetData()).reshape(-1,4)[:,1:]
    values={n:vtk_to_numpy(d.GetPointData().GetArray(n)) for n in ['U','p']}
    mid=xyz[tri].mean(axis=1);mask=(mid[:,0]<-.25)|(mid[:,0]>.65)|(abs(mid[:,2])>.2)
    return xyz,tri,mask,values,limitation

def save(fig,name):
    fig.savefig(ROOT/f'figuras/{name}.png',dpi=180,bbox_inches='tight');fig.savefig(ROOT/f'figuras/{name}.pdf',bbox_inches='tight');plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--plots-only',action='store_true');args=parser.parse_args()
    summary={};curves={};cuts={}
    for n in 'OABC':
        if args.plots_only:
            c=ROOT/'casos'/n;curves[n]=leer_caso(c);cuts[n]=cut(c/f'VTK/{n}_0.002.vtk');continue
        c=ROOT/'casos'/n;out=ROOT/'resultados'/n;flow=analyze(c,out,plots=True)
        layers,_,_=wall_analyze(c/f'VTK/espejo/espejo_0.vtk')
        yp,coords,arrays=wall_analyze(c/f'VTK/espejo/espejo_0.002.vtk')
        distance,rows=measure(c)
        for file,data in [('layers.json',layers),('yPlus.json',yp),('wall_distance.json',distance)]:
            (out/file).write_text(json.dumps(data,indent=2)+'\n')
        cuts[n]=cut(c/f'VTK/{n}_0.002.vtk')
        mesh=json.loads((c/'malla.json').read_text());smoke=json.loads((c/'smoke.json').read_text());series=leer_caso(c);curves[n]=series
        forces=np.loadtxt(out/'drag_components.csv',delimiter=',',skiprows=1)
        m=yp['regions']['all']['yPlus'];a=arrays['Area'];y=arrays['yPlus']
        (out/'wall_yPlus_faces.csv').write_text('x_m,y_m,z_m,area_m2,yPlus\n'+''.join(','.join(map(str,[*p,area,v]))+'\n' for p,area,v in zip(coords,a,y)))
        summary[n]=dict(mesh=mesh,smoke={k:v for k,v in smoke.items() if k!='samples'},solver=flow,
            last_Cd_instantaneous_not_mean=series[-1][1],last_Cd_pressure=forces[-1,5],last_Cd_viscous=forces[-1,6],
            yPlus_area=m,yPlus_above_300_area=float(a[y>300].sum()/a.sum()),
            layer_coverage_area=layers['regions']['all']['layer_coverage_area'],
            wall_center_p50_m=distance['regions']['all']['center_distance_m']['p50_area'],
            courant_limiting_location=cuts[n][-1],aerodynamic_mean=None,ranking=None)
    for detail in [False,True]:
        fig,ax=plt.subplots(figsize=(9,4))
        for (n,series),color in zip(curves.items(),COLORS):
            values=np.asarray(series);mask=values[:,0]>=.0001 if detail else np.ones(len(values),bool)
            ax.plot(values[mask,0],values[mask,1],label=n,color=color,lw=1)
        ax.set(xlabel='Tiempo físico [s]',ylabel='Cd instantáneo',title='ARRANQUE: no usar para clasificar diseños'+(' (t≥0,0001 s)' if detail else ''))
        ax.grid(alpha=.2);ax.legend();save(fig,'Cd_comparacion_detalle' if detail else 'Cd_comparacion_completa')
    for field in ['U','p']:
        limits=[]
        for xyz,tri,mask,vals,_ in cuts.values():
            v=np.linalg.norm(vals[field],axis=1) if field=='U' else 1.184*vals[field]
            relevant=np.unique(tri[~mask]);limits.extend([v[relevant].min(),v[relevant].max()])
        lo,hi=min(limits),max(limits);fig,axes=plt.subplots(2,2,figsize=(11,6),constrained_layout=True)
        for (n,(xyz,tri,mask,vals,_)),ax in zip(cuts.items(),axes.flat):
            v=np.linalg.norm(vals[field],axis=1) if field=='U' else 1.184*vals[field]
            # Recortar por los ejes: enmascarar por centroides deja dientes blancos en el borde.
            t=mtri.Triangulation(xyz[:,0],xyz[:,2],tri)
            im=ax.tripcolor(t,v,shading='gouraud',vmin=lo,vmax=hi,cmap='viridis' if field=='U' else 'coolwarm')
            ax.set(xlim=(-.25,.65),ylim=(-.2,.2),aspect='equal',xlabel='x [m]',ylabel='z [m]',title=n+', t=0,002 s (arranque)')
        fig.colorbar(im,ax=list(axes.flat),label='Velocidad [m/s]' if field=='U' else 'Presión relativa [Pa], referencia salida')
        save(fig,'campos_'+field+'_arranque')
    if args.plots_only:return
    with (ROOT/'resultados/comparacion.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
    with (ROOT/'resultados/comparacion.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['design','cells','physical_time_s','solver_wall_s','Co_max','Cd_last_NOT_MEAN','Cd_pressure_last','Cd_viscous_last','yPlus_area_mean','yPlus_p95','layer_coverage_area','classification'])
        for n,s in summary.items():w.writerow([n,s['mesh']['cells'],s['smoke']['physical_end_s'],s['smoke']['wall_seconds'],s['smoke']['Co_max'],s['last_Cd_instantaneous_not_mean'],s['last_Cd_pressure'],s['last_Cd_viscous'],s['yPlus_area']['mean_area'],s['yPlus_area']['p95_area'],s['layer_coverage_area'],'NO_CLASIFICABLE_ARRANQUE'])
    print(json.dumps({n:{'Cd_last':s['last_Cd_instantaneous_not_mean'],'yPlus_area_mean':s['yPlus_area']['mean_area'],'layer_coverage_area':s['layer_coverage_area'],'Co_location':s['courant_limiting_location']} for n,s in summary.items()},indent=2))

if __name__=='__main__':main()
