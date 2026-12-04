#!/usr/bin/env python3
"""Analiza un VTK interno existente: recirculación, perfiles y corte U/p. Sin CFD."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('vtk',type=Path)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--plots',action='store_true')
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    rd=vtk.vtkUnstructuredGridReader();rd.SetFileName(str(args.vtk));rd.ReadAllScalarsOn();rd.ReadAllVectorsOn();rd.Update()
    grid=rd.GetOutput();assert grid.GetNumberOfCells()>0,'VTK interno vacío'
    assert grid.GetCellData().GetArray('U') is not None,'Falta U en las celdas'
    size=vtk.vtkCellSizeFilter();size.SetInputData(grid);size.ComputeVolumeOn();size.Update()
    cc=vtk.vtkCellCenters();cc.SetInputData(grid);cc.Update();xyz=vtk_to_numpy(cc.GetOutput().GetPoints().GetData())
    U=vtk_to_numpy(grid.GetCellData().GetArray('U'));vol=vtk_to_numpy(size.GetOutput().GetCellData().GetArray('Volume'))
    roi=(xyz[:,0]>0)&(xyz[:,0]<1.3)&(abs(xyz[:,1])<.2)&(abs(xyz[:,2])<.2)
    reversed_flow=roi&(U[:,0]<0)
    central=reversed_flow&(abs(xyz[:,1])<.02)&(abs(xyz[:,2])<.02)
    result=dict(source=str(args.vtk.resolve()),roi_m='0<x<1.3, |y|,|z|<0.2',
        reversed_volume_m3=float(vol[reversed_flow].sum()),
        reversed_fraction_roi=float(vol[reversed_flow].sum()/vol[roi].sum()) if roi.any() else None,
        central_reverse_xmax_m=float(xyz[central,0].max()) if central.any() else None,
        note='Instantáneo y dependiente de malla/ROI; xmax de centros no es una longitud exacta de recirculación ni un resultado convergido.')
    cp=vtk.vtkCellDataToPointData();cp.SetInputData(grid);cp.Update()
    points=vtk.vtkPoints()
    for x in [.1,.2,.5,1.]:
        for z in np.linspace(-.15,.15,121):points.InsertNextPoint(x,0,z)
    probe_data=vtk.vtkPolyData();probe_data.SetPoints(points)
    probe=vtk.vtkProbeFilter();probe.SetInputData(probe_data);probe.SetSourceData(cp.GetOutput());probe.Update()
    data=probe.GetOutput();positions=vtk_to_numpy(data.GetPoints().GetData())
    valid=vtk_to_numpy(data.GetPointData().GetArray('vtkValidPointMask')).astype(bool)
    u=vtk_to_numpy(data.GetPointData().GetArray('U'));pressure=vtk_to_numpy(data.GetPointData().GetArray('p'))
    with (args.out/'profiles.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['x_m','y_m','z_m','Ux_m_s','Uy_m_s','Uz_m_s','p_kinematic_m2_s2','Ux_over_Uinf','valid'])
        for i in range(len(positions)):w.writerow([*positions[i],*u[i],pressure[i],u[i,0]/41.67,bool(valid[i])])
    with (args.out/'wake_summary.json').open('x') as f:json.dump(result,f,indent=2)
    if args.plots:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(7,4))
        for x in [.1,.2,.5,1.]:
            m=np.isclose(positions[:,0],x)&valid
            ax.plot(u[m,0]/41.67,positions[m,2],label=f'x={x:g}m')
        ax.set(xlabel='Ux/U∞',ylabel='z [m]',title='Perfiles instantáneos, y=0');ax.legend();ax.grid(alpha=.2)
        fig.tight_layout();fig.savefig(args.out/'profiles.png',dpi=160);plt.close(fig)
        plane=vtk.vtkPlane();plane.SetOrigin(0,0,0);plane.SetNormal(0,1,0)
        cutter=vtk.vtkCutter();cutter.SetInputData(cp.GetOutput());cutter.SetCutFunction(plane)
        tri=vtk.vtkTriangleFilter();tri.SetInputConnection(cutter.GetOutputPort());tri.Update();cut=tri.GetOutput()
        pts=vtk_to_numpy(cut.GetPoints().GetData());ids=vtk_to_numpy(cut.GetPolys().GetData()).reshape(-1,4)[:,1:]
        centers=pts[ids].mean(axis=1);mask=(centers[:,0]<-.3)|(centers[:,0]>1.3)|(abs(centers[:,2])>.25)
        import matplotlib.tri as mtri
        triangles=mtri.Triangulation(pts[:,0],pts[:,2],ids,mask=mask)
        for field,label in [('U','Velocidad [m/s]'),('p','Presión cinemática [m²/s²]')]:
            value=vtk_to_numpy(cut.GetPointData().GetArray(field))
            if field=='U':value=np.linalg.norm(value,axis=1)
            fig,ax=plt.subplots(figsize=(10,4));im=ax.tripcolor(triangles,value,shading='gouraud')
            ax.set(xlim=(-.3,1.3),ylim=(-.25,.25),aspect='equal',xlabel='x [m]',ylabel='z [m]',title=field+' instantáneo, y=0')
            fig.colorbar(im,ax=ax,label=label);fig.tight_layout();fig.savefig(args.out/(field+'_slice.png'),dpi=160);plt.close(fig)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
