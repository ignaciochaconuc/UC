#!/usr/bin/env python3
"""Lee únicamente mallas/campos anteriores; no llama OpenFOAM ni modifica entradas."""
from pathlib import Path
import sys,re,json,csv
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
ROOT=Path(__file__).resolve().parents[1]
from medir_pared import Reader
from wall_stats import analyze as wall_analyze

def readset(path):
    raw=path.read_bytes();header=re.search(rb'FoamFile\s*\{.*?\}',raw,re.S);body=raw[header.end():]
    m=re.search(rb'\s(\d+)\s*\((.*?)\)',body,re.S);assert m
    ids=np.fromstring(m[2].decode(),sep=' ',dtype=np.int64);assert len(ids)==int(m[1]);return ids

def meshdata(c):
    m=c/'constant/polyMesh';rd=Reader(m/'points');points=rd.array(rd.scalar,3)
    rd=Reader(m/'faces');assert rd.compact;offset=rd.array(rd.label);indices=rd.array(rd.label)
    rd=Reader(m/'owner');owner=rd.array(rd.label);rd=Reader(m/'neighbour');neighbour=rd.array(rd.label)
    nf=len(owner);count=np.diff(offset);fi=np.repeat(np.arange(nf),count);p=points[indices]
    avg=np.add.reduceat(p,offset[:-1],axis=0)/count[:,None]
    nextidx=np.arange(len(indices))+1;nextidx[offset[1:]-1]=offset[:-1]
    nxt=p[nextidx];vec=np.cross(p-avg[fi],nxt-avg[fi])/2
    area=np.add.reduceat(vec,offset[:-1],axis=0);normal=area/np.linalg.norm(area,axis=1)[:,None]
    wt=np.linalg.norm(vec,axis=1);fc=np.add.reduceat(wt[:,None]*(p+nxt+avg[fi])/3,offset[:-1],axis=0)/np.add.reduceat(wt,offset[:-1])[:,None]
    return owner,neighbour,fc,normal

