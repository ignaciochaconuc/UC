"""Auditoría de conservación, límites y estados finales; no ejecuta CFD."""
from pathlib import Path
import hashlib,json,re,subprocess,ast
ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    assert (ROOT/'resultados/SECUENCIA_TERMINADA.json').exists()
    active=subprocess.run(['pgrep','-a','-x','foamRun|snappyHexMesh|blockMesh|reconstructPar|foamPostProcess|foamToVTK'],capture_output=True,text=True)
    assert active.returncode==1,active.stdout
    original=json.loads((ROOT/'auditoria/originales_sha256.json').read_text())
    changed=[str(f) for name,digest in original.items() if not (f:=Path(name)).is_file() or sha(f)!=digest]
    assert not changed,changed
    copied=json.loads((ROOT/'auditoria/copias_sha256.json').read_text());casechecks={};states=[]
    for n in 'OABC':
        case=ROOT/'casos'/n;out=ROOT/'resultados'/n
        protected={r:d for r,d in copied[n].items() if r.startswith(('constant/','0/','system/')) and r!='system/controlDict'}
        alterations=[r for r,d in protected.items() if sha(case/r)!=d]
        assert not alterations,(n,alterations)
        result=json.loads((out/'series.json').read_text());fields=json.loads((out/'campos.json').read_text())
        assert result['peak_RSS_MiB']<4096
        assert result['solver_wall_s']<{'O':1200,'A':2100,'B':2700,'C':2100}[n]
        assert fields['all_saved_fields_finite']
        latest=[]
        for rank in range(4):
            base=case/f'processor{rank}'
            times=sorted((v for v in base.iterdir() if v.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',v.name)),key=lambda v:float(v.name))
            checkpoint=times[-1]
            required=['U','p','k','omega','nut','phi','U_0','k_0','omega_0','phi_0','uniform/time']
            missing=[v for v in required if not (checkpoint/v).is_file()]
            assert not missing,(n,str(checkpoint),missing)
            latest.append(float(checkpoint.name))
        assert len(set(latest))==1
        casechecks[n]=dict(protected_files=len(protected),changed=[],latest_checkpoint_s=latest[0],finite=True,
            total_solver_wall_s=result['solver_wall_s'],peak_RSS_MiB=result['peak_RSS_MiB'],alarms=result['alarms'])
        state=dict(design=n,physical_end_s=result['time_end_s'],latest_checkpoint_s=latest[0],
            reached_015=abs(result['time_end_s']-.15)<1e-8,solver_wall_s=result['solver_wall_s'],
            peak_RSS_MiB=result['peak_RSS_MiB'],statistical_convergence_proven=False,
            mesh_unchanged=True,originals_preserved=True,no_further_CFD=True,alarms=result['alarms'])
        (case/'ESTADO.json').write_text(json.dumps(state,indent=2));states.append(state)
    for f in (ROOT/'scripts').glob('*.py'):ast.parse(f.read_text(),str(f))
    audit=dict(original_files_checked=len(original),original_changed=[],cases=casechecks,
        no_OpenFOAM_processes_remaining=True,syntax_and_report_links='OK',cluster_used=False,meshing_executed=False)
    (ROOT/'auditoria/verificacion_final.json').write_text(json.dumps(audit,indent=2))
    (ROOT/'resultados/ESTADO_FINAL.json').write_text(json.dumps(states,indent=2))
    for doc in ROOT.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if not target.startswith(('http:','https:')):assert (doc.parent/target).exists(),target
    # Flush the final log before hashing it if stdout is redirected inside ROOT.
    print(json.dumps(audit,indent=2),flush=True)
    manifest=ROOT/'auditoria/manifest.sha256'
    with manifest.open('w') as f:
        for path in sorted(ROOT.rglob('*')):
            if path.is_file() and path!=manifest and '__pycache__' not in path.parts:f.write(f'{sha(path)}  {path.relative_to(ROOT)}\n')

if __name__=='__main__':main()
