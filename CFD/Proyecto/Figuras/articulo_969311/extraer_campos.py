#!/usr/bin/env pvpython
"""Sólo lectura OpenFOAM mediante ParaView: medias, corte y superficie reales.
No ejecuta utilidades OpenFOAM, no realiza CFD ni reconstruye medias temporales.
"""
from pathlib import Path
import argparse,gzip,json,re,hashlib
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy,numpy_to_vtk
from paraview.simple import OpenFOAMReader
from paraview import servermanager
CASES={'O':('O_969200',100000),'B':('B_969274',99522)}
def text(path):return gzip.decompress(path.read_bytes()).decode() if path.suffix=='.gz' else path.read_text()
def leaves(data):
    if data.IsA('vtkMultiBlockDataSet'):
        for i in range(data.GetNumberOfBlocks()):
            block=data.GetBlock(i)
            if block is not None:
                name=data.GetMetaData(i).Get(vtk.vtkCompositeDataSet.NAME())
                if block.IsA('vtkMultiBlockDataSet'):yield from leaves(block)
                else:yield name,block
def triangles(poly):
    ft=vtk.vtkTriangleFilter();ft.SetInputData(poly);ft.Update();p=ft.GetOutput()
    data=vtk_to_numpy(p.GetPolys().GetData()).reshape(-1,4);assert (data[:,0]==3).all()
    return p,data[:,1:].copy()
