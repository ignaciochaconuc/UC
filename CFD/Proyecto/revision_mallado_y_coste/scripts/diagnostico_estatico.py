#!/usr/bin/env python3
"""Lee únicamente mallas/campos anteriores; no llama OpenFOAM ni modifica entradas."""
from pathlib import Path
import sys,re,json,csv
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT.parent/'exploracion_geometrias'
sys.path.insert(0,str(SOURCE/'scripts'))
from medir_pared import Reader
from wall_stats import analyze as wall_analyze

def readset(path):
    raw=path.read_bytes();header=re.search(rb'FoamFile\s*\{.*?\}',raw,re.S);body=raw[header.end():]
    m=re.search(rb'\s(\d+)\s*\((.*?)\)',body,re.S);assert m
    ids=np.fromstring(m[2].decode(),sep=' ',dtype=np.int64);assert len(ids)==int(m[1]);return ids

def meshdata(c):
    m=c/'constant/polyMesh';rd=Reader(m/'points');points=rd.array(rd.scalar,3)
    rd=Reader(m/'faces');assert rd.compact;offset=rd.array(rd.label);indices=rd.array(rd.label)
    rd=Reader(m/'owner');owner=rd.array(rd.label);rd=Reader(m/'neighbour');neighbour=rd.array(rd.label)
    nf=len(owner);count=np.diff(offset);fi=np.repeat(np.arange(nf),count);p=points[indices]
    avg=np.add.reduceat(p,offset[:-1],axis=0)/count[:,None]
    nextidx=np.arange(len(indices))+1;nextidx[offset[1:]-1]=offset[:-1]
    nxt=p[nextidx];vec=np.cross(p-avg[fi],nxt-avg[fi])/2
    area=np.add.reduceat(vec,offset[:-1],axis=0);normal=area/np.linalg.norm(area,axis=1)[:,None]
    wt=np.linalg.norm(vec,axis=1);fc=np.add.reduceat(wt[:,None]*(p+nxt+avg[fi])/3,offset[:-1],axis=0)/np.add.reduceat(wt,offset[:-1])[:,None]
    return owner,neighbour,fc,normal

