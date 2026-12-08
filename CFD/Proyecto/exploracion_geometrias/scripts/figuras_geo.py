#!/usr/bin/env python3
from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from stl_utils import read_stl
ROOT=Path(__file__).resolve().parents[1]
COLORS=['#323f4b','#176b91','#db7b24','#8a4e99']
LABELS=['O: original','A: curvatura α=1,4','B: borde redondeado','C: cono de punta redondeada']

def cut(path):
    rd=vtk.vtkSTLReader();rd.SetFileName(str(path));plane=vtk.vtkPlane();plane.SetNormal(0,1,0);plane.SetOrigin(0,0,0)
    cutter=vtk.vtkCutter();cutter.SetInputConnection(rd.GetOutputPort());cutter.SetCutFunction(plane);cutter.Update();data=cutter.GetOutput()
    pts=vtk_to_numpy(data.GetPoints().GetData())*1000
    return [pts[[data.GetCell(i).GetPointId(j) for j in range(data.GetCell(i).GetNumberOfPoints())]][:,[0,2]] for i in range(data.GetNumberOfCells())]

def save(fig,name):
    fig.savefig(ROOT/f'figuras/{name}.png',dpi=220,bbox_inches='tight');fig.savefig(ROOT/f'figuras/{name}.pdf',bbox_inches='tight');plt.close(fig)

if __name__=='__main__':
    plt.rcParams.update({'pdf.fonttype':42,'font.size':9})
    fig,axes=plt.subplots(1,4,figsize=(12,5),constrained_layout=True)
    overlay,ax=plt.subplots(figsize=(8,6))
    for i,(name,color,label) in enumerate(zip('OABC',COLORS,LABELS)):
        segments=cut(ROOT/f'geometrias/{name}.stl');axes[i].add_collection(LineCollection(segments,colors=color,lw=1.1))
        axes[i].set(xlim=(-110,10),ylim=(-110,110),aspect='equal',xlabel='x [mm]',ylabel='z [mm]',title=label);axes[i].grid(alpha=.2)
        ax.add_collection(LineCollection(segments,colors=color,lw=1.3));ax.plot([],[],color=color,label=label)
    save(fig,'geometrias_lateral')
    ax.set(xlim=(-135,10),ylim=(-110,110),aspect='equal',xlabel='x [mm]',ylabel='z [mm]',title='Perfiles reales de los STL, y=0')
    ax.annotate('+x',xy=(-105,0),xytext=(-132,0),arrowprops={'arrowstyle':'->'});ax.legend(loc='upper left');ax.grid(alpha=.2);save(overlay,'perfiles_superpuestos')
    fig,axes=plt.subplots(1,4,figsize=(12,3.5),constrained_layout=True);theta=np.linspace(0,2*np.pi,500)
    for a,name,color,label in zip(axes,'OABC',COLORS,LABELS):
        a.plot(100*np.cos(theta),100*np.sin(theta),color=color)
        if name=='B':a.plot(90*np.cos(theta),90*np.sin(theta),ls='--',color=color,label='Disco posterior');a.legend(fontsize=7)
        a.set(xlim=(-110,110),ylim=(-110,110),aspect='equal',xlabel='y [mm]',ylabel='z [mm]',title=label);a.grid(alpha=.2)
    save(fig,'geometrias_frontal')
    fig=plt.figure(figsize=(12,4),constrained_layout=True)
    for i,(name,color,label) in enumerate(zip('OABC',COLORS,LABELS),1):
        a=fig.add_subplot(1,4,i,projection='3d');a.add_collection3d(Poly3DCollection(read_stl(ROOT/f'geometrias/{name}.stl')*1000,facecolor=color,edgecolor='none',rasterized=True))
        a.set(xlim=(-105,5),ylim=(-105,105),zlim=(-105,105),xlabel='x [mm]',ylabel='y [mm]',zlabel='z [mm]',title=label);a.set_box_aspect((1,2,2));a.view_init(elev=18,azim=-130)
    save(fig,'geometrias_isometrica')
