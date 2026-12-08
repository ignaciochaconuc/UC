#!/usr/bin/env python3
"""Compara mallas y campos de capas existentes. Sin generación de malla ni CFD."""
from pathlib import Path
import sys,re,json,csv
import numpy as np
import vtk
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];OLD=PROJECT/'exploracion_geometrias/casos/B';NEW=ROOT/'caso_B'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from wall_stats import analyze as wall_analyze,summarize
from medir_pared import measure,Reader
sys.path.insert(0,str(PROJECT/'revision_mallado_y_coste/scripts'))
from diagnostico_estatico import meshdata,readset
NUM=r'([-+]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?)'
def parse(case):
    standard=(case/'logs/checkMesh.log').read_text();extended=(case/'logs/checkExtended.log').read_text();quality=(case/'logs/checkQuality.log').read_text()
    def get(p,text=extended):
        m=re.search(p,text);return float(m[1]) if m else None
    return dict(cells=int(get(r'cells:\s*'+NUM)),points=int(get(r'points:\s*'+NUM)),
        wall_faces={n:int(v) for n,v in re.findall(r'^\s*(espejo\w*)\s+(\d+)\s+\d+\s+ok',extended,re.M)},
        non_orth_max_deg=get('non-orthogonality Max: '+NUM),non_orth_mean_deg=get('non-orthogonality Max: '+NUM+' average: '+NUM),
        skewness_max=get('Max skewness = '+NUM),aspect_ratio_max=get('Max aspect ratio = '+NUM),
        min_volume_m3=get('Min volume = '+NUM),min_face_area_m2=get('Minimum face area = '+NUM),
        min_cell_determinant=get(r'Cell determinant .*?minimum: '+NUM),min_face_weight=get('Face interpolation weight : minimum: '+NUM),
        min_volume_ratio=get('Face volume ratio : minimum: '+NUM),min_face_flatness=get(r'Face flatness .*?: min = '+NUM),
        concave_cells=int(get(r'Concave cells .*?number of cells: '+NUM) or 0),
        concave_faces=int(get('There are '+NUM+' faces with concave angles') or 0),
        standard_pass='Mesh OK.' in standard,configured_pass='Mesh OK.' in quality,extended_pass='Mesh OK.' in extended,
        face_tets_pass='Face tets OK.' in extended,volumes_pass='Cell volumes OK.' in extended,pyramids_pass='Face pyramids OK.' in extended,
        extended_flags=[s.strip() for s in extended.splitlines() if '***' in s])

def classify_concavity(case):
    path=case/'constant/polyMesh/sets/concaveCells'
    if not path.exists():return dict(count=0,positive_count=0,near_coplanar_count=0)
    ids=readset(path);owner,neighbour,fc,normal=meshdata(case);nc=int(max(owner.max(),neighbour.max())+1);faces=[[] for _ in range(nc)]
    for i in np.flatnonzero(np.isin(owner,ids)):faces[int(owner[i])].append((i,1))
    for i in np.flatnonzero(np.isin(neighbour,ids)):faces[int(neighbour[i])].append((i,-1))
    data=[]
    for cell in ids:
        f=np.array([i for i,s in faces[cell]]);sign=np.array([s for i,s in faces[cell]])
        delta=fc[f][None,:,:]-fc[f][:,None,:];dot=np.einsum('ijk,ik->ij',delta,normal[f]*sign[:,None]);cos=dot/np.maximum(np.linalg.norm(delta,axis=2),1e-100);np.fill_diagonal(cos,-np.inf)
        ij=np.unravel_index(np.argmax(cos),cos.shape);data.append([int(cell),float(cos[ij]),float(dot[ij])])
    a=np.asarray(data)
    with (ROOT/'resultados/concavidad_nueva.csv').open('x',newline='') as out:
        w=csv.writer(out);w.writerow(['cell_id','max_plane_cos','plane_distance_m']);w.writerows(data)
    added=readset(case/'constant/polyMesh/sets/addedCells')
    b=(case/'constant/polyMesh/boundary').read_text();wallowners=[]
    for patch,block in re.findall(r'(?m)^\s*(espejo\w*)\s*\{([^}]+)\}',b):
        first=int(re.search(r'startFace\s+(\d+)',block)[1]);nf=int(re.search(r'nFaces\s+(\d+)',block)[1]);wallowners.extend(owner[first:first+nf])
    return dict(count=len(ids),positive_count=int((a[:,1]>1e-5).sum()),near_coplanar_count=int((abs(a[:,1])<=1e-5).sum()),max_cos=float(a[:,1].max()),max_distance_m=float(a[:,2].max()),also_in_addedCells=int(np.isin(ids,added).sum()),wall_adjacent=int(np.isin(ids,wallowners).sum()),note='Clasificación auxiliar; no sustituye el criterio checkMesh.')

