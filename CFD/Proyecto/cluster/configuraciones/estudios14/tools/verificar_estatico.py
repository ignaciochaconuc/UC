#!/usr/bin/env python3
"""Solo lectura: sintaxis de diccionarios, bloques, física y ausencia de resultados."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from preparar import mesh_signature,set_entry

ROOT=Path(__file__).resolve().parents[1]
if not __debug__:raise RuntimeError('No desactivar verificaciones con Python -O')
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def center(v):return [sum(x)/len(v) for x in zip(*v)]
def clean(s):return re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S)

def check_blocks(path):
    s=clean(path.read_text());vs=re.search(r'\bvertices\s*\((.*?)\);',s,re.S)[1]
    vertices=[list(map(float,g.split())) for g in re.findall(r'\(([^()]+)\)',vs)]
    blocks=re.findall(r'hex\s*\(([^)]+)\)\s*\(([^)]+)\)',s)
    incidence=defaultdict(list);ncell=0;cell_widths=[]
    for ids,ns in blocks:
        ids=list(map(int,ids.split()));ns=list(map(int,ns.split()));assert len(ids)==8 and len(ns)==3 and min(ns)>0
        v=[vertices[i] for i in ids];mid=center(v)
        axes=[sub(v[1],v[0]),sub(v[3],v[0]),sub(v[4],v[0])]
        assert dot(axes[0],cross(axes[1],axes[2]))>0,'Hex invertido'
        widths={}
        for axis,n in zip(axes,ns):
            nonzero=[i for i,x in enumerate(axis) if abs(x)>1e-12];assert len(nonzero)==1
            widths[nonzero[0]]=abs(axis[nonzero[0]])/n
        ncell+=math.prod(ns);cell_widths.append(widths)
        assert max(widths.values())/min(widths.values())<5,'Bloque de fondo excesivamente anisótropo'
        for local in [[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2],[0,3,2,1],[4,5,6,7]]:
            ids_face=[ids[i] for i in local];fv=[vertices[i] for i in ids_face]
            normal=cross(sub(fv[1],fv[0]),sub(fv[2],fv[0]))
            assert dot(normal,sub(center(fv),mid))>0,'Normal de bloque invertida'
            signature=tuple(sorted(ids_face));vary=[i for i in range(3) if max(p[i] for p in fv)-min(p[i] for p in fv)>1e-10]
            incidence[signature].append((normal,tuple(round(widths[i],12) for i in vary)))
    for uses in incidence.values():
        assert len(uses) in [1,2],'Cara no manifold'
        if len(uses)==2:assert dot(uses[0][0],uses[1][0])<0 and uses[0][1]==uses[1][1],'Interfaz no conforme'
    boundary=Counter()
    for name,body in re.findall(r'(entrada|salida|lateralProximo|lateralLejano|inferior|superior)\s*\{(.*?)\}',s,re.S):
        facebody=re.search(r'faces\s*\((.*?)\)\s*;',body,re.S)[1]
        for g in re.findall(r'\(([^()]+)\)',facebody):
            ids=list(map(int,g.split()));boundary[tuple(sorted(ids))]+=1
            fv=[vertices[i] for i in ids];normal=cross(sub(fv[1],fv[0]),sub(fv[2],fv[0]))
            axis,sign={'entrada':(0,-1),'salida':(0,1),'lateralProximo':(1,-1),
                       'lateralLejano':(1,1),'inferior':(2,-1),'superior':(2,1)}[name]
            assert normal[axis]*sign>0,'Orientación de frontera incorrecta'
    assert boundary==Counter({k:1 for k,v in incidence.items() if len(v)==1}),'Frontera incompleta o duplicada'
    return dict(background_cells=ncell,blocks=len(blocks),vertices=len(vertices),cell_widths_m=cell_widths)

def geometry(path):
    s=path.read_text();v=[tuple(map(float,g.split())) for g in re.findall(r'\bvertex\s+([^\n]+)',s)]
    tris=[v[i:i+3] for i in range(0,len(v),3)];edges=Counter();oriented=Counter();area=volume=0.
    for tri in tris:
        a,b,c=tri;n=cross(sub(b,a),sub(c,a));area+=abs(n[0])/4;volume+=dot(a,cross(b,c))/6
        for a,b in zip(tri,tri[1:]+tri[:1]):
            edges[tuple(sorted((a,b)))]+=1;oriented[(a,b)]+=1
    assert set(edges.values())=={2},'STL no cerrado'
    assert all(oriented[(a,b)]==oriented[(b,a)] for a,b in oriented),'Normales inconsistentes'
    assert volume>0 and max(p[0] for p in v)<=1e-10 and min(p[0] for p in v)<-.09
    assert abs(area-.03140331153)<1e-11
    return dict(triangles=len(tris),projected_area_m2=area,signed_volume_m3=volume)

def verify(root,use_foam=True):
    manifest=json.loads((root/'manifest.json').read_text());reports=[]
    ref=ROOT/'plantillas/original';geo=geometry(ref/'constant/geometry/espejo.stl')
    require_foam=use_foam and shutil.which('foamDictionary') is not None
    assert not use_foam or require_foam,'foamDictionary no disponible; cargar Foundation14 o usar --without-foam (verificación parcial)'
    for meta in manifest:
        case=root/meta['name'];assert json.loads((case/'case.json').read_text())==meta
        assert not (case/'constant/polyMesh').exists() and not list(case.glob('processor*'))
        assert not (case/'postProcessing').exists()
        assert not [f for f in case.iterdir() if f.is_dir() and f.name not in ['0','system','constant']]
        for name in ['0/U','0/p','0/k','0/omega','0/nut','constant/physicalProperties','constant/momentumTransport','constant/geometry/espejo.stl']:
            assert (case/name).read_bytes()==(ref/name).read_bytes(),name+' cambió'
        assert mesh_signature(case)==meta['mesh_signature']
        snappy=(case/'system/snappyHexMeshDict').read_text()
        assert 'level (5 5)' in snappy and 'nBufferCellsNoExtrude    0' in snappy
        assert 'firstLayerThickness 1.6e-5' in snappy and 'expansionRatio      1.30' in snappy
        for stage,flags in [('snap',('on','on','off')),('layers',('off','off','on'))]:
            expected=snappy
            for k,v in zip(['castellatedMesh','snap','addLayers'],flags):expected=set_entry(expected,k,v)
            assert (case/f'system/snappyHexMeshDict.{stage}').read_text()==expected,'Etapas de snappy inconsistentes'
        assert (case/'system/fvSchemes').read_bytes()==(ref/'system/fvSchemes').read_bytes()
        assert (case/'system/fvSolution').read_text()==(ref/'system/fvSolution').read_text().replace('smoother        GaussSeidel;','smoother        DICGaussSeidel;')
        functions=(case/'system/functions').read_text()
        assert abs(float(re.search(r'Aref\s+([^;]+)',functions)[1])-geo['projected_area_m2'])<1e-11
        assert re.search(r'dragDir\s+\(1 0 0\)',functions)
        assert float(re.search(r'magUInf\s+([^;]+)',functions)[1])==41.67
        control=(case/'system/controlDict').read_text();assert re.search(r'stopAt\s+endTime;',control)
        assert float(re.search(r'endTime\s+([^;]+)',control)[1])==meta['end_s']
        if meta['dt_s']:
            assert re.search(r'adjustTimeStep\s+no;',control)
            assert float(re.search(r'\bdeltaT\s+([^;]+)',control)[1])==meta['dt_s']
        dictionaries=[f for folder in ['0','constant','system'] for f in (case/folder).iterdir() if f.is_file()]
        count=0
        if require_foam:
            for f in dictionaries:
                result=subprocess.run(['foamDictionary',str(f.relative_to(case)),'-expand'],cwd=case,capture_output=True,text=True)
                assert result.returncode==0,f'{f}: {result.stderr}'
                count+=1
        report=dict(case=meta['name'],geometry_sha256=meta['geometry_sha256'],
                    dictionaries_read=count,**check_blocks(case/'system/blockMeshDict'),
                    status='ESTATICA_OK_EJECUCION_PENDIENTE')
        reports.append(report)
    temporal=[m for m in manifest if m['role']=='time']
    refsig=next(m['mesh_signature'] for m in manifest if m['name']=='malla/media')
    assert all(m['mesh_signature']==refsig for m in temporal),'Casos temporales no comparten configuración de malla'
    assert [m['dt_s'] for m in temporal]==[temporal[0]['dt_s'],temporal[0]['dt_s']/2,temporal[0]['dt_s']/4]
    sizes=[next(m for m in manifest if m['name']=='malla/'+name)['background_nominal_m'] for name in ['gruesa','media','fina']]
    assert abs(sizes[0]/sizes[1]-math.sqrt(2))<1e-12 and abs(sizes[1]/sizes[2]-math.sqrt(2))<1e-12
    return dict(geometry=geo,foundation_dictionary_reader=require_foam,cases=reports,
                statement='No se generó ni validó ninguna malla ni solución CFD')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,default=ROOT/'casos')
    p.add_argument('--out',type=Path,required=True);p.add_argument('--without-foam',action='store_true')
    args=p.parse_args();result=verify(args.cases,not args.without_foam)
    with args.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(f'{len(result["cases"])} casos comprobados; lector de diccionarios: {result["foundation_dictionary_reader"]}. Sin ejecución CFD.')
