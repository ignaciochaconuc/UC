#!/usr/bin/env python3
"""Solo lectura de geometría/sets/VTK existentes; no llama utilidades OpenFOAM."""
from pathlib import Path
import sys,json,csv,re
import numpy as np
from scipy.spatial import ConvexHull
import vtk
from vtk.util.numpy_support import vtk_to_numpy
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];CASE=ROOT/'caso_B'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader
sys.path.insert(0,str(PROJECT/'revision_mallado_y_coste/scripts'))
from diagnostico_estatico import readset,meshdata

def native_vtk():
    rd=vtk.vtkUnstructuredGridReader();rd.SetFileName(str(CASE/'VTK/caso_B_0.vtk'));rd.ReadAllScalarsOn();rd.Update();g=rd.GetOutput()
    ids=vtk_to_numpy(g.GetCellData().GetArray('cellID')).astype(int);nc=int(ids.max()+1)
    sf=vtk.vtkCellSizeFilter();sf.SetInputData(g);sf.ComputeVolumeOn();sf.Update();v=vtk_to_numpy(sf.GetOutput().GetCellData().GetArray('Volume'))
    cc=vtk.vtkCellCenters();cc.SetInputData(g);cc.Update();xyz=vtk_to_numpy(cc.GetOutput().GetPoints().GetData())
    vol=np.bincount(ids,weights=v,minlength=nc);centers=np.column_stack([np.bincount(ids,weights=v*xyz[:,i],minlength=nc)/vol for i in range(3)])
    return centers,vol

def cylinder_components(xyz):
    x=xyz[:,0];r=np.hypot(xyz[:,1],xyz[:,2]);a=-.025;b=.015;R=.095
    side=np.hypot(x-np.clip(x,a,b),r-R)
    up=np.hypot(x-a,np.maximum(r-R,0));down=np.hypot(x-b,np.maximum(r-R,0))
    distances=np.column_stack([side,up,down]);part=distances.argmin(axis=1)
    return part,distances.min(axis=1)

