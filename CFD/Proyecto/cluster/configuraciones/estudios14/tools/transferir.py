#!/usr/bin/env python3
"""Copia una malla nueva revisada o su validación de pared; jamás copia una solución."""
import argparse
from pathlib import Path
import shutil
from common import load,save,verify_certificate,mesh_config_digest,mesh_digest,physics_digest
from preparar import set_entry

def import_mesh(source,target):
    cert=verify_certificate(source,'artifacts/mesh_accepted.json')
    assert mesh_config_digest(source)==mesh_config_digest(target),'Las configuraciones de mallado son diferentes'
    assert not (target/'constant/polyMesh').exists(),'Destino ya tiene malla; no sobrescribir'
    assert not list(target.glob('processor*')),'Destino descompuesto'
    shutil.copytree(source/'constant/polyMesh',target/'constant/polyMesh')
    for field in ['nSurfaceLayers','thickness','thicknessFraction']:
        assert not (target/'0'/field).exists(),'Ya existen datos de capas en destino'
        if (source/'0'/field).exists():shutil.copy2(source/'0'/field,target/'0'/field)
    if (source/'artifacts/mesh_review_evidence').exists():
        shutil.copytree(source/'artifacts/mesh_review_evidence',target/'artifacts/mesh_review_evidence')
    cert['imported_from']=str(source)
    save(target/'artifacts/mesh_accepted.json',cert)
    assert mesh_digest(source)==mesh_digest(target),'Copia de malla no idéntica'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['mesh','wall','pilot'])
    p.add_argument('--source',type=Path,required=True);p.add_argument('--target',type=Path,required=True)
    args=p.parse_args();s=args.source.resolve();t=args.target.resolve()
    assert (s/'case.json').is_file(),'Origen debe pertenecer a etapa2; no importar mallas de etapa1'
    if args.kind=='pilot':
        assert not t.exists(),'Piloto destino debe ser nuevo'
        t.mkdir(parents=True)
        for directory in ['0','system','constant/geometry']:shutil.copytree(s/directory,t/directory)
        for f in ['constant/physicalProperties','constant/momentumTransport','Allmesh','Alllayers','Allrun','Allresume','espejo.foam']:
            shutil.copy2(s/f,t/f)
        meta=load(s/'case.json');meta.update(role='validation',name='piloto/'+s.name,
                status='PREPARADO_NO_VALIDADO',dt_s=None,end_s=.02,mesh_source=None,parameters_provisional=False)
        save(t/'case.json',meta)
        f=t/'system/controlDict';text=f.read_text()
        for k,v in [('endTime',.02),('deltaT',2e-7),('maxDeltaT',2e-5),('adjustTimeStep','yes'),
                    ('writeControl','adjustableRunTime'),('writeInterval',.002),('stopAt','endTime')]:
            text=set_entry(text,k,v)
        f.write_text(text)
        import_mesh(s,t)
    elif args.kind=='mesh': import_mesh(s,t)
    else:
        cert=verify_certificate(s,'artifacts/wall_validated.json')
        verify_certificate(t,'artifacts/mesh_accepted.json')
        assert mesh_digest(s)==mesh_digest(t),'La validación de pared no corresponde a esta malla'
        assert physics_digest(s)==physics_digest(t),'La formulación/condiciones difieren del piloto'
        assert mesh_config_digest(s)==mesh_config_digest(t),'Configuración de malla distinta'
        cert['imported_from']=str(s);save(t/'artifacts/wall_validated.json',cert)
    print('Transferencia documentada; no se ejecutó CFD ni se copiaron tiempos de solución.')

if __name__=='__main__':main()
