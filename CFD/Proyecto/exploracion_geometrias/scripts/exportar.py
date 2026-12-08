#!/usr/bin/env python3
"""Exporta los campos ya calculados; no avanza el solver. Requiere Foundation 14."""
import os
from ejecutar_local import ROOT,run
if __name__=='__main__':
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    for n in 'OABC':
        c=ROOT/'casos'/n
        assert (c/'0.002').is_dir(),'Falta el campo final reconstruido'
        run(c,['foamPostProcess','-func','CourantNo','-latestTime'],'postCo',60)
        run(c,['foamToVTK','-time','0,0.002','-fields','(U p yPlus Co nSurfaceLayers thickness thicknessFraction)','-useTimeName','-noFunctionObjects'],'exportVTK',60)
