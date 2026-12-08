#!/usr/bin/env python3
"""Cuatro casos nuevos Foundation14, sin datos/mallas anteriores."""
from pathlib import Path
import shutil,json
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'entradas/plantilla_base'

def header(name):return f'FoamFile {{ version 2.0; format ascii; class dictionary; object {name}; }}\n'

def main():
    block=header('blockMeshDict')+'''scale 1;
vertices ((-1.1 -0.6 -0.6)(2 -0.6 -0.6)(2 0.6 -0.6)(-1.1 0.6 -0.6)
          (-1.1 -0.6 0.6)(2 -0.6 0.6)(2 0.6 0.6)(-1.1 0.6 0.6));
blocks (hex (0 1 2 3 4 5 6 7) (52 20 20) simpleGrading (1 1 1));
edges ();
boundary
(
 entrada { type patch; faces ((0 4 7 3)); }
 salida { type patch; faces ((1 2 6 5)); }
 lateralProximo { type patch; faces ((0 1 5 4)); }
 lateralLejano { type patch; faces ((3 7 6 2)); }
 inferior { type patch; faces ((0 3 2 1)); }
 superior { type patch; faces ((4 5 6 7)); }
);
mergePatchPairs ();
'''
    snappy=header('snappyHexMeshDict')+'''#includeEtc "caseDicts/mesh/generation/snappyHexMeshDict.cfg"
castellatedMesh on;
snap on;
addLayers on;
geometry
{
 espejo { type triSurface; file "espejo.stl"; }
 estelaCercana { type box; min (-0.12 -0.14 -0.14); max (0.65 0.14 0.14); }
 estelaLejana { type box; min (-0.15 -0.20 -0.20); max (1.3 0.20 0.20); }
}
castellatedMeshControls
{
 maxLocalCells 200000; maxGlobalCells 200000; minRefinementCells 0;
 nCellsBetweenLevels 3; resolveFeatureAngle 30;
 features ({ file "espejo.eMesh"; level 4; });
 refinementSurfaces { espejo { level (3 3); patchInfo { type wall; } } }
 refinementRegions
 {
  espejo { mode distance; levels ((0.015 3)(0.055 2)); }
  estelaCercana { mode inside; level 2; }
  estelaLejana { mode inside; level 1; }
 }
 insidePoint (-0.87 0.33 0.29);
}
snapControls
{
 nSmoothPatch 3; tolerance 2; nSolveIter 60; nRelaxIter 5;
 nFeatureSnapIter 12; implicitFeatureSnap false; explicitFeatureSnap true;
 multiRegionFeatureSnap false;
}
addLayersControls
{
 relativeSizes false; firstLayerThickness 0.00045; expansionRatio 1.2;
 minThickness 0.00010; layers { "espejo.*" { nSurfaceLayers 3; } }
 featureAngle 75; nLayerIter 50; nRelaxedIter 50;
 maxThicknessToMedialRatio 0.3; nBufferCellsNoExtrude 0;
}
writeFlags (layerFields layerSets);
mergeTolerance 1e-7;
'''
    quality=header('meshQualityDict')+'''maxNonOrtho 65;
maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80;
minVol 1e-18; minTetQuality 1e-15; minTwist 0.02; minDeterminant 0.001;
minFaceWeight 0.05; minVolRatio 0.01; nSmoothScale 4; errorReduction 0.75;
relaxed { maxNonOrtho 65; }
'''
    control=header('controlDict')+'''application foamRun;
solver incompressibleFluid;
startFrom latestTime; startTime 0; stopAt endTime; endTime 0.12;
deltaT 2e-7; adjustTimeStep yes; maxCo 0.5; maxDeltaT 5e-5;
writeControl adjustableRunTime; writeInterval 0.01; purgeWrite 0;
writeFormat binary; writePrecision 12; writeCompression off;
timeFormat general; timePrecision 12; runTimeModifiable yes;
'''
    functions=(ROOT/'entradas/local_functions').read_text()
    for name in ['O','A','B','C']:
        c=ROOT/'casos'/name;c.mkdir(exist_ok=False)
        for d in ['0','system','constant/geometry']:(c/d).mkdir(parents=True)
        for f in ['0/U','0/p','0/k','0/omega','0/nut','constant/momentumTransport','constant/physicalProperties',
                  'system/surfaceFeaturesDict','system/fvSchemes','system/decomposeParDict','espejo.foam']:
            shutil.copy2(SOURCE/f,c/f)
        f=c/'0/nut';f.write_text(f.read_text().replace('nutLowReWallFunction','nutUSpaldingWallFunction'))
        f=c/'0/k';f.write_text(f.read_text().replace('type fixedValue;\n        value uniform 0;', 'type kqRWallFunction;\n        value $internalField;'))
        solution=(ROOT/'entradas/local_fvSolution').read_text()
        for f,s in [('blockMeshDict',block),('snappyHexMeshDict',snappy),('meshQualityDict',quality),
                    ('controlDict',control),('functions',functions),('fvSolution',solution)]:
            (c/'system'/f).write_text(s)
        shutil.copy2(ROOT/f'geometrias/{name}.stl',c/'constant/geometry/espejo.stl')
        (c/'caso.json').write_text(json.dumps(dict(design=name,status='PREPARADO',openfoam='Foundation14',
            U_m_s=41.67,rho_kg_m3=1.184,mu_Pa_s=1.85e-5,nu_m2_s=1.5625e-5,Aref_m2=.03140331153,
            wall_model='nutUSpaldingWallFunction+kqRWallFunction+omegaWallFunction',
            desired_end_s=.12,exploratory=True,cluster=False),indent=2)+'\n')
    print('4 casos nuevos, comunes salvo STL y etiqueta. No se calculó flujo.')

if __name__=='__main__':main()
