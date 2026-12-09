"""Relee mallas/campos de capas y registros existentes; no ejecuta OpenFOAM."""
from pathlib import Path
import json,re
import numpy as np
from medir_pared import Reader,measure
from wall_stats import summarize
ROOT=Path(__file__).resolve().parents[1]
NUM=r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)'
def boundary(path,patch='espejo'):
    r=Reader(path)
    m=re.search(rb'\b'+patch.encode()+rb'\s*\{\s*type\s+\w+;\s*value\s+nonuniform\s+List<scalar>\s*',r.b)
    if m:r.pos=m.end();return r.array(r.scalar)
    m=re.search(rb'\b'+patch.encode()+rb'\s*\{\s*type\s+\w+;\s*value\s+uniform\s+([^;]+)',r.b)
    assert m,path
    return float(m[1])
def summarize_case(n):
    c=ROOT/'casos'/n; text=(c/'logs/checkExtended.log').read_text()
    def number(p):
        m=re.search(p+NUM,text);return float(m[1]) if m else None
    q=dict(cells=int(number(r'cells:\s*')),nonorth_max=number('non-orthogonality Max: '),skew_max=number('Max skewness = '),min_volume=number('Min volume = '),aspect_max=number('Max aspect ratio = '),concave_cells=int(number(r'Concave cells .*?number of cells: ') or 0),standard='Mesh OK.' in (c/'logs/checkMesh.log').read_text(),configured='Mesh OK.' in (c/'logs/checkQuality.log').read_text(),extended_flags=[v.strip() for v in text.splitlines() if '***' in v])
    distance,rows=measure(c);area=rows[:,5];rear=rows[:,2]>=-1e-5
    layers=boundary(c/'0/nSurfaceLayers');thick=boundary(c/'0/thickness')
    assert len(rows)==len(layers)==len(thick)
    regions={}
    for name,mask in [('total',np.ones(len(rows),bool)),('curva',~rear),('posterior_aprox_x0',rear)]:
        a=area[mask];v=layers[mask];regions[name]=dict(area_m2=float(a.sum()),coverage=float(a[v>=1].sum()/a.sum()),three_layers=float(a[v==3].sum()/a.sum()),layer_histogram_area={str(i):float(a[v==i].sum()/a.sum()) for i in range(4)},thickness_reported_m=summarize(thick[mask],a))
    return dict(quality=q,layers=regions,distance=distance,wall_model='nutUSpaldingWallFunction / kqRWallFunction / omegaWallFunction',region_method='Centro de cara x>=-10 micras: posterior aproximada; ponderación por área vectorial nativa')
def main():
    data={n:summarize_case(n) for n in 'OABC'}
    b=json.loads((ROOT/'resultados/B/malla.json').read_text())
    data['B']['quality'].update(confirmed_nonconvex=b['quality']['confirmed_nonconvex'])
    (ROOT/'resultados/mallas.json').write_text(json.dumps(data,indent=2))
    for n,v in data.items():print(n,v['quality'],{k:{s:r[s] for s in ['coverage','three_layers']} for k,r in v['layers'].items()})
if __name__=='__main__':main()