def save_npz(path,**data):
    with path.open('xb') as f:np.savez_compressed(f,**data)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fuentes',type=Path,required=True,help='Directorio que contiene casos/O_969200 y casos/B_969274');parser.add_argument('--salida',type=Path,required=True);args=parser.parse_args();args.salida.mkdir(parents=True,exist_ok=True)
    info={};roi=(-.20,1.20,-.25,.25)
    for design,(case,ncells) in CASES.items():
        root=args.fuentes/'casos'/case
        props=text(root/'0.3/uniform/functionObjects/functionObjectProperties.gz');mon=text(root/'system/monitores');meta=json.loads((root/'caso.json').read_text())
        assert meta['celdas_finales']==ncells and meta['fin_s']==.3 and meta['promedios_desde_s']==.2
        assert 'timeStart 0.20;' in mon and 'base time;' in mon
        accumulation={}
        for field in ['U','p']:
            m=re.search(r'\bmedias\s*\{.*?\b'+field+r'\s*\{\s*totalIter\s+(\d+);\s*totalTime\s+([^;]+);',props,re.S);assert m,field
            accumulation[field]=dict(totalIter=int(m[1]),totalTime_s=float(m[2]));assert .099< float(m[2])<.101
        for field,dim in [('UMean','0 1 -1 0 0 0 0'),('pMean','0 2 -2 0 0 0 0')]:
            data=text(root/f'0.3/{field}.gz');assert re.search(r'dimensions\s*\[\s*'+dim+r'\s*\]',data)
        assert re.search(r'salida\s*\{\s*type fixedValue; value uniform 0;',text(root/'0/p'))
        marker=root/'lectura.foam'
        if not marker.exists():marker.touch(exist_ok=False)
        r=OpenFOAMReader(FileName=str(marker));r.Decomposepolyhedra=0;r.Createcelltopointfiltereddata=0
        r.MeshRegions=['internalMesh','patch/espejo','patch/entrada','patch/salida'];r.CellArrays=['UMean','pMean'];r.UpdatePipeline(time=.3)
        blocks=dict(leaves(servermanager.Fetch(r)));volume=blocks['internalMesh'];wall=blocks['espejo'];exit_patch=blocks['salida'];entry=blocks['entrada']
        assert volume.GetNumberOfCells()==ncells,(case,volume.GetNumberOfCells())
        u=vtk_to_numpy(volume.GetCellData().GetArray('UMean'));p=vtk_to_numpy(volume.GetCellData().GetArray('pMean'));assert np.isfinite(u).all() and np.isfinite(p).all()
        exit_p=vtk_to_numpy(exit_patch.GetCellData().GetArray('pMean'));assert np.max(abs(exit_p))<1e-9
        entry_u=vtk_to_numpy(entry.GetCellData().GetArray('UMean'));print('Entrada leída:',entry_u[0].tolist(),'tipo',entry_u.dtype,'error',float(np.max(abs(entry_u-np.array([41.67,0,0])))),flush=True);assert np.max(abs(entry_u-np.array([41.67,0,0])))<1e-5
        # Explicit interpolation from native finite-volume cells to points; no polyhedral subdivision.
        cp=vtk.vtkCellDataToPointData();cp.SetInputData(volume);cp.PassCellDataOn();cp.Update()
        plane=vtk.vtkPlane();plane.SetOrigin(0,0,0);plane.SetNormal(0,1,0)
        cut=vtk.vtkCutter();cut.SetInputData(cp.GetOutput());cut.SetCutFunction(plane);cut.Update();sl,tri=triangles(cut.GetOutput())
        points=vtk_to_numpy(sl.GetPoints().GetData()).copy();mean=vtk_to_numpy(sl.GetPointData().GetArray('UMean')).copy();assert np.isfinite(mean).all();assert np.max(abs(points[:,1]))<1e-7
        speed=np.linalg.norm(mean,axis=1)
        # Extract the real mesh-wall intersection as a closed polygon (no idealized hemisphere).
        wcut=vtk.vtkCutter();wcut.SetInputData(wall);wcut.SetCutFunction(plane);wcut.Update();clean=vtk.vtkCleanPolyData();clean.SetInputConnection(wcut.GetOutputPort());clean.Update();strip=vtk.vtkStripper();strip.SetInputConnection(clean.GetOutputPort());strip.JoinContiguousSegmentsOn();strip.Update();boundary=strip.GetOutput()
        paths=[];ids=vtk.vtkIdList();lines=boundary.GetLines();lines.InitTraversal()
        while lines.GetNextCell(ids):paths.append(np.array([boundary.GetPoint(ids.GetId(j)) for j in range(ids.GetNumberOfIds())]))
        assert len(paths)==1,(case,len(paths));body=paths[0];assert np.linalg.norm(body[0]-body[-1])<1e-7
        # Scalar clipping of the interpolated mean flow defines Ux<0 only within the stated ROI.
        array=numpy_to_vtk(mean[:,0].copy(),deep=True);array.SetName('UxMean');sl.GetPointData().AddArray(array);sl.GetPointData().SetActiveScalars('UxMean')
        neg=vtk.vtkClipPolyData();neg.SetInputData(sl);neg.SetValue(0);neg.InsideOutOn();neg.Update()
        box=vtk.vtkBox();box.SetBounds(0,roi[1],-1e-4,1e-4,roi[2],roi[3]);clip=vtk.vtkClipPolyData();clip.SetInputConnection(neg.GetOutputPort());clip.SetClipFunction(box);clip.InsideOutOn();clip.Update();negpoly,nt=triangles(clip.GetOutput())
        if negpoly.GetNumberOfPoints():
            nv=vtk_to_numpy(negpoly.GetPoints().GetData());q=nv[nt];negarea=float(np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).sum()/2);negxmax=float(nv[:,0].max())
        else:negarea=0.;negxmax=None
        wallpoints=vtk_to_numpy(wall.GetPoints().GetData()).copy();wp=vtk_to_numpy(wall.GetCellData().GetArray('pMean')).copy();surface_cp=wp/(.5*41.67**2)
        offsets=[0];indices=[]
        for i in range(wall.GetNumberOfCells()):
            cell=wall.GetCell(i);indices.extend(cell.GetPointId(j) for j in range(cell.GetNumberOfPoints()));offsets.append(len(indices))
        save_npz(args.salida/f'{design}_corte.npz',points=points,triangles=tri,UMean=mean,speed=speed,body=body)
        save_npz(args.salida/f'{design}_pared.npz',points=wallpoints,offsets=np.array(offsets),indices=np.array(indices),pMean_kinematic=wp,Cp=surface_cp)
        inputs=['caso.json','system/controlDict','system/monitores','0/p','0/U','0.3/UMean.gz','0.3/pMean.gz','0.3/uniform/functionObjects/functionObjectProperties.gz','constant/polyMesh/points','constant/polyMesh/faces','constant/polyMesh/owner','constant/polyMesh/neighbour','constant/polyMesh/boundary']
        info[design]=dict(case=case,cells=ncells,time_s=.3,nominal_averaging_interval_s=[.2,.3],accumulation=accumulation,wall_faces=wall.GetNumberOfCells(),wall_bounds_m=list(wall.GetBounds()),volume_bounds_m=list(volume.GetBounds()),UMean_cell_minmax=[u.min(axis=0).tolist(),u.max(axis=0).tolist()],surface_Cp_range=[float(surface_cp.min()),float(surface_cp.max())],reference_pressure_kinematic=0,reference_velocity_m_s=41.67,exit_pMean_abs_max=float(abs(exit_p).max()),entry_UMean_m_s=entry_u[0].tolist(),cut_plane='Y=0',ROI_xz_m=roi,interpolated_negative_Ux_area_in_ROI_m2=negarea,interpolated_negative_Ux_xmax_m=negxmax,sources_sha256={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in inputs})
        print(case,info[design]['cells'],'Cp',info[design]['surface_Cp_range'],'recirculation',negarea,negxmax,flush=True)
    a=np.array(info['O']['wall_bounds_m']);b=np.array(info['B']['wall_bounds_m']);assert abs((b[5]-b[4])/(a[5]-a[4])-.6)<1e-4
    with (args.salida/'metadatos.json').open('x') as f:json.dump(info,f,indent=2)
if __name__=='__main__':main()
