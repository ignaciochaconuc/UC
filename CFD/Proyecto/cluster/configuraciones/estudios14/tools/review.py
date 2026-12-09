#!/usr/bin/env python3
"""Registra revisión técnica sobre evidencias existentes. Nunca genera mallas ni flujo."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
from common import load,save,mesh_digest,mesh_config_digest,physics_digest,verify_certificate

def layer_failures(stats):
    errors=[]
    for name in ['all','curved']:
        r=stats['regions'][name]
        if r.get('layer_coverage_area',0)<.95:errors.append(name+': cobertura de capas <95% del área')
        if r.get('layers_12_or_more_area',0)<.90:errors.append(name+': menos de90% del área con ≥12 capas')
    return errors

def wall_failures(stats):
    return [name+': menos de95% del área con y+≤2' for name in ['all','curved']
            if stats['regions'][name].get('yPlus_area_le',{}).get('2',0)<.95]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['mesh','wall'])
    p.add_argument('--case',type=Path,required=True);p.add_argument('--stats',type=Path,required=True)
    p.add_argument('--reviewer',required=True);p.add_argument('--notes',required=True)
    p.add_argument('--distance-stats',type=Path,help='JSON de medir_pared.py (obligatorio para revisar malla)')
    p.add_argument('--allow-extended-flags',action='store_true')
    args=p.parse_args();c=args.case.resolve();stats=load(args.stats)
    assert len(args.notes.strip())>=80,'Documentar revisión espacial y excepciones, no solo una aprobación'
    source=Path(stats['source']);assert source.is_file(),'Falta el VTK que sustenta las estadísticas'
    assert source.resolve().is_relative_to(c/'VTK'),'El VTK no pertenece al caso revisado'
    verify_certificate(c,'artifacts/vtk_export.json')
    assert hashlib.sha256(source.read_bytes()).hexdigest()==stats['source_sha256'],'El VTK cambió'
    cert=dict(mesh_digest=mesh_digest(c),mesh_config_digest=mesh_config_digest(c),
              reviewer=args.reviewer,notes=args.notes,stats=stats,
              criteria_note='Criterios de proyecto propuestos, no umbrales universales de OpenFOAM')
    if args.kind=='mesh':
        evidence=verify_certificate(c,'artifacts/layers_complete.json')
        assert not layer_failures(stats),'; '.join(layer_failures(stats))
        assert args.distance_stats is not None,'Falta medir geométricamente distancia del centro a la pared'
        distances=load(args.distance_stats)
        assert distances['mesh_digest']==mesh_digest(c),'Distancias de otra malla'
        for region in ['all','curved']:
            metric=distances['regions'][region]
            assert 0<metric['center_distance_m']['p95_area']<=12e-6,'Distancia centro-pared p95>12µm'
            assert 0<metric['normal_span_m']['p95_area']<=24e-6,'Extensión normal de primera celda p95>24µm'
        cert['wall_cell_geometry']=distances
        assert evidence['checks']['check_standard'] and evidence['checks']['check_quality'],'Falló calidad estándar/configurada'
        logs=c/evidence['run']
        if not evidence['checks']['check_extended']:
            assert args.allow_extended_flags,'Revisión ampliada no aprobada. Inspeccionar y justificar flags específicos'
            text=(logs/'check_extended.log').read_text()
            flags=[line for line in text.splitlines() if '***' in line]
            assert flags and all('small determinant' in line or 'Concave cells' in line for line in flags), 'Hay errores ampliados que no se pueden exceptuar por esta vía'
            assert 'Face tets OK.' in text and 'Cell volumes OK.' in text and 'Face pyramids OK.' in text,'Geometría inválida'
            cert['extended_flags_reviewed']=flags
        evidence_dir=c/'artifacts/mesh_review_evidence';evidence_dir.mkdir(exist_ok=False)
        for f in logs.glob('check_*.log'):shutil.copy2(f,evidence_dir/f.name)
        shutil.copy2(args.stats,evidence_dir/'wall_layers.json')
        shutil.copy2(args.distance_stats,evidence_dir/'wall_cell_geometry.json')
        cert['status']='MESH_REVIEWED_REQUIRES_FLOW_VALIDATION'
        save(c/'artifacts/mesh_accepted.json',cert)
    else:
        verify_certificate(c,'artifacts/mesh_accepted.json')
        assert load(c/'case.json')['role']=='validation','Validar pared usando un caso piloto independiente'
        assert not wall_failures(stats),'; '.join(wall_failures(stats))
        # Archivo VTK del tiempo físico final; evitar validar con el campo inicial o un índice.
        time=float(source.stem.rsplit('_',1)[1]);end=load(c/'case.json')['end_s']
        assert time>=end,'La evidencia de y+ no alcanza el fin del piloto'
        files=list((c/'postProcessing/arrastre').glob('*/forceCoeffs.dat'))
        assert files,'Faltan fuerzas del piloto'
        times=[float(l.split()[0]) for f in files for l in f.read_text().splitlines() if l.strip() and not l.startswith('#')]
        assert times and max(times)>=end,'Piloto incompleto'
        cert.update(physics_digest=physics_digest(c),time_s=time,status='WALL_REVIEWED_PILOT_ONLY_NOT_CONVERGED')
        save(c/'artifacts/wall_validated.json',cert)
    print(cert['status'])

if __name__=='__main__':main()
