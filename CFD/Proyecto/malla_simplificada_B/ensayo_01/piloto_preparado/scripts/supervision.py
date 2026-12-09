#!/usr/bin/env python3
"""Supervisión pura de logs y fuerzas: no inicia procesos ni modifica casos."""
import math,re
NUM=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
QREF=.5*1.184*41.67**2*.03140331153
class Guard:
 def __init__(self,policy):
  self.p=policy;self.reason=None;self.counts={};self.co=None;self.dt=None;self.step=None;self.latest_time=policy['start_s'];self.events=[];self.last_cd_time=policy['start_s'];self.last_pair_time=policy['start_s'];self.previous_cd=None;self.coeffs={};self.forces={}
 def fail(self,reason):
  if self.reason is None:self.reason=reason
 def consecutive(self,key,bad,limit):
  self.counts[key]=self.counts.get(key,0)+1 if bad else 0
  if self.counts[key]>=limit:self.fail(key)
 def line(self,line):
  if any(v in line for v in ['FOAM FATAL','MPI_ABORT','Segmentation fault','Floating point exception (']):self.fail('error_fatal_solver')
  if re.search(r'(?i)\b(?:nan|[-+]?inf)\b',line):self.fail('valor_no_finito_log')
  m=re.search('Courant Number mean: '+NUM+' max: ('+NUM+')',line)
  if m:
   self.co=float(m[1])
   if self.co>self.p['hard_Co']:self.fail('Co_mayor_1')
  m=re.match(r'deltaT = ('+NUM+')',line)
  if m:self.dt=float(m[1])
  m=re.match(r'Time = ('+NUM+')',line)
  if m:self.step=dict(time=float(m[1]),co=self.co,dt=self.dt,residuals={},initial={},continuity=None,bounding=False)
  if self.step is None:return None
  m=re.search(r'Solving for (\w+), Initial residual = ('+NUM+r'), Final residual = ('+NUM+')',line)
  if m:self.step['initial'][m[1]]=float(m[2]);self.step['residuals'][m[1]]=float(m[3])
  m=re.search('global = ('+NUM+')',line)
  if m:self.step['continuity']=float(m[1])
  if re.search(r'\bbounding (k|omega)\b',line):self.step['bounding']=True
  if not line.startswith('ExecutionTime ='):return None
  s=self.step;self.step=None;self.latest_time=s['time']
  if s['time']<=self.p['start_s']+1e-14:return s
  if not {'p','Ux','Uy','Uz','k','omega'}.issubset(s['residuals']):self.fail('log_sin_residuos_completos')
  if s['co'] is not None:
   if s['co']>self.p['hard_Co']:self.fail('Co_mayor_1')
   self.consecutive('Co_persistente',s['co']>self.p['persistent_Co'],self.p['persistent_Co_steps'])
  if s['dt'] is not None:self.consecutive('deltaT_colapsado',s['dt']<self.p['min_deltaT_s'],self.p['min_deltaT_steps'])
  bad=any(v>(self.p['last_p_final_limit'] if k=='p' else self.p['last_other_final_limit']) for k,v in s['residuals'].items() if k in ['p','Ux','Uy','Uz','k','omega'])
  self.consecutive('residuos_finales_persistentes',bad,self.p['residual_bad_steps'])
  self.consecutive('continuidad_global_persistente',s['continuity'] is not None and abs(s['continuity'])>self.p['continuity_global_limit'],self.p['continuity_bad_steps'])
  self.consecutive('bounding_turbulencia_persistente',s['bounding'],self.p['bounding_bad_steps'])
  return s
 def cd(self,t,values):
  if not math.isfinite(t):self.fail('tiempo_coeficientes_no_finito');return
  if t<=self.p['start_s']+1e-14:return
  if not all(math.isfinite(v) for v in values):self.fail('coeficientes_no_finitos');return
  cd=values[0];self.last_cd_time=max(self.last_cd_time,t);self.coeffs[t]=cd
  startup=self.p.get('initialization_force_envelope_until_s',0.)>t
  absolute_limit=30000. if startup else self.p['Cd_absolute_limit']
  jump_limit=30000. if startup else self.p['Cd_jump_limit']
  self.consecutive('Cd_extremo_persistente',abs(cd)>absolute_limit,self.p['Cd_bad_samples'])
  self.consecutive('saltos_Cd_persistentes',self.previous_cd is not None and abs(cd-self.previous_cd)>jump_limit,self.p['Cd_bad_samples']);self.previous_cd=cd;self.pair(t)
 def force(self,t,vectors):
  if not math.isfinite(t):self.fail('tiempo_fuerzas_no_finito');return
  if t<=self.p['start_s']+1e-14:return
  if not all(math.isfinite(v) for a in vectors for v in a):self.fail('fuerzas_no_finitas');return
  if len(vectors) not in [4,6] or any(len(v)!=3 for v in vectors):self.fail('formato_fuerzas_inesperado');return
  self.forces[t]=sum(v[0] for v in vectors[:len(vectors)//2]);self.pair(t)
 def pair(self,t):
  if t not in self.coeffs or t not in self.forces:return
  cd=self.coeffs.pop(t);fx=self.forces.pop(t);self.last_pair_time=max(self.last_pair_time,t)
  discrepancy=abs(cd-fx/QREF)/max(1.,abs(cd));self.consecutive('fuerzas_y_Cd_inconsistentes',discrepancy>self.p['force_coefficient_consistency_limit'],self.p['force_consistency_bad_samples'])
 def missing_forces(self,elapsed):
  if elapsed>=self.p['force_data_grace_wall_s'] and self.latest_time-self.last_pair_time>self.p['force_data_max_physical_gap_s']:self.fail('fuerzas_ausentes_o_desactualizadas')
class Tables:
 def __init__(self):self.states={}
 def read(self,path,kind,guard):
  key=str(path);s=self.states.setdefault(key,dict(pos=0,buf='',cd_index=None))
  with path.open() as f:
   if path.stat().st_size<s['pos']:s.update(pos=0,buf='',cd_index=None)
   f.seek(s['pos']);text=s['buf']+f.read();s['pos']=f.tell()
  parts=text.split('\n');s['buf']=parts.pop()
  for raw in parts:
   line=raw.strip()
   if not line:continue
   if line.startswith('#'):
    names=line.lstrip('# ').split()
    if kind=='cd' and names[:1]==['Time'] and 'Cd' in names:s['cd_index']=names.index('Cd')
    continue
   if kind=='cd':
    values=list(map(float,line.split()));assert s['cd_index'] is not None
    guard.cd(values[0],[values[s['cd_index']],*values[1:]])
   else:
    t=float(line.split()[0]);vectors=[list(map(float,v.split())) for v in re.findall(r'\(([^()]*)\)',line)];guard.force(t,vectors)
