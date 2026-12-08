#!/usr/bin/env python3
"""Segundo ensayo autorizado: única modificación del auxiliar de refinamiento."""
from pathlib import Path
import json,hashlib,shutil,difflib,subprocess,math
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];SOURCE=ROOT.parent/'ensayo_01/caso_B'
def block(text,key):
    start=text.index('{',text.index(key));depth=1;i=start+1
    while depth:
        depth+=int(text[i]=='{')-int(text[i]=='}');i+=1
    return text[start:i]
def main():
    records={}
    for folder in ['exploracion_geometrias','revision_mallado_y_coste','validacion_malla_B/ensayo_01','diagnostico_concavidad_B']:
        for p in (PROJECT/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:records[str(p.resolve())]=hashlib.sha256(p.read_bytes()).hexdigest()
    (ROOT/'auditoria/entradas_sha256.json').write_text(json.dumps(records,indent=2)+'\n')
    c=ROOT/'caso_B';c.mkdir(exist_ok=False);(c/'0').mkdir();(c/'constant').mkdir()
    for f in ['U','p','k','omega','nut']:shutil.copy2(SOURCE/'0'/f,c/'0'/f)
    shutil.copytree(SOURCE/'system',c/'system');shutil.copytree(SOURCE/'constant/geometry',c/'constant/geometry')
    for f in ['physicalProperties','momentumTransport']:shutil.copy2(SOURCE/'constant'/f,c/'constant'/f)
    p=c/'system/snappyHexMeshDict';old=p.read_text()
    before='anilloPosterior { type cylinder; point1 (-0.025 0 0); point2 (0.015 0 0); radius 0.095; }'
    after='anilloPosterior { type extrudedCircle; file "borde_auxiliar.eMesh"; radius 0.006; }'
    assert old.count(before)==1
    new=old.replace(before,after).replace('anilloPosterior { mode distance; levels ((0.004 5)(0.010 4)); }','anilloPosterior { mode distance; levels ((0.006 5)(0.014 4)); }')
    assert new!=old and 'levels ((0.004 5)(0.010 4))' not in new
    assert block(new,'addLayersControls')==block(old,'addLayersControls')
    assert block(new,'refinementSurfaces')==block(old,'refinementSurfaces')
    assert block(new,'snapControls')==block(old,'snapControls')
    assert 'nSmoothDisplacement' not in new
    p.write_text(new)
    # Polilínea circular CERRADA auxiliar; no es un nuevo sólido ni un STL del espejo.
    n=256;aux=c/'constant/geometry/borde_auxiliar.eMesh'
    with aux.open('x') as out:
        out.write('FoamFile { version 2.0; format ascii; class featureEdgeMesh; object borde_auxiliar.eMesh; }\n')
        out.write(str(n)+'\n(\n')
        for i in range(n):
            a=2*math.pi*i/n;out.write(f'(-0.005 {0.095*math.cos(a):.17g} {0.095*math.sin(a):.17g})\n')
        out.write(')\n'+str(n)+'\n(\n')
        for i in range(n):out.write(f'({i} {(i+1)%n})\n')
        out.write(')\n')
    for p in SOURCE.glob('constant/geometry/*.stl'):assert p.read_bytes()==(c/'constant/geometry'/p.name).read_bytes()
    for p in (SOURCE/'system').iterdir():
        if p.is_file() and p.name!='snappyHexMeshDict':assert p.read_bytes()==(c/'system'/p.name).read_bytes()
    (ROOT/'auditoria/cambio_unico.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='ensayo_01/system/snappyHexMeshDict',tofile='ensayo_02/system/snappyHexMeshDict')))
    (ROOT/'auditoria/preparacion.json').write_text(json.dumps(dict(HEAD=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),physical_STL_identical=True,layer_controls_identical=True,snap_controls_identical=True,rear_surface_level4_unchanged=True,quality_dict_identical=True,nSmoothDisplacement_unchanged=True,auxiliary_circle=dict(x_m=-.005,radius_m=.095,segments=n,tube_surface_radius_m=.006,distance_levels=[[.006,5],[.014,4]],intended_level5_tube_radius_m=.012),mesh_wall_limit_s=300,RSS_limit_GiB=4,CFD_authorized=False),indent=2)+'\n')
    print('Preparación verificada: única diferencia en selección auxiliar; STL, capas, snap y calidad idénticos.')
if __name__=='__main__':main()
