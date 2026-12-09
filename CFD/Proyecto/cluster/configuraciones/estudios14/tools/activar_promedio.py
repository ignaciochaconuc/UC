#!/usr/bin/env python3
"""Prepara promedios de campos en una ventana explícita; no ejecuta OpenFOAM."""
import argparse
from pathlib import Path
from common import load,save

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',type=Path,required=True)
    p.add_argument('--start',type=float,required=True);p.add_argument('--end',type=float,required=True)
    args=p.parse_args();m=load(args.case/'case.json')
    assert m['role']!='validation' and 0<args.start<args.end<=m['end_s']
    for t in [args.start,args.end]:assert abs(t/m['dt_s']-round(t/m['dt_s']))<1e-6,'Alinear ventana al dt fijo'
    text=f'''promedios
{{
    type fieldAverage;
    libs ("libfieldFunctionObjects.so");
    startTime {args.start:.16g};
    endTime {args.end:.16g};
    executeControl timeStep;
    executeInterval 1;
    writeControl writeTime;
    executeAtStart false;
    restartOnRestart false;
    restartOnOutput false;
    base time;
    mean yes;
    prime2Mean yes;
    fields (U p);
}}
'''
    with (args.case/'system/promedioActivo').open('x') as f:f.write(text)
    save(args.case/'averaging_window.json',{'start_s':args.start,'end_s':args.end,
        'note':'Ventana elegida explícitamente; no certifica estacionariedad estadística'})
    print('Preparados UMean,pMean y segundos momentos. Sin ejecución CFD.')
