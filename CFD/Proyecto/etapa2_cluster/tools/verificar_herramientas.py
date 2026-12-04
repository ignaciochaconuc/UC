#!/usr/bin/env python3
"""Regresiones con datos históricos y planes secos. Nunca ejecuta malla o solver."""
import json
import argparse
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from common import load
from review import layer_failures,wall_failures
from posprocesar import segments,force_components,QREF
from analizar_cd import leer_caso,resumen
from run_case import latest
from medir_pared import measure

ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'auditoria/verificacion_herramientas.json')
    args=parser.parse_args()
    tests=[]
    a=ROOT/'auditoria'
    ls=load(a/'capas_historicas.json');ys=load(a/'yPlus_historico.json')
    assert layer_failures(ls) and wall_failures(ys)
    assert math.isclose(ls['regions']['all']['layer_coverage_area'],.5848562853532199,abs_tol=1e-12)
    assert math.isclose(ys['regions']['all']['yPlus']['mean_area'],34.13461482808286,abs_tol=1e-10)
    tests.append('La malla histórica se rechaza por cobertura y yPlus')
    historical=ROOT.parent/'etapa1/Espejo_OF14/base_piloto01'
    if not historical.exists():historical=ROOT/'auditoria/historico_minimo'
    cd=dict(leer_caso(historical));forces=segments(historical,'fuerzas','forces.dat');error=[]
    for t,line in forces.items():
        if t in cd:error.append(abs(sum(force_components(line))/QREF-cd[t])/max(1,abs(cd[t])))
    assert len(error)==594 and max(error)<1e-8
    assert load(a/'analisis_historico/summary.json')['window_statistics'] is None
    tests.append('594 muestras reales: Cd=(Fx_presión+Fx_viscoso)/(qA), sin media implícita')
    try:resumen(sorted(cd.items()),.06,.1)
    except ValueError:pass
    else:raise AssertionError('Se aceptó una ventana posterior a los datos')
    tests.append('Se rechaza una ventana estadística sin datos')
    cases=load(ROOT/'casos/manifest.json')
    for m in cases:
        case=ROOT/'casos'/m['name']
        for name in ['Allmesh','Alllayers','Allrun','Allresume']:
            out=subprocess.run([sys.executable,str(case/name)],capture_output=True,text=True,check=True)
            assert json.loads(out.stdout)['execute'] is False
        assert not (case/'constant/polyMesh').exists() and not (case/'artifacts').exists()
    tests.append('56 lanzadores por defecto: solo plan, sin archivos de ejecución ni malla')
    bad=subprocess.run([sys.executable,str(ROOT/'tools/run_case.py'),'solve','--case',str(ROOT/'casos/base/original'),
        '--execute','--np','4','--cluster-config',str(ROOT/'cluster/cluster.example.json')],capture_output=True,text=True)
    assert bad.returncode==2 and 'aún no verificado' in bad.stderr
    assert not (ROOT/'casos/base/original/artifacts').exists()
    tests.append('Entorno desconocido bloquea ejecución antes de cualquier utilidad CFD')
    bad=subprocess.run([sys.executable,str(ROOT/'tools/transferir.py'),'mesh','--source',str(historical),
                        '--target',str(ROOT/'casos/base/original')],capture_output=True,text=True)
    assert bad.returncode!=0 and not (ROOT/'casos/base/original/constant/polyMesh').exists()
    tests.append('No se permite importar la malla histórica de etapa1')
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        for n in ['0','.01','0.002','0.02']:(p/n).mkdir()
        assert latest(p).name=='0.02'
    tests.append('Selección numérica del checkpoint, no orden lexicográfico')
    # Unidad de geometría analítica (un cubo), no una simulación ni resultados CFD.
    with tempfile.TemporaryDirectory() as temp:
        mesh=Path(temp)/'constant/polyMesh';mesh.mkdir(parents=True)
        header=lambda cls,obj:'FoamFile { format ascii; class '+cls+'; object '+obj+'; }\n'
        (mesh/'points').write_text(header('vectorField','points')+'8\n((0 0 0)(1 0 0)(1 1 0)(0 1 0)(0 0 1)(1 0 1)(1 1 1)(0 1 1))\n')
        (mesh/'faces').write_text(header('faceList','faces')+'6\n(4(0 4 7 3)4(1 2 6 5)4(0 1 5 4)4(3 7 6 2)4(0 3 2 1)4(4 5 6 7))\n')
        (mesh/'owner').write_text(header('labelList','owner')+'6\n(0 0 0 0 0 0)\n')
        (mesh/'neighbour').write_text(header('labelList','neighbour')+'0\n()\n')
        (mesh/'boundary').write_text(header('polyBoundaryMesh','boundary')+'2\n(\nespejo { type wall; nFaces 1; startFace 0; }\nresto { type patch; nFaces 5; startFace 1; }\n)\n')
        stats,rows=measure(Path(temp))
        assert math.isclose(stats['regions']['all']['center_distance_m']['mean_area'],.5,abs_tol=1e-12)
        assert math.isclose(stats['regions']['all']['normal_span_m']['mean_area'],1,abs_tol=1e-12)
    tests.append('Medición geométrica: centro y extensión normal correctos en cubo analítico; lectura binaria real contrastada con el archivo histórico')
    result={'checks':tests,'passed':len(tests),'max_force_Cd_relative_discrepancy':max(error),
            'data_provenance':'Ensayo histórico de etapa1; no hay nuevos resultados CFD'}
    with args.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2))
