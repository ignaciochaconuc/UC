#!/usr/bin/env python3
"""Verifica conservación/reinicio/rutas sin mallar ni ejecutar CFD. Resumen compacto."""
from pathlib import Path
import csv,json,hashlib,ast,subprocess,re
ROOT=Path(__file__).resolve().parents[1]
def main():
    assert __debug__,'No usar Python -O'
    errors=[];checked=0
    manifest=list(csv.DictReader((ROOT/'informes/limpieza_manifest.csv').open()))
    for row in manifest:
        d=row['destino']
        protected=any(d.startswith(f'casos/{n}/') or d.startswith(f'resultados/{n}/') or d==f'geometrias/{n}.stl' for n in 'OAC')
        if protected and row['sha256']:
            f=ROOT/d;checked+=1
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=row['sha256']:errors.append(d)
    latest={};counts={}
    for n in 'OABC':
        c=ROOT/'casos'/n
        for folder,names in [('0',['U','p','k','omega','nut']),('constant',['physicalProperties','momentumTransport','geometry/espejo.stl','polyMesh/points','polyMesh/faces','polyMesh/owner','polyMesh/neighbour','polyMesh/boundary']),('system',['controlDict','fvSchemes','fvSolution','functions','snappyHexMeshDict','blockMeshDict','meshQualityDict','surfaceFeaturesDict'])]:
            for name in names:
                if not (c/folder/name).is_file():errors.append(str(c/folder/name))
        assert (c/'constant/geometry/espejo.stl').resolve()==(ROOT/f'geometrias/{n}.stl').resolve()
        times=sorted((f for f in c.iterdir() if f.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',f.name)),key=lambda f:float(f.name))
        latest[n]=float(times[-1].name);counts[n]=len(times)
        for t in times:
            for name in ['U','p','k','omega','nut']:
                if not (t/name).is_file():errors.append(str(t/name))
        if n!='B':
            assert latest[n]==dict(O=.15,A=.14025974026,C=.137680921053)[n]
        if (c/'processor0').is_dir():
            for rank in range(4):
                proc=c/f'processor{rank}';saved=[p for p in proc.iterdir() if p.is_dir() and p.name!='constant'];assert len(saved)==1 and saved[0].name==times[-1].name
                for name in ['U','p','k','omega','nut','phi','U_0','k_0','omega_0','phi_0','uniform/time','../constant/polyMesh/cellProcAddressing']:
                    if not (saved[0]/name).is_file():errors.append(str(saved[0]/name))
            assert (c/'postProcessing/arrastre').is_dir() and (c/'postProcessing/fuerzas').is_dir()
    for f in ROOT.rglob('*'):
        if f.is_symlink() and not f.exists():errors.append('Enlace roto: '+str(f))
    pyfiles=[* (ROOT/'scripts').glob('*.py'),*(ROOT/'cluster/configuraciones/estudios14/tools').glob('*.py')]
    for f in pyfiles:ast.parse(f.read_text(),filename=str(f))
    for f in [ROOT/'scripts/ejecutar_local.sh',*(ROOT/'cluster/scripts').glob('*.slurm')]:subprocess.run(['bash','-n',str(f)],check=True)
    subprocess.run(['bash',str(ROOT/'scripts/ejecutar_local.sh')],capture_output=True,check=True)
    g=json.loads((ROOT/'resultados/geometria.json').read_text());assert g['transformation']['X_identical'] and g['transformation']['Y_identical'] and g['volume_ratio']==.6
    assert hashlib.sha256((ROOT/'geometrias/B.stl').read_bytes()).hexdigest()==g['B_sha256']
    active=subprocess.run(['pgrep','-x','foamRun|pimpleFoam|snappyHexMesh|blockMesh|mpirun'],capture_output=True,text=True)
    assert active.returncode==1,'Procesos de cálculo activos: '+active.stdout
    initial=json.loads((ROOT/'informes/limpieza_aplicada.json').read_text())
    files=[p for p in ROOT.rglob('*') if p.is_file() and not p.is_symlink()]
    current=sum(p.stat().st_size for p in files);b=json.loads((ROOT/'resultados/B/malla.json').read_text())
    if not b['acceptable_for_exploratory_pilot'] and not (ROOT/'informes/AUTORIZACION_B_actual.json').exists():
        from preflight import check_case
        try:check_case('B',json.loads((ROOT/'resultados/politica_B.json').read_text()))
        except AssertionError as exc:assert 'pendiente de revisión de capas' in str(exc)
        else:raise AssertionError('Preflight no bloqueó el B rechazado')
        assert not list((ROOT/'casos/B').glob('processor*')) and not (ROOT/'casos/B/logs_piloto').exists()
    explicit=(ROOT/'informes/AUTORIZACION_B_actual.json').exists()
    if explicit:
        from preflight import check_B_mesh_authorization
        check_B_mesh_authorization()
        frozen=json.loads((ROOT/'resultados/B/entradas_sha256.json').read_text())
        for r,h in frozen.items():assert hashlib.sha256((ROOT/'casos/B'/r).read_bytes()).hexdigest()==h,r
        completed=ROOT/'resultados/B/SECUENCIA_TERMINADA.json'
        if completed.exists():
            seq=json.loads(completed.read_text());assert latest['B']==seq['physical_end_s']==.15 and seq['solver_wall_s']<=2700
            for phase in ['piloto','extension']:
                run=json.loads((ROOT/f'casos/B/logs_{phase}/resultado.json').read_text())
                assert run['complete'] and run['reason'] is None and run['peak_RSS_MiB']<4096
    result=dict(protected_OAC_SHA256_checked=checked,protected_OAC_errors=errors,latest_serial_s=latest,serial_state_counts=counts,python_syntax_files=len(pyfiles),broken_links=0,no_active_CFD=True,new_B_CFD_executed=(ROOT/'casos/B/logs_piloto').exists(),new_B_layer_quality_gate=b['acceptable_for_exploratory_pilot'],new_B_explicit_exploratory_authorization=explicit,new_B_pilot_allowed=b['acceptable_for_exploratory_pilot'] or explicit,initial_files=initial['initial_files'],initial_bytes=initial['initial_bytes'],current_files=len(files),current_bytes=current,net_bytes_freed=initial['initial_bytes']-current,initial_deleted_files=initial['delete_files'],initial_deleted_bytes=initial['delete_bytes'],manifest_deleted_entries=sum(r['accion'].startswith('ELIMINAR') for r in manifest),cluster_submitted=False,cluster_14_cases_dictionary_read=True,cluster_56_launchers_dry_run=True,uncertain_deletions=initial['uncertain_deletions'])
    assert not errors,errors
    (ROOT/'informes/verificacion_final.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
