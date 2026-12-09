#!/usr/bin/env python3
"""Análisis de VTK ya existentes; no ejecuta CFD. Requiere numpy y vtk."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy

def quantile(v,w,q):
    order=np.argsort(v); v,w=v[order],w[order]
    return float(np.interp(q,np.cumsum(w)/w.sum(),v))

def summarize(v,a):
    assert np.isfinite(v).all() and np.isfinite(a).all() and (a>0).all()
    return dict(min=float(v.min()),max=float(v.max()),mean_faces=float(v.mean()),
                mean_area=float(np.average(v,weights=a)),
                p05_area=quantile(v,a,.05),p50_area=quantile(v,a,.5),
                p95_area=quantile(v,a,.95),p99_area=quantile(v,a,.99))

def analyze(path):
    path=Path(path)
    rd=vtk.vtkPolyDataReader();rd.SetFileName(str(path));rd.ReadAllScalarsOn();rd.ReadAllVectorsOn();rd.Update()
    wall=rd.GetOutput()
    if not wall.GetNumberOfCells(): raise ValueError('VTK de pared vacío o formato distinto de POLYDATA')
    size=vtk.vtkCellSizeFilter();size.SetInputData(wall);size.ComputeAreaOn();size.Update()
    wall=size.GetOutput();cc=vtk.vtkCellCenters();cc.SetInputData(wall);cc.Update()
    xyz=vtk_to_numpy(cc.GetOutput().GetPoints().GetData())
    arrays={wall.GetCellData().GetArrayName(i):vtk_to_numpy(wall.GetCellData().GetArray(i))
            for i in range(wall.GetCellData().GetNumberOfArrays())}
    area=arrays['Area']
    result=dict(source=str(path.resolve()),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                n_faces=len(area),area_m2=float(area.sum()),regions={})
    for name,mask in [('all',np.ones(len(area),dtype=bool)),('curved',xyz[:,0]<-1e-7),('flat',xyz[:,0]>=-1e-7)]:
        if not mask.any(): continue
        a=area[mask];region=dict(area_m2=float(a.sum()),n_faces=int(mask.sum()))
        for field in ['nSurfaceLayers','thickness','thicknessFraction','yPlus']:
            if field not in arrays: continue
            v=arrays[field][mask];region[field]=summarize(v,a)
            if field=='nSurfaceLayers':
                region['layer_coverage_area']=float(a[v>=1].sum()/a.sum())
                region['layers_12_or_more_area']=float(a[v>=12].sum()/a.sum())
                region['layer_histogram_area']={str(int(n)):float(a[v==n].sum()/a.sum()) for n in np.unique(v)}
            if field=='yPlus':region['yPlus_area_le']={str(n):float(a[v<=n].sum()/a.sum()) for n in [1,2,5,30]}
        result['regions'][name]=region
    return result,xyz,arrays

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('vtk',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();result,xyz,arrays=analyze(args.vtk)
    with args.out.open('x') as f: json.dump(result,f,indent=2);f.write('\n')
    with args.out.with_suffix('.csv').open('x',newline='') as f:
        names=[n for n in ['Area','nSurfaceLayers','thickness','thicknessFraction','yPlus','p'] if n in arrays]
        w=csv.writer(f);w.writerow(['x_m','y_m','z_m',*names])
        for i,row in enumerate(xyz):w.writerow([*row,*(arrays[n][i] for n in names)])
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
