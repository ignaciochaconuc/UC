#!/usr/bin/env python3
"""Inspección del entorno, sin malla, solver, MPI ni gestor de colas."""
import importlib.util
import json
import os
import platform
import shutil

if __name__=='__main__':
    names=['foamRun','foamDictionary','surfaceCheck','blockMesh','surfaceFeatures',
           'snappyHexMesh','checkMesh','decomposePar','reconstructPar','foamToVTK']
    data=dict(platform=platform.platform(),WM_PROJECT=os.environ.get('WM_PROJECT'),
              WM_PROJECT_VERSION=os.environ.get('WM_PROJECT_VERSION'),
              WM_PROJECT_DIR=os.environ.get('WM_PROJECT_DIR'),
              WM_OPTIONS=os.environ.get('WM_OPTIONS'),WM_LABEL_SIZE=os.environ.get('WM_LABEL_SIZE'),
              WM_PRECISION_OPTION=os.environ.get('WM_PRECISION_OPTION'),WM_MPLIB=os.environ.get('WM_MPLIB'),
              tools={name:shutil.which(name) for name in names},
              python_packages={name:importlib.util.find_spec(name) is not None for name in ['numpy','matplotlib','vtk']},
              note='Información local. Foundation14, MPI ABI, módulos, recursos y colas deben verificarse en el clúster.')
    print(json.dumps(data,indent=2))
