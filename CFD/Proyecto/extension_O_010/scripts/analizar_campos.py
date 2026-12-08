#!/usr/bin/env python3
"""Campos guardados, estela y región de skewness; sin avance CFD."""
from pathlib import Path
import sys,json,re,csv
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
ROOT=Path(__file__).resolve().parents[1];PREP=ROOT;PROJECT=ROOT.parent;CASE=ROOT/'caso_O_extension'
sys.path.insert(0,str(PROJECT/'preparacion_extension_O/scripts'));from revisar import internal
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'));from medir_pared import Reader
from wall_stats import analyze as wall_analyze

def save(fig,name):
 for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{name}.{ext}',dpi=170,bbox_inches='tight')
 plt.close(fig)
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

def main():
 g=np.load(ROOT/'resultados/geometria_estatica.npz');xyz=g['cell_centers'];vol=g['volumes'];owner=g['owner'];nei=g['neighbour'];ids=g['skew_region_ids'];nc=len(vol);nf=len(owner)
 info=json.loads((ROOT/'resultados/localizacion_skewness.json').read_text());hot=info['adjacent_cell_ids'][0]
 boundary=[]
 for name,part in re.findall(r'(?m)^\s*(\w+)\s*\{([^}]+)\}',(CASE/'constant/polyMesh/boundary').read_text()):
  if 'startFace' not in part:continue
  boundary.append((name,int(re.search(r'startFace\s+(\d+)',part)[1]),int(re.search(r'nFaces\s+(\d+)',part)[1])))
 times=sorted((float(p.name),p) for p in CASE.iterdir() if p.is_dir() and re.fullmatch(r'[\d.eE+-]+',p.name) and float(p.name)>=.002 and (p/'U').exists())
 selected={min(times,key=lambda v:abs(v[0]-t))[0] for t in [.002,.025,.05,.075,times[-1][0]]};cuts={};profiles={};rows=[];yrows=[]
 for t,d in times:
  U=internal(d/'U');p=internal(d/'p');k=internal(d/'k');omega=internal(d/'omega');nut=internal(d/'nut');assert all(np.isfinite(a).all() for a in [U,p,k,omega,nut]);assert len(p)==nc
  dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',(d/'uniform/time').read_text())[1]);phi=flux(d/'phi',nf,len(nei),boundary)
  sumphi=np.bincount(owner,weights=abs(phi),minlength=nc)+np.bincount(nei,weights=abs(phi[:len(nei)]),minlength=nc);co=.5*dt*sumphi/vol;maxid=int(np.argmax(co));postco=internal(d/'Co')
  roi=(xyz[:,0]>0)&(xyz[:,0]<1.3)&(abs(xyz[:,1])<.2)&(abs(xyz[:,2])<.2);reverse=roi&(U[:,0]<0);central=reverse&(abs(xyz[:,1])<.02)&(abs(xyz[:,2])<.02)
  row=dict(time_s=t,deltaT_s=dt,Co_max=float(co.max()),Co_max_cell_id=maxid,Co_max_x_m=float(xyz[maxid,0]),Co_max_y_m=float(xyz[maxid,1]),Co_max_z_m=float(xyz[maxid,2]),Co_owner_maxskew=float(co[hot]),Co_maxskew_region_max=float(co[ids].max()),Umaxskew_owner_norm=float(np.linalg.norm(U[hot])),Umaxskew_region_norm_max=float(np.linalg.norm(U[ids],axis=1).max()),pmaxskew_region_min_Pa=float(1.184*p[ids].min()),pmaxskew_region_max_Pa=float(1.184*p[ids].max()),global_speed_max=float(np.linalg.norm(U,axis=1).max()),global_p_min_Pa=float(1.184*p.min()),global_p_max_Pa=float(1.184*p.max()),k_min=float(k.min()),omega_min=float(omega.min()),nut_min=float(nut.min()),reversed_volume_m3=float(vol[reverse].sum()),reversed_fraction_ROI=float(vol[reverse].sum()/vol[roi].sum()),central_reverse_xmax_m=float(xyz[central,0].max()) if central.any() else None,postCo_native_max_abs_difference=float(abs(postco-co).max()))
  rows.append(row)
  y,coords,arr=wall_analyze(CASE/f'VTK/espejo/espejo_{d.name}.vtk');yp=y['regions']['all']['yPlus'];area=arr['Area'];yrows.append(dict(time_s=t,**yp,area_above300=float(area[arr['yPlus']>300].sum()/area.sum())))
  if t in selected:
   cuts[t],profiles[t]=vtk_cut_and_profiles(CASE/f'VTK/caso_O_extension_{d.name}.vtk')
   np.savetxt(ROOT/f'resultados/perfiles_estela_{d.name}.csv',profiles[t],delimiter=',',header='x_m,y_m,z_m,Ux_m_s,Uy_m_s,Uz_m_s,p_kinematic,Ux_over_Uinf,valid')
 for file,data in [('campos_y_estela.csv',rows),('yPlus_evolucion.csv',yrows)]:
  with (ROOT/'resultados'/file).open('x',newline='') as out:w=csv.DictWriter(out,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
 (ROOT/'resultados/campos_y_estela.json').write_text(json.dumps(dict(rows=rows,yPlus=yrows,skewness=info,all_fields_finite=True,ROI='0<x<1.3 m, |y|,|z|<0.2 m; suma de volúmenes de celdas nativas cuyo centro cae dentro',note='Co nativo calculado con phi y dt de cada checkpoint. El Co del log se evalúa antes del ajuste del paso. Extensión de flujo inverso central es un indicador de centros, no una longitud de recirculación exacta.'),indent=2)+'\n')
 for field in ['U','p']:
  limits=[]
  for x,tri,v in cuts.values():
   a=np.linalg.norm(v[field],axis=1) if field=='U' else 1.184*v[field];mask=(x[:,0]>=-.2)&(x[:,0]<=1.3)&(abs(x[:,2])<=.2);limits.extend([a[mask].min(),a[mask].max()])
  fig,axes=plt.subplots(len(cuts),1,figsize=(11,2.5*len(cuts)),constrained_layout=True)
  for (t,(x,tri,v)),ax in zip(sorted(cuts.items()),np.atleast_1d(axes)):
   values=np.linalg.norm(v[field],axis=1) if field=='U' else 1.184*v[field];mesh=mtri.Triangulation(x[:,0],x[:,2],tri);im=ax.tripcolor(mesh,values,shading='gouraud',vmin=min(limits),vmax=max(limits),cmap='viridis' if field=='U' else 'coolwarm',rasterized=True)
   ax.set(xlim=(-.2,1.3),ylim=(-.2,.2),aspect='equal',xlabel='x [m]',ylabel='z [m]',title=f't={t:g} s, corte y=0')
  fig.colorbar(im,ax=list(np.atleast_1d(axes)),label='|U| [m/s]' if field=='U' else 'Presión relativa [Pa]');save(fig,'estela_'+field)
 fig,axes=plt.subplots(2,2,figsize=(9,6),constrained_layout=True)
 for x,ax in zip([.1,.2,.5,1.],axes.flat):
  for t,data in sorted(profiles.items()):
   m=np.isclose(data[:,0],x)&(data[:,-1]>0);ax.plot(data[m,-2],data[m,2],label=f'{t:g} s')
  ax.set(xlabel='Ux/U∞',ylabel='z [m]',title=f'x={x:g} m, y=0');ax.grid(alpha=.2)
 axes.flat[0].legend(fontsize=7);save(fig,'perfiles_estela')
 fig,axes=plt.subplots(2,1,figsize=(8,6),sharex=True)
 axes[0].plot([r['time_s'] for r in rows],[r['Co_max'] for r in rows],'o-',label='Máximo global de campo');axes[0].plot([r['time_s'] for r in rows],[r['Co_maxskew_region_max'] for r in rows],'o-',label='Máximo en entorno de skewness');axes[0].plot([r['time_s'] for r in rows],[r['Co_owner_maxskew'] for r in rows],'o-',label='Celda adyacente');axes[0].legend();axes[0].set(ylabel='Co de checkpoint')
 axes[1].plot([r['time_s'] for r in rows],[r['Umaxskew_region_norm_max'] for r in rows],'o-');axes[1].set(xlabel='Tiempo [s]',ylabel='Máximo |U| en entorno [m/s]');[ax.grid(alpha=.2) for ax in axes];save(fig,'skewness_supervision_espacial')
 fig,ax=plt.subplots(figsize=(8,4));ax.plot([r['time_s'] for r in rows],[r['reversed_volume_m3']*1e6 for r in rows],'o-');ax.set(xlabel='Tiempo [s]',ylabel='Volumen con Ux<0 en ROI [cm³]',title='Evolución instantánea de flujo inverso, no promedio de estela');ax.grid(alpha=.2);save(fig,'estela_volumen_inverso')
 print(json.dumps(dict(times=[r['time_s'] for r in rows],final=rows[-1],yPlus_final=yrows[-1]),indent=2))
if __name__=='__main__':main()
