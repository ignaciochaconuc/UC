from pathlib import Path
import json,shutil,re,hashlib,difflib
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent
SOURCES={n:PROJECT/f'exploracion_geometrias/casos/{n}' for n in 'AC'}
SOURCES.update(B=PROJECT/'validacion_malla_B/ensayo_02/caso_B',O=PROJECT/'extension_O_010/caso_O_extension')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def change(p,key,value):
 text=p.read_text();new,n=re.subn(r'(?m)^'+key+r'\s+[^;]+;',f'{key} {value};',text);assert n==1;(p).write_text(new)
def main():
 original={}
 for folder in ['exploracion_geometrias','extension_O_010','preparacion_extension_O','validacion_malla_B','diagnostico_concavidad_B','revision_mallado_y_coste']:
  for p in (PROJECT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:original[str(p.resolve())]=sha(p)
 (ROOT/'auditoria/originales_sha256.json').write_text(json.dumps(original,indent=2))
 copied={};comparability={}
 for n,s in SOURCES.items():
  c=ROOT/'casos'/n;c.mkdir(exist_ok=False)
  for p in s.iterdir():
   if p.is_dir() and (p.name in ['constant','system','postProcessing'] or re.fullmatch(r'\d+(?:\.\d+)?',p.name) or p.name in [f'processor{i}' for i in range(4)]):shutil.copytree(p,c/p.name,ignore=shutil.ignore_patterns('__pycache__'))
  (c/'espejo.foam').touch();before=(c/'system/controlDict').read_text()
  start={'A':.002,'C':.002,'B':0.,'O':.1}[n];dt=2e-7
  if start:
   text=(c/f'processor0/{start:g}/uniform/time').read_text();dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',text)[1])
   for i in range(4):assert (c/f'processor{i}/{start:g}/phi_0').is_file()
  for k,v in [('startTime',f'{start:g}'),('endTime','.002' if n=='B' else '.15'),('deltaT',f'{dt:.12g}'),('writeInterval','.002' if n=='B' else '.005'),('stopAt','endTime')]:change(c/'system/controlDict',k,v)
  (ROOT/f'auditoria/{n}_control.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True),(c/'system/controlDict').read_text().splitlines(True))))
  for f in c.rglob('*'):
   if f.is_file() and f.relative_to(c) not in [Path('system/controlDict'),Path('espejo.foam')]:assert sha(f)==sha(s/f.relative_to(c))
  copied[n]={str(f.relative_to(c)):sha(f) for f in c.rglob('*') if f.is_file()}
  names=['constant/physicalProperties','constant/momentumTransport','system/fvSchemes','system/fvSolution','system/functions','system/decomposeParDict']+[f'0/{k}' for k in ['U','p','k','omega','nut']]
  comparability[n]={f:sha(c/f)==sha(SOURCES['O']/f) for f in names}
  assert all(comparability[n].values()),(n,comparability[n])
  policy=json.loads((PROJECT/'extension_O_010/resultados/politica_parada.json').read_text());cap={'A':2100,'C':2100,'B':2700,'O':1200}[n]
  policy.update(start_s=start,target_s=.002 if n=='B' else .15,max_wall_seconds=cap,request_stop_at_wall_seconds=cap-30,review_times_s=[v for v in [.002,.01,.025,.05,.075,.1,.125,.15] if start<v<=policy.get('target_s',.15)])
  (ROOT/f'resultados/politica_{n}.json').write_text(json.dumps(policy,indent=2))
 (ROOT/'auditoria/copias_sha256.json').write_text(json.dumps(copied,indent=2));(ROOT/'auditoria/comparabilidad.json').write_text(json.dumps(comparability,indent=2))
 (ROOT/'auditoria/fuentes.json').write_text(json.dumps({n:str(s.resolve()) for n,s in SOURCES.items()},indent=2))
 shutil.copy2('/home/chaco/.codex/attachments/2f3bf86d-813f-48a7-8258-38db6f1941a2/Pasted text.txt',ROOT/'auditoria/autorizacion.txt')
 print('Copias independientes listas; física, BC, modelo, esquemas y fuerzas idénticos byte a byte.')
if __name__=='__main__':main()