def main():
    summary={}
    for name in 'OABC':
        c=SOURCE/'casos'/name;concave=readset(c/'constant/polyMesh/sets/concaveCells');added=readset(c/'constant/polyMesh/sets/addedCells')
        owner,neighbour,fc,normal=meshdata(c);nc=int(max(owner.max(),neighbour.max())+1)
        # VTK subdivide poliedros: agregar por cellID para no contarlos varias veces.
        rd=vtk.vtkUnstructuredGridReader();rd.SetFileName(str(c/f'VTK/{name}_0.002.vtk'));rd.ReadAllScalarsOn();rd.ReadAllVectorsOn();rd.Update();grid=rd.GetOutput()
        ids=vtk_to_numpy(grid.GetCellData().GetArray('cellID')).astype(int)
        sz=vtk.vtkCellSizeFilter();sz.SetInputData(grid);sz.ComputeVolumeOn();sz.Update();v=vtk_to_numpy(sz.GetOutput().GetCellData().GetArray('Volume'))
        cc=vtk.vtkCellCenters();cc.SetInputData(grid);cc.Update();x=vtk_to_numpy(cc.GetOutput().GetPoints().GetData())
        volumes=np.bincount(ids,weights=v,minlength=nc)
        centers=np.column_stack([np.bincount(ids,weights=v*x[:,j],minlength=nc)/volumes for j in range(3)])
        co_sub=vtk_to_numpy(grid.GetCellData().GetArray('Co'));co=np.zeros(nc);np.maximum.at(co,ids,co_sub)
        boundary=(c/'constant/polyMesh/boundary').read_text();b=re.search(r'(?m)^\s*espejo\s*\{([^}]+)\}',boundary)[1]
        first=int(re.search(r'startFace\s+(\d+)',b)[1]);nw=int(re.search(r'nFaces\s+(\d+)',b)[1]);wallowners=np.unique(owner[first:first+nw])
        # Reproduce el criterio de planos de caras: incluye caras coplanares.
        faces=[[] for _ in range(nc)]
        for i in np.flatnonzero(np.isin(owner,concave)):faces[int(owner[i])].append((i,1))
        for i in np.flatnonzero(np.isin(neighbour,concave)):faces[int(neighbour[i])].append((i,-1))
        rows=[]
        for cell in concave:
            f=np.array([a for a,b in faces[cell]]);sign=np.array([b for a,b in faces[cell]])
            delta=fc[f][None,:,:]-fc[f][:,None,:];dist=np.linalg.norm(delta,axis=2)
            dot=np.einsum('ijk,ik->ij',delta,normal[f]*sign[:,None]);cos=dot/np.maximum(dist,1e-100)
            np.fill_diagonal(cos,-np.inf);ij=np.unravel_index(np.argmax(cos),cos.shape);maxcos=float(cos[ij]);maxdist=float(dot[ij])
            rows.append([int(cell),*centers[cell],float(volumes[cell]),bool(cell in wallowners),bool(cell in added),maxcos,maxdist,float(co[cell])])
        arr=np.asarray(rows);planar=np.abs(arr[:,7])<=1e-5;positive=arr[:,7]>1e-5
        near=(centers[:,0]>-.15)&(centers[:,0]<.05)&(np.hypot(centers[:,1],centers[:,2])<.15)
        wake=(centers[:,0]>=.05)&(centers[:,0]<1.3)&(abs(centers[:,1])<.2)&(abs(centers[:,2])<.2)
        summary[name]=dict(native_cells=nc,concave_set_count=len(concave),concave_percent=100*len(concave)/nc,
            added_cells=len(added),concave_also_added=int(np.isin(concave,added).sum()),concave_adjacent_wall=int(np.isin(concave,wallowners).sum()),
            concave_in_near_body_box=int(near[concave].sum()),concave_in_wake_box=int(wake[concave].sum()),
            face_plane_recomputed=dict(near_coplanar_count=int(planar.sum()),positive_over_1e_5_count=int(positive.sum()),other_count=int((~planar&~positive).sum()),
                max_cos=float(arr[:,7].max()),max_positive_distance_m=float(arr[:,8].max()),
                note='Centros/normales recalculados en doble precisión. El test oficial también marca caras coplanares: producto escalar > -1e-6. Umbral diagnóstico 1e-5, no sustituye checkMesh.'),
            volumes=dict(min_m3=float(volumes.min()),concave_min_m3=float(volumes[concave].min())),
            notes='Centros agregados por volumen de la subdivisión VTK y cellID nativo. Cajas son localizadores geométricos, no atribución causal.')
        with (ROOT/f'resultados/{name}_concavidad.csv').open('x',newline='') as f:
            w=csv.writer(f);w.writerow(['cell_id','x_m','y_m','z_m','volume_m3','wall_adjacent','in_addedCells','max_plane_cos','plane_distance_m','Co_final']);w.writerows(rows)
        layer,xyz,la=wall_analyze(c/'VTK/espejo/espejo_0.vtk');yp,xy,ya=wall_analyze(c/'VTK/espejo/espejo_0.002.vtk');assert np.allclose(xyz,xy)
        area=la['Area'];layers=la['nSurfaceLayers'];yplus=ya['yPlus']
        regions={}
        for label,mask in [('frente',xyz[:,0]<-.02),('borde', (xyz[:,0]>=-.02)&(xyz[:,0]<-1e-7)),('posterior',xyz[:,0]>=-1e-7)]:
            if mask.any():regions[label]=dict(area_m2=float(area[mask].sum()),coverage=float(area[mask&(layers>=1)].sum()/area[mask].sum()),
                yplus_mean=float(np.average(yplus[mask],weights=area[mask])),area_yplus_above300=float(area[mask&(yplus>300)].sum()/area[mask].sum()))
        summary[name]['wall_regions']=regions
        with (ROOT/f'resultados/{name}_pared.csv').open('x',newline='') as f:
            w=csv.writer(f);w.writerow(['x_m','y_m','z_m','area_m2','layers','yPlus']);w.writerows([*p,a,l,y] for p,a,l,y in zip(xyz,area,layers,yplus))
        print(name,json.dumps(summary[name]),flush=True)
    (ROOT/'resultados/diagnostico_estatico.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':main()