def layer_data(case,old=False):
    nfront=None
    if old:path=case/'VTK/espejo/espejo_0.vtk'
    else:
        append=vtk.vtkAppendPolyData();readers=[]
        for n in ['espejo_frente','espejo_posterior']:
            r=vtk.vtkPolyDataReader();r.SetFileName(str(case/f'VTK/{n}/{n}_0.vtk'));r.ReadAllScalarsOn();r.ReadAllVectorsOn();r.Update();assert r.GetOutput().GetNumberOfCells()>0
            append.AddInputData(r.GetOutput());readers.append(r)
            if n=='espejo_frente':nfront=r.GetOutput().GetNumberOfCells()
        append.Update();path=ROOT/'resultados/pared_nueva.vtk';w=vtk.vtkPolyDataWriter();w.SetFileName(str(path));w.SetInputData(append.GetOutput());w.Write()
    result,xyz,arrays=wall_analyze(path)
    regions={};area=arrays['Area'];layers=arrays['nSurfaceLayers']
    rear=xyz[:,0]>=-1e-7 if old else np.arange(len(area))>=nfront
    for label,mask in [('total',np.ones(len(area),dtype=bool)),('superficie_frontal_curva',~rear),('frente_x_menor_menos20mm',xyz[:,0]<-.02),('banda_posterior',(xyz[:,0]>=-.02)&~rear),('cara_posterior',rear)]:
        a=area[mask];l=layers[mask];regions[label]=dict(area_m2=float(a.sum()),coverage=float(a[l>=1].sum()/a.sum()),three_layers=float(a[l==3].sum()/a.sum()),mean_layers_area=float(np.average(l,weights=a)),
            histogram_area={str(i):float(a[l==i].sum()/a.sum()) for i in range(4)})
    arrays['region_posterior']=rear
    return dict(regions=regions,raw_wall_stats=result,region_definition='Nueva: patches explícitos; anterior: tapa por x≈0, único patch'),xyz,arrays

def main():
    oldq=parse(OLD);newq=parse(NEW)
    # El promedio se captura como segundo grupo, no como el máximo.
    for case,q in [(OLD,oldq),(NEW,newq)]:
        m=re.search('non-orthogonality Max: '+NUM+' average: '+NUM,(case/'logs/checkExtended.log').read_text());q['non_orth_mean_deg']=float(m[2])
    old_layers,oldxyz,oldarr=layer_data(OLD,True);new_layers,newxyz,newarr=layer_data(NEW)
    distance,rows=measure(NEW)
    (ROOT/'resultados/distancias_nuevas.json').write_text(json.dumps(distance,indent=2)+'\n')
    np.savetxt(ROOT/'resultados/distancias_nuevas.csv',rows,delimiter=',',header='face_id,owner_id,x_m,y_m,z_m,area_m2,center_distance_m,normal_span_m')
    old_dist=json.loads((PROJECT/'exploracion_geometrias/resultados/B/wall_distance.json').read_text())
    regions={}
    boundary=(NEW/'constant/polyMesh/boundary').read_text();block=re.search(r'espejo_posterior\s*\{([^}]+)\}',boundary)[1]
    first=int(re.search(r'startFace\s+(\d+)',block)[1]);nf=int(re.search(r'nFaces\s+(\d+)',block)[1]);rear=(rows[:,0]>=first)&(rows[:,0]<first+nf)
    for label,mask in [('total',np.ones(len(rows),bool)),('superficie_frontal_curva',~rear),('frente_x_menor_menos20mm',rows[:,2]<-.02),('banda_posterior',(rows[:,2]>=-.02)&~rear),('cara_posterior',rear)]:
        regions[label]=dict(center_distance_m=summarize(rows[mask,6],rows[mask,5]),normal_span_m=summarize(rows[mask,7],rows[mask,5]))
    rp=Reader(NEW/'constant/polyMesh/points');points=rp.array(rp.scalar,3);rf=Reader(NEW/'constant/polyMesh/faces');offsets=rf.array(rf.label);indices=rf.array(rf.label)
    rear_points=np.unique(indices[offsets[first]:offsets[first+nf]]);x=points[rear_points,0]
    rear_fidelity=dict(point_x_min_m=float(x.min()),point_x_max_m=float(x.max()),max_deviation_from_plane_x0_m=float(abs(x).max()),point_count=len(x),note='La superficie STL sigue plana; estos son errores discretos de snap en el patch de malla.')
    concavity=classify_concavity(NEW)
    summary=dict(old_quality=oldq,new_quality=newq,old_layers=old_layers,new_layers=new_layers,new_distance_regions=regions,
        old_distance=old_dist,new_concavity=concavity,rear_patch_fidelity=rear_fidelity,requested_layers=3,nominal_first_cell_thickness_m=.00045,nominal_first_center_distance_m=.000225,
        new_yPlus=None,CFD_executed=False,geometry_modified=False)
    (ROOT/'resultados/comparacion.json').write_text(json.dumps(summary,indent=2)+'\n')
    # Figuras con escalas comunes; el radio proyecta las distintas posiciones azimutales.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm
    cmap=plt.get_cmap('viridis',4);norm=BoundaryNorm([-.5,.5,1.5,2.5,3.5],4)
    for flat,name in [(False,'capas_perfil'),(True,'capas_cara_posterior')]:
        fig,axes=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
        for label,xyz,arr,ax in [('Anterior',oldxyz,oldarr,axes[0]),('Nueva',newxyz,newarr,axes[1])]:
            mask=arr['region_posterior'] if flat else np.ones(len(xyz),bool)
            x=xyz[mask,1]*1000 if flat else xyz[mask,0]*1000;y=xyz[mask,2]*1000 if flat else np.hypot(xyz[mask,1],xyz[mask,2])*1000
            im=ax.scatter(x,y,c=arr['nSurfaceLayers'][mask],s=5,cmap=cmap,norm=norm);ax.set(title=label,xlabel='y [mm]' if flat else 'x [mm]',ylabel='z [mm]' if flat else 'Radio [mm]')
            if flat:ax.set(aspect='equal',xlim=(-100,100),ylim=(-100,100))
        fig.colorbar(im,ax=list(axes),ticks=[0,1,2,3],label='Capas obtenidas (solicitadas: 3)')
        for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=180,bbox_inches='tight')
        plt.close(fig)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
