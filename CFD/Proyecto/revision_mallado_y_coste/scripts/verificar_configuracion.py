#!/usr/bin/env python3
"""Solo lectura de diccionarios, surfaceCheck y extracción de aristas; no malla volumétrica ni CFD."""
from pathlib import Path
import subprocess,json,os,time
ROOT=Path(__file__).resolve().parents[1]
def main():
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    records=[]
    for n in 'OABC':
        c=ROOT/'casos_mallado'/n;logs=c/'logs';logs.mkdir(exist_ok=True)
        files=[*sorted((c/'0').iterdir()),*sorted((c/'system').iterdir()),c/'constant/physicalProperties',c/'constant/momentumTransport']
        with (logs/'diccionarios.log').open('x') as out:
            for f in files:
                cmd=['foamDictionary',str(f.relative_to(c)),'-expand'];result=subprocess.run(cmd,cwd=c,stdout=out,stderr=subprocess.STDOUT,timeout=20)
                records.append(dict(case=n,command=cmd,returncode=result.returncode));assert result.returncode==0,f
        for label,cmd in [('surfaceCheck',['surfaceCheck','-checkSelfIntersection','constant/geometry/espejo_regiones.stl']),('surfaceFeatures',['surfaceFeatures'])]:
            with (logs/(label+'.log')).open('x') as out:
                start=time.monotonic();p=subprocess.run(cmd,cwd=c,stdout=out,stderr=subprocess.STDOUT,timeout=30)
                records.append(dict(case=n,command=cmd,returncode=p.returncode,wall_seconds=time.monotonic()-start));assert p.returncode==0
        s=(logs/'surfaceCheck.log').read_text();assert 'Surface is closed' in s and 'Surface is not self-intersecting' in s
        assert not (c/'constant/polyMesh').exists()
    (ROOT/'auditoria/comandos_estaticos.json').write_text(json.dumps(records,indent=2)+'\n')
    print('Diccionarios y cuatro superficies verificados. No se generaron mallas volumétricas ni campos CFD.')
if __name__=='__main__':main()
