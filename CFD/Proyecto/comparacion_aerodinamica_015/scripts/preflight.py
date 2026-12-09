from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]

def check_case(name,policy):
    case=ROOT/'casos'/name
    originals=json.loads((ROOT/'auditoria/copias_sha256.json').read_text())[name]
    for relative,digest in originals.items():
        if relative.startswith(('constant/','0/')) or relative in ['system/fvSchemes','system/fvSolution','system/functions','system/decomposeParDict']:
            assert hashlib.sha256((case/relative).read_bytes()).hexdigest()==digest,relative
    control=(case/'system/controlDict').read_text()
    for key,value in [('startFrom','latestTime'),('stopAt','endTime'),('maxCo','0.5')]:
        assert re.search(r'(?m)^'+key+r'\s+([^;]+)',control)[1].strip()==value,key
    assert float(re.search(r'(?m)^endTime\s+([^;]+)',control)[1])==policy['target_s']
    active=subprocess.run(['pgrep','-x','foamRun|snappyHexMesh|blockMesh'],capture_output=True,text=True)
    assert active.returncode==1,'Otro solver o mallador activo'
    assert policy['mpi_ranks']==4 and policy['max_aggregate_RSS_GiB']==4
    if policy['start_s']>0:
        for rank in range(4):
            state=case/f'processor{rank}/{policy["start_s"]:g}'
            for field in ['U','p','k','omega','nut','phi','U_0','k_0','omega_0','phi_0','uniform/time']:
                assert (state/field).is_file(),str(state/field)
            time_value=float(re.search(r'(?m)^value\s+([^;]+)',(state/'uniform/time').read_text())[1])
            assert abs(time_value-policy['start_s'])<1e-12
    if name=='B':
        source=ROOT.parent/'validacion_malla_B/ensayo_02/caso_B/constant/polyMesh'
        for filename in ['points','faces','owner','neighbour','boundary']:
            assert (case/'constant/polyMesh'/filename).read_bytes()==(source/filename).read_bytes(),filename
    return True
