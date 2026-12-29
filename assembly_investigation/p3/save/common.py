from pathlib import Path
import os,sys,tempfile,errno,csv,shutil
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'assembly_investigation'/'p1'))
from fixed import write,_load_grim,Vehicle,load_service
from GRIM_Backend.assembly import headless as h
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe as load

def data(path,value,part=False):
    return write(path,[1.],[0,90,180,270],np.full((1,2,4),value,dtype=complex),part)

def power(path):
    if not path.exists():
        return 'missing'
    d=_load_grim(str(path))
    np.testing.assert_allclose(d['azimuths'],[0,90,180,270])
    np.testing.assert_allclose(d['frequencies'],[1])
    np.testing.assert_allclose(d['elevations'],[0])
    px=d['rcs_power'][:,0,0,:2]
    np.testing.assert_allclose(px,px[0,0],rtol=1e-6)
    return round(float(px[0,0]),6)

def setup(t):
    r=Path(t)
    a=Vehicle(data(r/'a.grim',1))
    a.add_3d_part(data(r/'aa.grim',1,True))
    b=Vehicle(data(r/'b.grim',2))
    b.add_3d_part(data(r/'bb.grim',4,True))
    return a,b,r/'v.grim',r/'v_parts.grim',r/'v.assembly.json'
