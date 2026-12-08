from pathlib import Path
import shutil,json,hashlib,re,difflib,subprocess
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;PREVIOUS=PROJECT/'preparacion_extension_O';SOURCE=PREVIOUS/'caso_O_extension'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 originals={}
 for folder in ['preparacion_extension_O','exploracion_geometrias','revision_mallado_y_coste','validacion_malla_B','diagnostico_concavidad_B']:
  for p in (PROJECT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:originals[str(p.resolve())]=digest(p)
 (ROOT/'auditoria/originales_sha256.json').write_text(json.dumps(originals,indent=2)+'\n')
 result=json.loads((SOURCE/'logs_extension/resultado.json').read_text());assert result['complete'] and result['physical_end_s']==.05
 c=ROOT/'caso_O_extension';c.mkdir(exist_ok=False)
 for p in SOURCE.iterdir():
  if p.is_dir() and (p.name in ['constant','system','postProcessing'] or re.fullmatch(r'[\d.eE+-]+',p.name) or p.name in [f'processor{i}' for i in range(4)]):shutil.copytree(p,c/p.name,ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copy2(SOURCE/'espejo.foam',c/'espejo.foam')
 time=(c/'0.05/uniform/time').read_text();dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',time)[1]);assert abs(float(re.search(r'(?m)^value\s+([^;]+)',time)[1])-.05)<1e-14
 original=(c/'system/controlDict').read_text();new=original
 for key,value in [('startTime','.05'),('endTime','.10'),('deltaT',format(dt,'.12g'))]:
  new,count=re.subn(r'(?m)^'+key+r'\s+[^;]+;',key+' '+value+';',new);assert count==1
 (c/'system/controlDict').write_text(new);(ROOT/'auditoria/controlDict.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),new.splitlines(True),fromfile='O_0.05/controlDict',tofile='O_0.10/controlDict')))
 copied={}
 for p in c.rglob('*'):
  if not p.is_file() or p.relative_to(c)==Path('system/controlDict'):continue
  src=SOURCE/p.relative_to(c);assert src.read_bytes()==p.read_bytes();copied[str(p.relative_to(c))]=digest(p)
 for i in range(4):
  t=(c/f'processor{i}/0.05/uniform/time').read_text();assert abs(float(re.search(r'(?m)^value\s+([^;]+)',t)[1])-.05)<1e-14
  for f in ['U','k','omega','phi']:
   assert (c/f'processor{i}/0.05/{f}_0').exists()
 (ROOT/'auditoria/copia_sha256.json').write_text(json.dumps(copied,indent=2)+'\n')
 policy=json.loads((PREVIOUS/'resultados/politica_parada.json').read_text());policy.update(start_s=.05,target_s=.10,max_wall_seconds=1200,request_stop_at_wall_seconds=1170,review_times_s=[.06,.075,.09,.10]);(ROOT/'resultados/politica_parada.json').write_text(json.dumps(policy,indent=2)+'\n')
 shutil.copy2(PREVIOUS/'scripts/supervision.py',ROOT/'scripts/supervision.py')
 runner=(PREVIOUS/'scripts/ejecutar_extension_autorizada.py').read_text().replace("processor{i}/0.002/uniform/time","processor{i}/0.05/uniform/time");(ROOT/'scripts/ejecutar_extension.py').write_text(runner)
 (ROOT/'auditoria/autorizacion.json').write_text(json.dumps(dict(scope='Solo O desde 0.05 hasta 0.10 s; 4 MPI locales; máximo 1200 s de solver y 4 GiB RSS',HEAD=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),source=str(SOURCE.resolve()),physics_and_mesh_identical=True,previous_data_preserved=True,dt_restart_s=dt),indent=2)+'\n')
 print('Copia íntegra preparada desde 0,05 s; malla, física y guardas conservadas.')
if __name__=='__main__':main()
