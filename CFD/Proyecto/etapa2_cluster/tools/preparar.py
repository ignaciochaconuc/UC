#!/usr/bin/env python3
"""Materializa configuraciones nuevas; nunca ejecuta OpenFOAM ni copia polyMesh."""
import argparse
import hashlib
import importlib.util
import json
import math
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:raise RuntimeError('No desactivar verificaciones con Python -O')
OLD = ROOT.parent / 'etapa1'
SOURCE = ROOT / 'plantillas/original'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def set_entry(text, key, value):
    text, n = re.subn(r'(?m)^(\s*' + re.escape(key) + r'\s+)[^;\n]+;',
                      lambda m: m[1] + str(value) + ';', text)
    if n != 1:
        raise ValueError(f'{key}: {n} entradas')
    return text

def block_mesh(h, lateral, extensions=None):
    if extensions:
        return extended_blocks(h,lateral,extensions)
    # Reutiliza SOLO el generador geométrico del bloque, nunca su BASE ni resultados.
    spec = importlib.util.spec_from_file_location('old_generator', ROOT/'tools/bloques.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.PASOS['candidata'] = h
    return mod.bloque_de_fondo('candidata', lateral)

def extended_blocks(h,lateral,ext):
    # Añade bloques exteriores, conservando coordenadas/subdivisiones del núcleo.
    xs=[-2.1,10.];ys=[-.2,2.6];zs=[-1.1,2.1]
    if lateral>.100000001:ys.insert(0,-.1-lateral)
    if 'xmin' in ext:xs.insert(0,ext['xmin'])
    if 'xmax' in ext:xs.append(ext['xmax'])
    if 'ymax' in ext:ys.append(ext['ymax'])
    if 'zmin' in ext:zs.insert(0,ext['zmin'])
    if 'zmax' in ext:zs.append(ext['zmax'])
    vertices=[(x,y,z) for x in xs for y in ys for z in zs]
    index={p:i for i,p in enumerate(vertices)}
    faces={n:[] for n in ['entrada','salida','lateralProximo','lateralLejano','inferior','superior']}
    blocks=[]
    for ix in range(len(xs)-1):
        for iy in range(len(ys)-1):
            for iz in range(len(zs)-1):
                x0,x1=xs[ix:ix+2];y0,y1=ys[iy:iy+2];z0,z1=zs[iz:iz+2]
                vs=[index[p] for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                                       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
                ns=[math.ceil((b-a)/h-1e-10) for a,b in [(x0,x1),(y0,y1),(z0,z1)]]
                blocks.append((vs,ns))
                for active,name,ids in [(ix==0,'entrada',[0,4,7,3]),(ix==len(xs)-2,'salida',[1,2,6,5]),
                    (iy==0,'lateralProximo',[0,1,5,4]),(iy==len(ys)-2,'lateralLejano',[3,7,6,2]),
                    (iz==0,'inferior',[0,3,2,1]),(iz==len(zs)-2,'superior',[4,5,6,7])]:
                    if active:faces[name].append([vs[i] for i in ids])
    group=lambda values:'('+' '.join(f'{v:.12g}' for v in values)+')'
    s='FoamFile { format ascii; class dictionary; object blockMeshDict; }\nscale 1;\nvertices\n(\n'
    s+='\n'.join('    '+group(v) for v in vertices)+'\n);\nblocks\n(\n'
    s+='\n'.join('    hex '+group(v)+' '+group(n)+' simpleGrading (1 1 1)' for v,n in blocks)+'\n);\nedges ();\nboundary\n(\n'
    for name,fs in faces.items():s+=name+' { type patch; faces ('+' '.join(group(f) for f in fs)+'); }\n'
    return s+');\nmergePatchPairs ();\n'

def mesh_signature(case):
    paths = ['constant/geometry/espejo.stl', 'system/blockMeshDict',
             'system/snappyHexMeshDict', 'system/surfaceFeaturesDict', 'system/meshQualityDict']
    return hashlib.sha256(''.join(sha(case/p) for p in paths).encode()).hexdigest()

def prepare(dest,reference=.5,dt_reference=1e-6,end=.1,reference_extensions=None):
    dest.mkdir(exist_ok=False)
    old_snappy = (SOURCE/'system/snappyHexMeshDict').read_text()
    snappy = old_snappy.replace('level (4 5);', 'level (5 5);')
    snappy = snappy.replace('file "espejo.eMesh"; level 5;', 'file "espejo.eMesh"; level 6;')
    snappy = snappy.replace('levels ((0.018 4) (0.055 3));', 'levels ((0.018 5) (0.055 4));')
    snappy = snappy.replace('nCellsBetweenLevels   3;', 'nCellsBetweenLevels   4;')
    snappy = snappy.replace('nSolveIter          60;', 'nSolveIter          100;')
    snappy = snappy.replace('nRelaxIter          5;', 'nRelaxIter          8;')
    snappy = snappy.replace('nFeatureSnapIter    12;', 'nFeatureSnapIter    20;')
    snappy = snappy.replace('nLayerIter              60;',
        'nLayerIter              100;\n    nRelaxedIter            100;\n    nBufferCellsNoExtrude    0;\n    nGrow                   0;')
    # No repetir -1, ángulo130 ni expansión1.20 como supuestas soluciones.
    snappy = snappy.replace('mergeTolerance 1e-7;',
        'writeFlags (layerSets layerFields);\nmergeTolerance 1e-7;')
    quality = '''FoamFile
{
    format ascii;
    class dictionary;
    object meshQualityDict;
}
// Criterios explícitos; no hay relajación automática al final del mallado.
maxNonOrtho 65;
maxBoundarySkewness 20;
maxInternalSkewness 4;
maxConcave 80;
minVol 1e-18;
minTetQuality 1e-15;
minTwist 0.02;
// Anisotropía de capas: NO equivale a aceptar cualquier celda mal condicionada.
minDeterminant 1e-5;
minFaceWeight 0.05;
minVolRatio 0.01;
nSmoothScale 4;
errorReduction 0.75;
relaxed { maxNonOrtho 65; }
'''
    definitions = [('validacion/pared_media', .1, .08, None, 'validation', None),
                   ('base/original', .1, .08, dt_reference, 'base', None)]
    definitions += [(f'dominio/D{round(d*100):03d}', d, .08, dt_reference, 'domain', None)
                    for d in [.1, .5, 1.0]]
    extra_domains={'dominio/entrada_larga':{'xmin':-4.1},
                   'dominio/salida_larga':{'xmax':15.},
                   'dominio/fronteras_lejanas':{'ymax':5.1,'zmin':-2.1,'zmax':4.1}}
    definitions += [(name,.5,.08,dt_reference,'domain',None) for name in extra_domains]
    definitions += [(f'malla/{name}', reference, h, dt_reference, 'mesh', None)
                    for name,h in [('gruesa', .08*math.sqrt(2)), ('media', .08), ('fina', .08/math.sqrt(2))]]
    definitions += [(f'temporal/{name}', reference, .08, dt, 'time', 'malla/media')
                    for name,dt in [('dt',dt_reference), ('dt_mitad',dt_reference/2), ('dt_cuarto',dt_reference/4)]]
    manifest = []
    for name,lateral,h,dt,role,mesh_source in definitions:
        case = dest/name
        for directory in ['0', 'constant/geometry', 'system']:
            (case/directory).mkdir(parents=True, exist_ok=True)
        for f in SOURCE.rglob('*'):
            if f.is_file() and f.name not in ['Allmesh','Allrun']:
                shutil.copy2(f, case/f.relative_to(SOURCE))
        extensions=extra_domains.get(name,reference_extensions if role in ['mesh','time'] else None)
        (case/'system/blockMeshDict').write_text(block_mesh(h,lateral,extensions))
        (case/'system/snappyHexMeshDict').write_text(snappy)
        # Dos etapas que leen el mismo núcleo: no pueden divergir sus parámetros.
        for suffix, cast, snap, layers in [('snap','on','on','off'),('layers','off','off','on')]:
            stage = snappy
            for k,v in [('castellatedMesh',cast),('snap',snap),('addLayers',layers)]:
                stage = set_entry(stage,k,v)
            (case/f'system/snappyHexMeshDict.{suffix}').write_text(stage)
        (case/'system/meshQualityDict').write_text(quality)
        solution = (SOURCE/'system/fvSolution').read_text().replace('smoother        GaussSeidel;', 'smoother        DICGaussSeidel;')
        (case/'system/fvSolution').write_text(solution)
        funcs = (ROOT/'plantillas/functions').read_text()
        (case/'system/functions').write_text(funcs)
        control = (SOURCE/'system/controlDict').read_text()
        for key,value in [('endTime',.02 if role=='validation' else end), ('writePrecision',16),
                          ('timePrecision',14), ('writeInterval',.002 if role=='validation' else .01)]:
            control = set_entry(control,key,value)
        if dt:
            for k,v in [('adjustTimeStep','no'),('deltaT',dt),('maxDeltaT',dt),('writeControl','runTime')]:
                control = set_entry(control,k,v)
        (case/'system/controlDict').write_text(control)
        # Es plantilla ilustrativa; ninguna descomposición se realiza ahora.
        (case/'system/decomposeParDict').write_text('FoamFile { format ascii; class dictionary; object decomposeParDict; }\nnumberOfSubdomains 4;\nmethod scotch;\n')
        meta = dict(name=name, role=role, status='PREPARADO_NO_VALIDADO',
                    lateral_m=lateral, background_nominal_m=h, surface_level=5, edge_level=6,
                    surface_nominal_m=h/32, edge_nominal_m=h/64,
                    wake_near_nominal_m=h/8, wake_far_nominal_m=h/4,
                    layer_first_m=1.6e-5, layer_count=16, expansion=1.30,
                    layer_total_nominal_m=1.6e-5*(1.3**16-1)/.3,
                    dt_s=dt, end_s=.02 if role=='validation' else end,
                    domain_extensions=extensions or {},
                    parameters_provisional=role!='validation', mesh_source=mesh_source,
                    geometry_sha256=sha(case/'constant/geometry/espejo.stl'),
                    original_geometry_sha256=sha(SOURCE/'constant/geometry/espejo.stl'))
        meta['mesh_signature'] = mesh_signature(case)
        (case/'case.json').write_text(json.dumps(meta,indent=2)+'\n')
        (case/'ESTADO.txt').write_text('PREPARADO, NO VALIDADO. Sin malla ni resultados.\nNo ejecutar sin autorización. Ver informe y herramientas de la raíz de etapa2_cluster.\n')
        for script, action in [('Allmesh','mesh-snap'),('Alllayers','mesh-layers'),('Allrun','solve'),('Allresume','resume')]:
            # Resuelve herramientas al trasladar el paquete completo, sin rutas del PC.
            wrapper = f'''#!/usr/bin/env python3
from pathlib import Path
import os,sys
p=Path(__file__).resolve().parent
root=next(x for x in p.parents if (x/'tools/run_case.py').is_file())
os.execv(sys.executable,[sys.executable,str(root/'tools/run_case.py'),'{action}','--case',str(p),*sys.argv[1:]])
'''
            (case/script).write_text(wrapper); (case/script).chmod(0o755)
        manifest.append(meta)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest',type=Path,default=ROOT/'casos')
    parser.add_argument('--lateral-reference',type=float,default=.5)
    parser.add_argument('--dt',type=float,default=1e-6)
    parser.add_argument('--end',type=float,default=.1)
    parser.add_argument('--reference-extensions',type=Path,help='JSON con extensiones exteriores ya seleccionadas para malla/temporal')
    args=parser.parse_args()
    assert math.isfinite(args.lateral_reference) and args.lateral_reference>=.1
    assert math.isfinite(args.dt) and math.isfinite(args.end) and 0<args.dt<args.end
    ext=json.loads(args.reference_extensions.read_text()) if args.reference_extensions else None
    if ext:
        limits={'xmin':(-2.1,-1),'xmax':(10,1),'ymax':(2.6,1),'zmin':(-1.1,-1),'zmax':(2.1,1)}
        assert set(ext)<=set(limits)
        for k,v in ext.items():assert math.isfinite(v) and (v-limits[k][0])*limits[k][1]>0
    print(f'{len(prepare(args.dest,args.lateral_reference,args.dt,args.end,ext))} configuraciones materializadas, sin ejecutar OpenFOAM.')
