import re
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from medir_pared import Reader
from foam_io import internal
def flux(path,nf,ni,boundary):
 r=Reader(path);b=r.b;out=np.zeros(nf);out[:ni]=internal(path)
 start=b.index(b'boundaryField')
 for name,first,count in boundary:
  m=re.search(rb'\b'+name.encode()+rb'\s*\{',b[start:]);assert m,name
  offset=start+m.end();v=re.search(rb'value\s+(uniform|nonuniform)\s+',b[offset:offset+600]);assert v,name
  pos=offset+v.end()
  if v[1]==b'uniform':end=b.index(b';',pos);out[first:first+count]=float(b[pos:end])
  else:
   li=re.match(rb'List<scalar>\s*',b[pos:]);assert li,name;r.pos=pos+li.end();a=r.array(r.scalar);assert len(a)==count;out[first:first+count]=a
 assert np.isfinite(out).all();return out

def vtk_cut_and_profiles(path):
 r=vtk.vtkUnstructuredGridReader();r.SetFileName(str(path));r.ReadAllScalarsOn();r.ReadAllVectorsOn();r.Update();grid=r.GetOutput()
 cp=vtk.vtkCellDataToPointData();cp.SetInputData(grid);cp.Update()
 points=vtk.vtkPoints()
 for x in [.1,.2,.5,1.]:
  for z in np.linspace(-.15,.15,121):points.InsertNextPoint(x,0,z)
 pd=vtk.vtkPolyData();pd.SetPoints(points);probe=vtk.vtkProbeFilter();probe.SetInputData(pd);probe.SetSourceData(cp.GetOutput());probe.Update();d=probe.GetOutput()
 xyz=vtk_to_numpy(d.GetPoints().GetData());u=vtk_to_numpy(d.GetPointData().GetArray('U'));p=vtk_to_numpy(d.GetPointData().GetArray('p'));valid=vtk_to_numpy(d.GetPointData().GetArray('vtkValidPointMask')).astype(bool)
 profiles=np.column_stack([xyz,u,p,u[:,0]/41.67,valid])
 plane=vtk.vtkPlane();plane.SetOrigin(0,0,0);plane.SetNormal(0,1,0);cut=vtk.vtkCutter();cut.SetInputData(cp.GetOutput());cut.SetCutFunction(plane);tr=vtk.vtkTriangleFilter();tr.SetInputConnection(cut.GetOutputPort());tr.Update();d=tr.GetOutput()
 xyz=vtk_to_numpy(d.GetPoints().GetData()).copy();tri=vtk_to_numpy(d.GetPolys().GetData()).reshape(-1,4)[:,1:].copy();values={k:vtk_to_numpy(d.GetPointData().GetArray(k)).copy() for k in ['U','p']}
 return (xyz,tri,values),profiles

