#!/usr/bin/env python3
"""Prepara diccionarios y reetiqueta caras STL existentes, sin mallar ni resolver CFD."""
from pathlib import Path
import sys,json,shutil,difflib,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT.parent/'exploracion_geometrias'
sys.path.insert(0,str(SOURCE/'scripts'))
from stl_utils import read_stl,metrics

def main():
    records={}
    for n in 'OABC':
        old=SOURCE/'casos'/n;new=ROOT/'casos_mallado'/n;new.mkdir(exist_ok=False)
        for d in ['0','system']:shutil.copytree(old/d,new/d)
        (new/'constant/geometry').mkdir(parents=True)
        for f in ['physicalProperties','momentumTransport']:shutil.copy2(old/'constant'/f,new/'constant'/f)
        tri=read_stl(old/'constant/geometry/espejo.stl');cap=np.max(abs(tri[:,:,0]),axis=1)<1e-10
        dest=new/'constant/geometry/espejo_regiones.stl'
        with dest.open('x') as out:
            for region,mask in [('frente',~cap),('posterior',cap)]:
                out.write('solid '+region+'\n')
                for face in tri[mask]:
                    normal=np.cross(face[1]-face[0],face[2]-face[0]);normal/=np.linalg.norm(normal)
                    out.write(' facet normal '+' '.join(format(a,'.17g') for a in normal)+'\n  outer loop\n')
                    for vertex in face:out.write('   vertex '+' '.join(format(a,'.17g') for a in vertex)+'\n')
                    out.write('  endloop\n endfacet\n')
                out.write('endsolid '+region+'\n')
        reread=read_stl(dest);ordered=np.concatenate([tri[~cap],tri[cap]])
        assert np.array_equal(reread,ordered),'La reetiquetación debe conservar exactamente todos los vértices'
        records[n]=dict(source=str(old/'constant/geometry/espejo.stl'),source_sha256=hashlib.sha256((old/'constant/geometry/espejo.stl').read_bytes()).hexdigest(),physical_facets_unchanged=True,triangles_front=int((~cap).sum()),triangles_rear=int(cap.sum()),geometry=metrics(reread),status='PREPARADO_SIN_MALLA_SIN_CFD')
        snappy=(new/'system/snappyHexMeshDict').read_text()
        snappy=snappy.replace('espejo { type triSurface; file "espejo.stl"; }','''espejo
 {
  type triSurface; file "espejo_regiones.stl";
  regions { frente { name espejo_frente; } posterior { name espejo_posterior; } }
 }
 // Refinamiento independiente de aristas extraídas, también para el borde liso de B.
 zonaPosterior { type box; min (-0.025 -0.115 -0.115); max (0.015 0.115 0.115); }
 anilloPosterior { type cylinder; point1 (-0.025 0 0); point2 (0.015 0 0); radius 0.095; }''')
        snappy=snappy.replace('maxLocalCells 200000; maxGlobalCells 200000;','maxLocalCells 350000; maxGlobalCells 350000;').replace('nCellsBetweenLevels 3;','nCellsBetweenLevels 4;')
        snappy=snappy.replace('file "espejo.eMesh"; level 4;','file "espejo_regiones.eMesh"; level 5;')
        snappy=snappy.replace('espejo { level (3 3); patchInfo { type wall; } }','''espejo
  {
   level (4 4); patchInfo { type wall; }
   regions
   {
    frente { level (4 4); patchInfo { type wall; } }
    posterior { level (4 4); patchInfo { type wall; } }
   }
  }''')
        snappy=snappy.replace('espejo { mode distance; levels ((0.015 3)(0.055 2)); }','''espejo { mode distance; levels ((0.008 4)(0.035 3)(0.055 2)); }
  zonaPosterior { mode inside; level 4; }
  anilloPosterior { mode distance; levels ((0.004 5)(0.010 4)); }''')
        snappy=snappy.replace('nSmoothPatch 3; tolerance 2; nSolveIter 60; nRelaxIter 5;','nSmoothPatch 5; tolerance 1.5; nSolveIter 100; nRelaxIter 8;')
        snappy=snappy.replace('nFeatureSnapIter 12;','nFeatureSnapIter 15;')
        snappy=snappy.replace('featureAngle 75; nLayerIter 50; nRelaxedIter 50;','''featureAngle 75; nLayerIter 80; nRelaxedIter 80;
 mergeFaces false;
 nGrow 0; nRelaxIter 8;
 nSmoothSurfaceNormals 3; nSmoothNormals 5; nSmoothThickness 15;
 nMedialAxisIter 30;
 additionalReporting true;''')
        snappy=snappy.replace('nBufferCellsNoExtrude 0;','nBufferCellsNoExtrude 2;')
        (new/'system/snappyHexMeshDict').write_text(snappy)
        sf=(new/'system/surfaceFeaturesDict').read_text().replace('"espejo.stl"','"espejo_regiones.stl"')
        sf+='\n// No convertir la costura tangente de B en arista física.\ngeometricTestOnly yes;\n'
        (new/'system/surfaceFeaturesDict').write_text(sf)
        # Objetivo sin permiso para ejecutar: una futura comparación usará tiempos comunes.
        p=new/'system/controlDict';p.write_text(p.read_text().replace('endTime         0.002;','endTime         0.05;'))
        (new/'ESTADO.json').write_text(json.dumps(dict(status='CONFIGURACION_CORREGIDA_PENDIENTE_DE_MALLADO',CFD_authorized=False,mesh_authorization_pending=True,geometry_facets_unchanged=True,wall_model_unchanged=True,mesh_quality_thresholds_unchanged=True),indent=2)+'\n')
        diff=''
        for f in ['system/snappyHexMeshDict','system/surfaceFeaturesDict','system/controlDict']:
            diff+=''.join(difflib.unified_diff((old/f).read_text().splitlines(True),(new/f).read_text().splitlines(True),fromfile=f'exploracion/{n}/{f}',tofile=f'revision/{n}/{f}'))
        (ROOT/f'auditoria/{n}_diccionarios.diff').write_text(diff)
    # Física, numerics y umbrales deben ser idénticos entre candidatos y a la referencia.
    for f in ['0/U','0/p','0/k','0/omega','0/nut','constant/physicalProperties','constant/momentumTransport','system/fvSchemes','system/fvSolution','system/meshQualityDict','system/functions']:
        assert all((ROOT/f'casos_mallado/{n}/{f}').read_bytes()==(SOURCE/f'casos/O/{f}').read_bytes() for n in 'OABC'),f
    assert len({(ROOT/f'casos_mallado/{n}/system/snappyHexMeshDict').read_bytes() for n in 'OABC'})==1
    (ROOT/'resultados/configuraciones.json').write_text(json.dumps(records,indent=2)+'\n')
    print('Cuatro configuraciones preparadas, facetas físicas idénticas; no se generaron mallas ni se ejecutó CFD.')
if __name__=='__main__':main()
