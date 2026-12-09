#!/usr/bin/env python3
"""Compara Cd en una ventana física común; no declara independencia automáticamente."""
import argparse
import csv
from pathlib import Path
from analizar_cd import leer_caso,resumen

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cases',type=Path,nargs='+')
    p.add_argument('--start',type=float,required=True);p.add_argument('--end',type=float,required=True)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args();rows=[];ref=None
    for case in args.cases:
        mean,std,m1,m2=resumen(leer_caso(case),args.start,args.end)
        if ref is None:ref=mean
        rows.append([str(case),args.start,args.end,mean,std,m1,m2,
                     100*(mean-ref)/abs(ref) if ref else '',100*(m2-m1)/abs(mean) if mean else ''])
    with args.out.open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['case','start_s','end_s','Cd_mean','Cd_std','first_half','second_half','change_vs_first_percent','half_drift_percent']);w.writerows(rows)
    print('Comparación exportada. Revisar deriva, fluctuaciones, y+ y cobertura antes de concluir independencia. No se calcula GCI con tamaños nominales.')
