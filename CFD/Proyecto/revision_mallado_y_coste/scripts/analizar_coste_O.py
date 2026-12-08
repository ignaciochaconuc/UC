#!/usr/bin/env python3
"""Extrapola registros existentes de O; no ejecuta ni prepara llamadas al solver."""
from pathlib import Path
import csv,json,os,re,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT.parent/'exploracion_geometrias';CASE=SOURCE/'casos/O'
def size(folder):return sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
def main():
    rows=list(csv.DictReader((SOURCE/'resultados/O/execution.csv').open()));t=np.array([float(r['time_s']) for r in rows]);wall=np.array([float(r['clock_s']) for r in rows]);cpu=np.array([float(r['CPU_s']) for r in rows]);s=json.loads((CASE/'smoke.json').read_text())
    slopes={}
    for n in [20,40,80,120]:
        # ClockTime tiene resolución de 1 s: ajustar ventanas, no diferencias de dos pasos.
        slopes[str(n)]=float(np.polyfit(t[-n:],wall[-n:],1)[0])
    late=float(np.median(list(slopes.values())));full=s['wall_seconds']/t[-1]
    low=min(late,full);high=max(late,full);dt=float(re.search(r'deltaT\s+([^;]+)',(CASE/'0.002/uniform/time').read_text())[1])
    U=41.67;D=.2;duration=.05;remaining=duration-t[-1]
    targets=[]
    for end in [.02,.03,.05,.10,.12]:
        targets.append(dict(end_s=end,additional_s=end-t[-1],convective_D_over_U=end*U/D,
            late_model_minutes=(end-t[-1])*late/60,full_run_model_minutes=(end-t[-1])*full/60,
            planning_upper_1p5_minutes=(end-t[-1])*high*1.5/60,steps_if_dt_persists=(end-t[-1])/dt))
    checkpoints=size(CASE/'0.002')+sum(size(CASE/f'processor{i}/0.002') for i in range(4))
    revised=[]
    for cells in [150000,250000,350000]:
        for delta_ratio in [1.,.5]:
            ratio=cells/67616/delta_ratio
            revised.append(dict(hypothetical_cells=cells,deltaT_relative_to_old=delta_ratio,
                estimated_minutes_lower=remaining*low/60*ratio,estimated_minutes_upper=remaining*high/60*ratio,
                note='Escalado lineal ilustrativo N/dt, NO predicción de una malla todavía no generada.'))
    mem={k:int(v) for k,v in re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)',Path('/proc/meminfo').read_text(),re.M)}
    out=dict(source_case=str(CASE),source_physical_end_s=float(t[-1]),mpi_ranks=4,old_mesh_cells=67616,
        measured_solver_seconds=s['wall_seconds'],measured_peak_RSS_MiB=s['peak_RSS_MiB'],late_slopes_seconds_per_physical_second=slopes,
        late_model_seconds_per_physical_second=late,full_run_model_seconds_per_physical_second=full,last_saved_deltaT_s=dt,
        proposed_end_s=duration,proposed_additional_s=remaining,convective_time_D_U_s=D/U,
        convection_to_x1p3_from_nose_s=1.4/U,convection_to_outlet_from_nose_s=2.1/U,
        targets=targets,mesh_revision_scaling_scenarios=revised,
        resource_proposal=dict(mpi_ranks=4,RSS_cap_GiB=4,minimum_available_GiB=3,solver_wall_cap_minutes=35,
            write_interval_s=.005,disk_reserve_GiB=1,CFD_authorized=False),
        checkpoint_storage_both_serial_parallel_MiB=checkpoints/1024**2,estimated_10_checkpoints_MiB=10*checkpoints/1024**2,
        available_logical_CPUs=os.cpu_count(),RAM_kB=mem,
        interpretation='Propuesta diagnóstica solo para O con la malla antigua; no acredita su calidad. Tras remallar, recalibrar antes de aprobar cualquier duración CFD. No extrapolar ventaja de B ni medias de arranque.')
    (ROOT/'resultados/coste_O.json').write_text(json.dumps(out,indent=2)+'\n')
    with (ROOT/'resultados/coste_O.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(targets[0]));w.writeheader();w.writerows(targets)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
