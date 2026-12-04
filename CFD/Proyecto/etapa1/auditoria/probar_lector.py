from paraview.simple import *
import sys
r=OpenFOAMReader(FileName=sys.argv[1]); r.SkipZeroTime=0;r.SMProxy.InvokeCommand("Refresh");r.UpdatePipeline();print('times',r.TimestepValues);print('arrays',r.CellArrays.Available);print('regions',r.MeshRegions.Available);print('props',r.ListProperties());print(r.GetDataInformation().GetNumberOfCells())