def main():
    owner,neighbour,fc,normal=meshdata(CASE);nc=int(max(owner.max(),neighbour.max())+1)
    rd=Reader(CASE/'constant/polyMesh/points');points=rd.array(rd.scalar,3)
    rd=Reader(CASE/'constant/polyMesh/faces');offset=rd.array(rd.label);indices=rd.array(rd.label)
    rd=Reader(CASE/'constant/polyMesh/cellLevel');level=rd.array(rd.label);assert len(level)==nc
    flagged=readset(CASE/'constant/polyMesh/sets/concaveCells');added=readset(CASE/'constant/polyMesh/sets/addedCells')
    centers,volumes=native_vtk();assert len(centers)==nc
    is_added=np.zeros(nc,bool);is_added[added]=True
    jumps=level[owner[:len(neighbour)]]!=level[neighbour]
    interface=np.zeros(nc,bool);interface[owner[:len(neighbour)][jumps]]=True;interface[neighbour[jumps]]=True
    interface_ring=interface.copy();touch=interface[owner[:len(neighbour)]]|interface[neighbour];interface_ring[owner[:len(neighbour)][touch]]=True;interface_ring[neighbour[touch]]=True
    neighbour_added=np.zeros(nc,bool);touch=is_added[owner[:len(neighbour)]]|is_added[neighbour];neighbour_added[owner[:len(neighbour)][touch]]=True;neighbour_added[neighbour[touch]]=True
    boundary=(CASE/'constant/polyMesh/boundary').read_text();wall_owners={}
    for name,block in re.findall(r'(?m)^\s*(espejo\w*)\s*\{([^}]+)\}',boundary):
        first=int(re.search(r'startFace\s+(\d+)',block)[1]);n=int(re.search(r'nFaces\s+(\d+)',block)[1]);wall_owners[name]=set(map(int,owner[first:first+n]))
    curve_wall=np.array([int(i) in wall_owners['espejo_frente'] for i in flagged]);rear_wall=np.array([int(i) in wall_owners['espejo_posterior'] for i in flagged])
    faces={int(i):[] for i in flagged}
    for f in np.flatnonzero(np.isin(owner,flagged)):faces[int(owner[f])].append((int(f),1))
    for f in np.flatnonzero(np.isin(neighbour,flagged)):faces[int(neighbour[f])].append((int(f),-1))
    stl=vtk.vtkSTLReader();stl.SetFileName(str(CASE/'constant/geometry/espejo_regiones.stl'));stl.Update()
    locator=vtk.vtkStaticCellLocator();locator.SetDataSet(stl.GetOutput());locator.BuildLocator()
    rows=[]
    for index,cell in enumerate(flagged):
        entries=faces[int(cell)];ff=np.array([f for f,sign in entries]);sign=np.array([s for f,s in entries]);ff_normal=normal[ff]*sign[:,None]
        face_points=[points[indices[offset[f]:offset[f+1]]] for f in ff]
        vertex_ids=np.unique(np.concatenate([indices[offset[f]:offset[f+1]] for f in ff]));vertices=points[vertex_ids];ref=vertices.mean(axis=0);scale=np.linalg.norm(np.ptp(vertices,axis=0))
        delta=fc[ff][None,:,:]-fc[ff][:,None,:];dot=np.einsum('ijk,ik->ij',delta,ff_normal);cos=dot/np.maximum(np.linalg.norm(delta,axis=2),1e-100);np.fill_diagonal(cos,-np.inf);ij=np.unravel_index(np.argmax(cos),cos.shape)
        warp=np.array([np.max(abs((p-fc[f])@n)) for p,f,n in zip(face_points,ff,ff_normal)])
        vertex_side=np.array([((vertices-fc[f])@n).max() for f,n in zip(ff,ff_normal)])
        planar=warp<=max(1e-11,scale*1e-6)
        planar_support_violation=bool(np.any(planar & (vertex_side>max(1e-10,scale*1e-7))))
        hull=ConvexHull(vertices);volume=0.;moment=np.zeros(3)
        for p,f,s in zip(face_points,ff,sign):
            p0=p-ref;p1=np.roll(p0,-1,axis=0);tv=s*np.einsum('j,ij->i',fc[f]-ref,np.cross(p0,p1))/6
            volume+=tv.sum();moment+=(tv[:,None]*(fc[f]-ref+p0+p1)/4).sum(axis=0)
        assert volume>0 and hull.volume>0
        vtk_center=centers[cell].copy();centers[cell]=ref+moment/volume
        deficit=max(0.,float((hull.volume-volume)/hull.volume))
        closest=[0.,0.,0.];cid=vtk.reference(0);sid=vtk.reference(0);d2=vtk.reference(0.)
        locator.FindClosestPoint(centers[cell],closest,cid,sid,d2);distance=np.sqrt(float(d2));nearx=closest[0]
        nearpart='curva' if nearx<-.02 else 'borde' if nearx<-1e-7 else 'tapa'
        location=nearpart if distance<=.01 else 'volumen_exterior_d_mayor10mm'
        if is_added[cell]:association='capas_addedCells'
        elif interface[cell]:association='interfaz_niveles_directa_sin_capas'
        elif interface_ring[cell]:association='primer_anillo_interfaz_sin_capas'
        else:association='sin_asociacion_directa_a_niveles'
        rows.append(dict(cell_id=int(cell),x_m=float(centers[cell,0]),y_m=float(centers[cell,1]),z_m=float(centers[cell,2]),radius_m=float(np.hypot(*centers[cell,1:])),
            level=int(level[cell]),added=bool(is_added[cell]),neighbour_added=bool(neighbour_added[cell]),direct_level_transition=bool(interface[cell]),one_ring_transition=bool(interface_ring[cell]),
            curved_wall_adjacent=bool(curve_wall[index]),rear_wall_adjacent=bool(rear_wall[index]),nearest_surface_part=nearpart,distance_surface_m=float(distance),location=location,association=association,
            max_plane_cos=float(cos[ij]),witness_plane_distance_m=float(dot[ij]),witness_face_warp_m=float(warp[ij[0]]),max_face_warp_m=float(warp.max()),
            planar_support_violation=planar_support_violation,hull_volume_deficit_fraction=deficit,
            native_volume_fan_m3=float(volume),vtk_volume_relative_difference=float(abs(volume-volumes[cell])/volume),VTK_center_difference_m=float(np.linalg.norm(centers[cell]-vtk_center)),
            volume_m3=float(volumes[cell]),cell_size_m=float(scale),n_faces=len(ff),n_vertices=len(vertices)))
        if index%2000==0:print('celdas analizadas',index,flush=True)
    with (ROOT/'resultados/celdas_localizadas.csv').open('x',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    def counts(key):
        vals=sorted(set(v[key] for v in rows));return {str(k):sum(v[key]==k for v in rows) for k in vals}
    def count(mask):return dict(count=int(mask.sum()),percent_of_flagged=100*float(mask.mean()))
    added_mask=is_added[flagged];direct=interface[flagged];ring=interface_ring[flagged]
    deficit=np.array([v['hull_volume_deficit_fraction'] for v in rows]);positive=np.array([v['max_plane_cos']>1e-5 for v in rows]);support=np.array([v['planar_support_violation'] for v in rows]);warp=np.array([v['max_face_warp_m']/v['cell_size_m'] for v in rows])
    geometric=dict(plane_positive=count(positive),plane_near_coplanar=count(~positive),planar_support_violation=count(support),
        volume_deficit_bins={name:count(mask) for name,mask in [('le_1e-8',deficit<=1e-8),('1e-8_to_1e-5',(deficit>1e-8)&(deficit<=1e-5)),('1e-5_to_1e-3',(deficit>1e-5)&(deficit<=1e-3)),('gt_1e-3',deficit>1e-3)]},
        positive_plane_but_deficit_le_1e_minus8=count(positive&(deficit<=1e-8)),near_coplanar_and_deficit_le_1e_minus8=count(~positive&(deficit<=1e-8)),
        deficit_percentiles={str(p):float(np.quantile(deficit,p)) for p in [0,.5,.9,.95,.99,1]},
        relative_warp_percentiles={str(p):float(np.quantile(warp,p)) for p in [.5,.95,.99,1]},max_VTK_vs_native_volume_relative_error=max(v['vtk_volume_relative_difference'] for v in rows),
        VTK_vs_native_volume_relative_error_percentiles={str(p):float(np.quantile([v['vtk_volume_relative_difference'] for v in rows],p)) for p in [.5,.95,.99,1]},
        max_VTK_vs_native_center_difference_m=max(v['VTK_center_difference_m'] for v in rows),
        interpretation='Volumen nativo con abanico por centro de cara y vértices. Déficit frente a envolvente convexa depende de esa representación de caras no planas. Test de soporte en cara plana aporta evidencia independiente. Umbrales descriptivos, no límites de aceptación CFD.')
    component,distance=cylinder_components(centers);names=['lateral','disco_aguas_arriba','disco_aguas_abajo'];n5=level==5
    comp_stats={label:dict(all_level5_count=int((n5&(component==i)).sum()),flagged_level5_count=int((n5[flagged]&(component[flagged]==i)).sum()),all_level5_in_4mm_count=int((n5&(component==i)&(distance<=.004)).sum())) for i,label in enumerate(names)}
    summary=dict(native_cells=nc,flagged_cells=len(flagged),location_counts=counts('location'),nearest_surface_counts_all=counts('nearest_surface_part'),association_partition=counts('association'),
        layer_count=count(added_mask),nonlayer_count=count(~added_mask),direct_transition=count(direct),nonlayer_direct_transition=count(~added_mask&direct),
        nonlayer_transition_one_ring=count(~added_mask&ring),neighbour_added_nonlayer=count(~added_mask&neighbour_added[flagged]),curved_wall_adjacent=count(curve_wall),rear_wall_adjacent=count(rear_wall),
        level_counts_all={str(i):int((level==i).sum()) for i in np.unique(level)},level_counts_flagged=counts('level'),geometry=geometric,
        distance_surface_percentiles_m={str(p):float(np.quantile([v['distance_surface_m'] for v in rows],p)) for p in [0,.25,.5,.75,.95,1]},
        historical_cylinder_overlap=dict(level5_total=int(n5.sum()),nearest_component=comp_stats,note='Solapamiento con cilindro auxiliar histórico del ensayo 01, que NO es el auxiliar actual. Distancia a superficie del cilindro finito, incluidos discos. Asignación por componente más próxima; no prueba que cada celda haya sido creada únicamente por ese criterio. Snappy añade buffers y las capas heredan niveles.'),
        no_mesh_generation=True,no_CFD=True)
    (ROOT/'resultados/diagnostico.json').write_text(json.dumps(summary,indent=2)+'\n')
    # Comparación geométrica de dos selecciones auxiliares, sin modificar ninguna entrada.
    x=centers[:,0];radius=np.hypot(centers[:,1],centers[:,2]);torus_distance=np.hypot(x+.005,radius-.095)
    auxiliary=dict(current_level5_total=int(n5.sum()),current_level5_within_tube12mm=int((n5&(torus_distance<=.012)).sum()),current_level5_outside_tube12mm=int((n5&(torus_distance>.012)).sum()),
        all_centers_within_tube12mm=int((torus_distance<=.012).sum()),note='Conteo sobre malla existente, no pronóstico de ahorro: una malla nueva cambiará buffers, posiciones y capas. Tubo alrededor del círculo x=-.005,r=.095, radio .012 m.')
    (ROOT/'resultados/seleccion_auxiliar.json').write_text(json.dumps(auxiliary,indent=2)+'\n')
    print(json.dumps(summary,indent=2));print(json.dumps(auxiliary,indent=2))
if __name__=='__main__':main()
