"""Ejecutar con pvpython: exporta cortes y campos de pared para gráficos sin pantalla."""
from paraview.simple import OpenFOAMReader
from paraview import servermanager
from vtk.util.numpy_support import vtk_to_numpy
import vtk, numpy as np, sys, json
from pathlib import Path
case=Path(sys.argv[1]).resolve();out=case/'diagnostico';out.mkdir(exist_ok=True)
r=OpenFOAMReader(FileName=str(case/'espejo.foam'));r.SkipZeroTime=0;r.UpdatePipeline()
r.MeshRegions=['internalMesh','patch/espejo'];r.CellArrays=r.CellArrays.Available
times=list(r.TimestepValues); print('tiempos',times,'fields',r.CellArrays.Available)
summary={}
def blocks(obj):
 if obj.IsA('vtkMultiBlockDataSet'):
  for i in range(obj.GetNumberOfBlocks()):
   child=obj.GetBlock(i)
   if child:
    yield from blocks(child)
 else: yield obj
for t in sorted(set([times[0],times[-1]])):
 r.UpdatePipeline(t);d=servermanager.Fetch(r)
 for b in blocks(d):
  if b.GetNumberOfCells()==0:continue
  if b.GetBounds()[0]>-.11:  # mirror patch
   size=vtk.vtkCellSizeFilter();size.SetInputData(b);size.ComputeAreaOn();size.Update();wall=size.GetOutput()
   centers=vtk.vtkCellCenters();centers.SetInputData(wall);centers.Update();xyz=vtk_to_numpy(centers.GetOutput().GetPoints().GetData())
   a={wall.GetCellData().GetArrayName(i):vtk_to_numpy(wall.GetCellData().GetArray(i)) for i in range(wall.GetCellData().GetNumberOfArrays())}
   np.savez(out/('pared_%g.npz'%t),xyz=xyz,**a)
   for field in ['yPlus','nSurfaceLayers','thickness','thicknessFraction']:
    if field in a:
     v=a[field];areas=a['Area'];summary['%g_%s'%(t,field)]={'min':float(v.min()),'max':float(v.max()),'media_caras':float(v.mean()),'media_area':float(np.average(v,weights=areas)),'area_total':float(areas.sum())}
     if field=='nSurfaceLayers':summary['capas_cobertura']={str(int(n)):dict(caras=int((v==n).sum()),fraccion_area=float(areas[v==n].sum()/areas.sum())) for n in np.unique(v)}
     if field=='yPlus':summary['yPlus_fracciones_area']={str(n):float(areas[v<=n].sum()/areas.sum()) for n in [1,2,5,30]}
  else:
   plane=vtk.vtkPlane();plane.SetNormal(0,1,0);plane.SetOrigin(0,0,0)
   cut=vtk.vtkCutter();cut.SetInputData(b);cut.SetCutFunction(plane);cut.Update();s=cut.GetOutput()
   # Triangulation and cell-to-point interpolation for contours.
   tri=vtk.vtkTriangleFilter();tri.SetInputData(s);tri.Update()
   cp=vtk.vtkCellDataToPointData();cp.SetInputConnection(tri.GetOutputPort());cp.Update();s=cp.GetOutput()
   pts=vtk_to_numpy(s.GetPoints().GetData()); ids=vtk_to_numpy(s.GetPolys().GetData()).reshape(-1,4)[:,1:]
   a={s.GetPointData().GetArrayName(i):vtk_to_numpy(s.GetPointData().GetArray(i)) for i in range(s.GetPointData().GetNumberOfArrays())}
   np.savez(out/('corte_%g.npz'%t),xyz=pts,tri=ids,**a)
(out/'pared_resumen.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
