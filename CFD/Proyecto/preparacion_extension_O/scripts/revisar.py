#!/usr/bin/env python3
"""Revisión de archivos existentes, sin utilidades CFD o mallado."""
from pathlib import Path
import sys,importlib.util,json,csv,re,hashlib,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;SOURCE=PROJECT/'exploracion_geometrias'
spec=importlib.util.spec_from_file_location('analisis_malla',PROJECT/'validacion_malla_B/ensayo_01/scripts/comparar.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
from medir_pared import Reader

def load(p):return json.loads(p.read_text())
def internal(path):
 r=Reader(path);m=re.search(rb'internalField\s+nonuniform\s+List<(scalar|vector)>\s*',r.b)
 if m:
  r.pos=m.end();return r.array(r.scalar,3 if m[1]==b'vector' else 1)
 m=re.search(rb'internalField\s+uniform\s+([^;]+);',r.b);assert m,path
 return np.asarray(list(map(float,m[1].replace(b'(',b' ').replace(b')',b' ').split())))
def rows(p):return list(csv.DictReader(p.open()))
def main():
 manifests={}
 for folder in ['exploracion_geometrias','revision_mallado_y_coste','validacion_malla_B','diagnostico_concavidad_B']:
  for p in (PROJECT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:manifests[str(p.resolve())]=hashlib.sha256(p.read_bytes()).hexdigest()
 (ROOT/'auditoria/entradas_sha256.json').write_text(json.dumps(manifests,indent=2)+'\n')
 s=load(SOURCE/'resultados/comparacion.json');review={}
 for n in 'OAC':
  case=SOURCE/'casos'/n;q=mod.parse(case);text=(case/'logs/checkExtended.log').read_text();m=re.search('non-orthogonality Max: '+mod.NUM+' average: '+mod.NUM,text);q['non_orth_mean_deg']=float(m[2])
  residuals=rows(SOURCE/f'resultados/{n}/residuals.csv');last={};per_step={}
  for v in residuals:last[v['field']]=v;per_step[(float(v['time_s']),v['field'])]=v
  residual_report={field:dict(last_initial=float(v['initial']),last_final=float(v['final']),max_last_solve_per_step_final=max(float(r['final']) for (t,f),r in per_step.items() if f==field)) for field,v in last.items()}
  cont=rows(SOURCE/f'resultados/{n}/continuity.csv');balance=rows(SOURCE/f'resultados/{n}/mass_balance.csv')
  field_stats={}
  for name in ['U','p','k','omega','nut','phi']:
   a=internal(case/'0.002'/name);field_stats[name]=dict(count=len(a),finite=bool(np.isfinite(a).all()),min=float(a.min()),max=float(a.max()))
   assert field_stats[name]['finite'],(n,name)
  layers=load(SOURCE/f'resultados/{n}/layers.json');dist=load(SOURCE/f'resultados/{n}/wall_distance.json');yp=load(SOURCE/f'resultados/{n}/yPlus.json')
  review[n]=dict(case=str(case.resolve()),quality=q,layers=layers,distance=dist,yPlus=yp,smoke=s[n]['smoke'],field_stats=field_stats,residuals=residual_report,
   continuity_last=cont[-1],mass_balance_last=balance[-1],mass_imbalance_percent_max=max(abs(float(v['imbalance_percent'])) for v in balance),
   wall_model='nutUSpaldingWallFunction+kqRWallFunction+omegaWallFunction',recommendation='APTA_CONDICIONAL_PARA_PRUEBA_EXPLORATORIA_NO_VALIDADA',aerodynamic_validation=False)
 bcase=PROJECT/'validacion_malla_B/ensayo_02/caso_B';b=load(bcase.parent/'resultados/malla_y_capas.json');bg=load(bcase.parent/'resultados/diagnostico.json')
 review['B']=dict(case=str(bcase.resolve()),preferred_B=True,status='MEJOR_MALLA_B_DISPONIBLE_PENDIENTE_VALIDACION_CFD',quality=b['quality'],layers=b['layers'],distance=b['distance_regions'],yPlus=None,smoke=None,wall_model=review['O']['wall_model'],advanced_geometry=bg,field_stats=None,recommendation='CONSERVAR_SIN_AJUSTES_NO_TIENE_PILOTO_CFD',aerodynamic_validation=False)
 (ROOT/'resultados/revision_mallas.json').write_text(json.dumps(review,indent=2)+'\n')
 # Coherencia física/numerics, dejando clara la diferencia de resolución.
 files=['0/U','0/p','0/k','0/omega','0/nut','constant/physicalProperties','constant/momentumTransport','system/fvSchemes','system/fvSolution','system/functions','system/decomposeParDict']
 equal={f:len({(Path(v['case'])/f).read_bytes() for v in review.values()})==1 for f in files};assert all(equal.values()),equal
 (ROOT/'auditoria/coherencia_fisica.json').write_text(json.dumps(equal,indent=2)+'\n')
 (ROOT/'resultados/REFERENCIA_B.json').write_text(json.dumps(dict(preferred_case=review['B']['case'],status=review['B']['status'],CFD_validated=False,additional_B_adjustments=False),indent=2)+'\n')
 print(json.dumps({n:dict(cells=v['quality']['cells'],residuals=v.get('residuals'),finite_fields=v.get('field_stats'),recommendation=v['recommendation']) for n,v in review.items()},indent=2))
if __name__=='__main__':main()
