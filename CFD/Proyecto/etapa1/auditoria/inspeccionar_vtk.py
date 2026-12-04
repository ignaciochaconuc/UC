from paraview.simple import *
from paraview import servermanager
import sys
r=OpenFOAMReader(FileName=sys.argv[1])
print('regions', r.MeshRegions.Available)
print('fields', r.CellArrays.Available)
r.MeshRegions=['internalMesh','patch/espejo']
r.UpdatePipeline()
d=servermanager.Fetch(r)
print(d)
