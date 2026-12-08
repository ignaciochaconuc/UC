#!/usr/bin/env python3
"""Copia entradas y código a una carpeta nueva; no copia resultados ni ejecuta CFD."""
from pathlib import Path
import argparse,shutil
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);args=p.parse_args();d=args.destination.resolve()
    assert not d.is_relative_to(ROOT) and not ROOT.is_relative_to(d),'Usar un destino independiente'
    d.mkdir(parents=True,exist_ok=False)
    for folder in ['scripts','entradas']:shutil.copytree(ROOT/folder,d/folder,ignore=shutil.ignore_patterns('__pycache__'))
    for folder in ['geometrias','casos','figuras','resultados','auditoria']:(d/folder).mkdir()
    print('Réplica limpia preparada; sin mallado ni solución.')
