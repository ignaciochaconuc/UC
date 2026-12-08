#!/usr/bin/env python3
"""Reproduce registros existentes y eventos sintéticos; nunca ejecuta CFD."""
from pathlib import Path
import json,copy,tempfile
from supervision import Guard,Tables,QREF
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT.parent/'exploracion_geometrias/casos/O';P=json.loads((ROOT/'resultados/politica_parada.json').read_text())
def step(g,t,co=.5,dt=1e-5,p=1e-7,u=1e-8,continuity=1e-12,bounding=False):
 lines=[f'Courant Number mean: 0.01 max: {co}',f'deltaT = {dt}',f'Time = {t}s']
 for f in ['p','Ux','Uy','Uz','k','omega']:lines.append(f'Solving for {f}, Initial residual = 0.5, Final residual = {p if f=="p" else u}, No Iterations 2')
 lines.append(f'time step continuity errors : sum local = 1e-10, global = {continuity}')
 if bounding:lines.append('bounding k, min: -1e-9 max: 0.5 average: 0.2')
 lines.append('ExecutionTime = 1 s  ClockTime = 1 s')
 for line in lines:g.line(line)
checks={}
# El replay completo verifica pFinal frente a cierres intermedios de presión > tolerancia.
p=copy.deepcopy(P);p['start_s']=-1;g=Guard(p)
for line in (SOURCE/'logs/solver_smoke.log').read_text().splitlines():g.line(line)
assert g.reason is None,g.reason;checks['log_real_225_pasos_sin_falsa_alarma']=g.latest_time==.002
# El registro inicial de Cd tiene impulsos enormes: se filtra correctamente por inicio de reanudación.
g=Guard(P);tables=Tables()
for path in SOURCE.glob('postProcessing/arrastre/*/forceCoeffs.dat'):tables.read(path,'cd',g)
for path in SOURCE.glob('postProcessing/fuerzas/*/forces.dat'):tables.read(path,'force',g)
assert g.reason is None and g.last_cd_time==.002;checks['historia_Cd_antigua_no_dispara_guardia']=True
# Fuerzas dimensionales y coeficientes reales después del impulso inicial.
p=copy.deepcopy(P);p['start_s']=.0005;g=Guard(p);tables=Tables()
for path in SOURCE.glob('postProcessing/arrastre/*/forceCoeffs.dat'):tables.read(path,'cd',g)
for path in SOURCE.glob('postProcessing/fuerzas/*/forces.dat'):tables.read(path,'force',g)
assert g.reason is None and g.last_pair_time==.002;checks['normalizacion_fuerzas_reales_consistente']=True
for name,kwargs,count,expected in [('Co_duro',dict(co=1.1),1,'Co_mayor_1'),('Co_persistente',dict(co=.8),5,'Co_persistente'),('dt_colapsado',dict(dt=1e-8),20,'deltaT_colapsado'),('presion_pFinal',dict(p=1e-3),10,'residuos_finales_persistentes'),('continuidad',dict(continuity=1e-2),10,'continuidad_global_persistente'),('bounding',dict(bounding=True),20,'bounding_turbulencia_persistente')]:
 g=Guard(P)
 for i in range(count):step(g,.002+(i+1)*1e-5,**kwargs)
 assert g.reason==expected,(name,g.reason);checks[name]=True
# Una caída de Cd o un cambio de signo no equivalen a divergencia.
g=Guard(P)
for i,cd in enumerate([.9,.8,.4,0.,-.3,.1]):g.cd(.003+i*1e-5,[cd]);g.force(.003+i*1e-5,[[QREF*cd,0,0],[0,0,0],[0,0,0],[0,0,0]])
assert g.reason is None;checks['variacion_fisica_y_signo_permitidos']=True
for name,values,expected in [('Cd_extremo',[20.]*5,'Cd_extremo_persistente'),('saltos',[0.,6.,0.,6.,0.,6.],'saltos_Cd_persistentes')]:
 g=Guard(P)
 for i,v in enumerate(values):g.cd(.003+i*1e-5,[v])
 assert g.reason==expected,(name,g.reason);checks[name]=True
g=Guard(P);g.cd(.003,[float('nan')]);assert g.reason=='coeficientes_no_finitos';checks['NaN_fuerzas']=True
g=Guard(P)
for i in range(5):
 t=.003+i*1e-5;g.force(t,[[0,0,0],[0,0,0],[0,0,0],[0,0,0]]);g.cd(t,[1.])
assert g.reason=='fuerzas_y_Cd_inconsistentes';checks['fuerzas_inconsistentes_orden_inverso']=True
g=Guard(P);g.force(.003,[[float('inf'),0,0],[0,0,0],[0,0,0],[0,0,0]]);assert g.reason=='fuerzas_no_finitas';checks['fuerzas_dimensionales_no_finitas']=True
g=Guard(P);step(g,.004);g.missing_forces(61);assert g.reason=='fuerzas_ausentes_o_desactualizadas';checks['fuerzas_ausentes']=True
# Una fila parcialmente escrita debe esperar, no interpretarse como dato completo.
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'cd.dat';p.write_text('# Time Cd\n0.003 0.');g=Guard(P);table=Tables();table.read(p,'cd',g);assert g.last_cd_time==.002
 with p.open('a') as f:f.write('9\n')
 table.read(p,'cd',g);assert g.last_cd_time==.003 and g.reason is None
checks['fila_parcial_espera_fin_linea']=True
(ROOT/'auditoria/pruebas_supervision.json').write_text(json.dumps(dict(status='PASS',checks=checks,CFD_executed=False),indent=2)+'\n')
print(json.dumps(checks,indent=2))
