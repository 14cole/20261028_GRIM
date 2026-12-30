"""Common imports and the unaltered geometry and polarization conventions."""
from pathlib import Path
import sys, os, csv, resource, time
from contextlib import contextmanager, nullcontext
from unittest.mock import patch
import numpy as np
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
sys.path.insert(0,str(REPO/'PO_REVIEW_3/R2'))
import regressions as reg
m=reg.m
assert Path(m.__file__).resolve().is_relative_to(ROOT)
AZ=np.array([11.,37.,79.5,103.,161.,213.])
A2=np.array([0.,30.,45.,60.,89.,90.,144.,222.,265.,270.,310.])
def db(a):return 10*np.log10(4*np.pi*abs(a)**2)

def rocket():
    path='GRIM_Backend/po/example/rocket.exo'
    assert (ROOT/path).read_bytes()==(REPO/path).read_bytes()
    return reg.read_surface_blocks(str(ROOT/path))[0]*.0254

def tips(shape,d,i,meta=None):
    missing=[]
    for j,p in enumerate(d):
        valid=np.any(np.linalg.norm(shape.triangles[:,:,None]-p,axis=3)<1.e-11,axis=1).all(axis=1)
        assert valid.sum()==2
        s=shape.plane_normals[valid]
        assert abs(s[0]@s[1])<2.e-3
        if not any(np.any(np.max(abs(shape.edges-pair),axis=(1,2))<1.e-6*meta['length_m']) for pair in (p,p[::-1])):
            missing.append(j)
    return missing
