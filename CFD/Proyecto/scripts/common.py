import hashlib
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('Las verificaciones requieren Python sin -O/PYTHONOPTIMIZE')

def digest(paths):
    h=hashlib.sha256()
    for path in paths:
        path=Path(path)
        h.update(path.name.encode()+b'\0')
        with path.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def mesh_digest(case):
    root=Path(case)/'constant/polyMesh'
    return digest(root/n for n in ['points','faces','owner','neighbour','boundary'])

def physics_digest(case):
    case=Path(case)
    return digest(case/n for n in ['0/U','0/p','0/k','0/omega','0/nut',
        'constant/physicalProperties','constant/momentumTransport',
        'system/fvSchemes','system/fvSolution','system/functions'])

def mesh_config_digest(case):
    case=Path(case)
    names=['constant/geometry/espejo.stl','system/blockMeshDict',
        'system/snappyHexMeshDict','system/meshQualityDict','system/surfaceFeaturesDict']
    names += [n for n in ['system/snappyHexMeshDict.snap','system/snappyHexMeshDict.layers'] if (case/n).is_file()]
    return digest(case/n for n in names)

def load(path): return json.loads(Path(path).read_text())

def save(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f: json.dump(value,f,indent=2); f.write('\n')

def verify_certificate(case, filename):
    cert=load(Path(case)/filename)
    assert cert['mesh_digest']==mesh_digest(case), 'La malla cambió desde la revisión'
    assert cert['mesh_config_digest']==mesh_config_digest(case), 'Cambió la configuración de malla'
    if 'physics_digest' in cert:
        assert cert['physics_digest']==physics_digest(case), 'Cambió la formulación o campos iniciales'
    return cert
