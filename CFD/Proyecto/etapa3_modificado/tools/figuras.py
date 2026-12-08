#!/usr/bin/env python3
"""Figuras geométricas científicas desde los STL, sin datos aerodinámicos."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from geometria import read_stl

ROOT=Path(__file__).resolve().parents[1]
COLORS=['#235789','#d06a19']
NAMES=['Original','Modificado (α = 1,4)']
FILES=[ROOT/'entradas/espejo_original_CFD_referencia.stl',ROOT/'entradas/espejo_modificado_CFD.stl']

def cut(path,normal):
    r=vtk.vtkSTLReader();r.SetFileName(str(path));r.Update()
    p=vtk.vtkPlane();p.SetOrigin(0,0,0);p.SetNormal(*normal)
    c=vtk.vtkCutter();c.SetInputConnection(r.GetOutputPort());c.SetCutFunction(p);c.Update()
    out=c.GetOutput();pts=vtk_to_numpy(out.GetPoints().GetData())*1000
    return [pts[[out.GetCell(i).GetPointId(j) for j in range(out.GetCell(i).GetNumberOfPoints())]] for i in range(out.GetNumberOfCells())]

def save(fig,name):
    fig.savefig(ROOT/'figuras'/f'{name}.pdf',bbox_inches='tight')
    fig.savefig(ROOT/'figuras'/f'{name}.png',dpi=300,bbox_inches='tight');plt.close(fig)

def main():
    plt.rcParams.update({'font.size':10,'pdf.fonttype':42,'ps.fonttype':42})
    fig,axes=plt.subplots(1,2,figsize=(10,5),constrained_layout=True)
    for path,color in zip(FILES,COLORS):
        segments=cut(path,(0,1,0))
        axes[0].add_collection(LineCollection([s[:,[0,2]] for s in segments],colors=color,lw=1.5))
    axes[0].set(xlim=(-145,10),ylim=(-110,110),aspect='equal',xlabel='x [mm]',ylabel='z [mm]',title='Corte de los STL en y = 0')
    axes[0].annotate('',xy=(-107,0),xytext=(-139,0),arrowprops={'arrowstyle':'->','color':'black','lw':1.4})
    axes[0].text(-141,12,'Flujo +x',fontsize=9)
    axes[0].legend(handles=[Line2D([0],[0],color=c,label=n,lw=2) for c,n in zip(COLORS,NAMES)],loc='upper left')
    for path,color,style in zip(FILES,COLORS,['solid','dashed']):
        tri=read_stl(path)*1000;cap=tri[np.max(abs(tri[:,:,0]),axis=1)<1e-7]
        vertices=np.unique(cap.reshape(-1,3),axis=0);theta=np.arctan2(vertices[:,2],vertices[:,1]);order=np.argsort(theta)
        yz=vertices[order][:,[1,2]];yz=np.vstack([yz,yz[:1]])
        axes[1].plot(*yz.T,color=color,ls=style,lw=2)
    axes[1].set(xlim=(-110,110),ylim=(-110,110),aspect='equal',xlabel='y [mm]',ylabel='z [mm]',title='Proyección frontal: contornos coincidentes')
    for ax in axes:ax.grid(alpha=.2)
    save(fig,'comparacion_perfiles')
    fig=plt.figure(figsize=(10,4.8),constrained_layout=True)
    for i,(path,color,name) in enumerate(zip(FILES,COLORS,NAMES),1):
        ax=fig.add_subplot(1,2,i,projection='3d');tri=read_stl(path)*1000
        faces=Poly3DCollection(tri,facecolor=color,edgecolor='none',alpha=.95,rasterized=True)
        ax.add_collection3d(faces);ax.set(xlim=(-105,5),ylim=(-105,105),zlim=(-105,105),xlabel='x [mm]',ylabel='y [mm]',zlabel='z [mm]',title=name)
        ax.set_box_aspect((1,2,2));ax.view_init(elev=18,azim=-145)
    save(fig,'comparacion_3d')
    (ROOT/'figuras/figuras_articulo.tex').write_text(r'''% Geometría exclusivamente; no son resultados de flujo.
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\linewidth]{figuras/comparacion_perfiles.pdf}
  \caption{Comparación geométrica del espejo original y de la variante con
  exponente axial $\alpha=1{,}4$. Los cortes se obtienen de los STL; el diámetro
  nominal de 200 mm, la profundidad nominal de 100 mm y la cara posterior
  plana se conservan. El flujo previsto incide en dirección $+x$.}
  \label{fig:perfiles-espejo}
\end{figure}
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\linewidth]{figuras/comparacion_3d.pdf}
  \caption{Superficies de ambos diseños, con igual escala y orientación.
  La comparación geométrica no implica una reducción de arrastre demostrada.}
  \label{fig:geometrias-espejo}
\end{figure}
''')

if __name__=='__main__':main()
