from pathlib import Path
import hashlib,json,shutil,difflib,re
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];SOURCE=PROJECT/'validacion_malla_B/ensayo_02/caso_B'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def block(s,k):
 a=s.index('{',s.index(k));d=1;i=a+1
 while d:d+=int(s[i]=='{')-int(s[i]=='}');i+=1
 return s[a:i]
def main():
 records={}
 for folder in ['validacion_malla_B','exploracion_geometrias','comparacion_aerodinamica_015','extension_O_010','preparacion_extension_O','diagnostico_concavidad_B','revision_mallado_y_coste']:
  for f in (PROJECT/folder).rglob('*'):
   if f.is_file() and '__pycache__' not in f.parts:records[str(f.resolve())]=sha(f)
 (ROOT/'auditoria/originales_sha256.json').write_text(json.dumps(records,indent=2))
 c=ROOT/'caso_B';c.mkdir(exist_ok=False);(c/'0').mkdir();(c/'constant').mkdir()
 for name in ['U','p','k','omega','nut']:shutil.copy2(SOURCE/'0'/name,c/'0'/name)
 shutil.copytree(SOURCE/'system',c/'system');shutil.copytree(SOURCE/'constant/geometry',c/'constant/geometry')
 for name in ['physicalProperties','momentumTransport']:shutil.copy2(SOURCE/'constant'/name,c/'constant'/name)
 old=(c/'system/snappyHexMeshDict').read_text();new=old
 changes={
 'zonaPosterior { type box; min (-0.025 -0.115 -0.115); max (0.015 0.115 0.115); }':'zonaPosterior { type cylinder; point1 (-0.016 0 0); point2 (0.005 0 0); radius 0.105; }',
 'anilloPosterior { type extrudedCircle; file "borde_auxiliar.eMesh"; radius 0.006; }':'anilloPosterior { type extrudedCircle; file "borde_auxiliar.eMesh"; radius 0.003; }',
 'espejo { mode distance; levels ((0.008 4)(0.035 3)(0.055 2)); }':'espejo { mode distance; levels ((0.003 4)(0.020 3)(0.040 2)); }',
 'anilloPosterior { mode distance; levels ((0.006 5)(0.014 4)); }':'anilloPosterior { mode distance; levels ((0.003 5)(0.009 4)); }'}
 for before,after in changes.items():assert new.count(before)==1;new=new.replace(before,after)
 for key in ['snapControls','addLayersControls','refinementSurfaces']:assert block(old,key)==block(new,key)
 (c/'system/snappyHexMeshDict').write_text(new)
 (ROOT/'auditoria/cambios.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='B_162744/snappyHexMeshDict',tofile='B_simplificada/snappyHexMeshDict')))
 protected={str(f.relative_to(c)):sha(f) for f in c.rglob('*') if f.is_file() and f.name!='snappyHexMeshDict'}
 for rel,d in protected.items():assert sha(SOURCE/rel)==d,rel
 (ROOT/'auditoria/entradas_copia_sha256.json').write_text(json.dumps(protected,indent=2))
 (ROOT/'auditoria/plan.json').write_text(json.dumps(dict(single_trial=True,CFD_authorized=False,mesh_budget_s=300,RSS_limit_GiB=4,surface_level=4,rear_level=4,layers_requested=3,layer_parameters_unchanged=True,snap_unchanged=True,quality_thresholds_unchanged=True,background_and_wake_unchanged=True,physical_STL_identical=True,level5_tube_effective_radius_m=.006,level4_tube_effective_radius_m=.012,changes=changes,cell_target_optional=[70000,90000]),indent=2))
 print('Preparación verificada; sólo 4 cambios en selección volumétrica. Sin CFD.')
if __name__=='__main__':main()
