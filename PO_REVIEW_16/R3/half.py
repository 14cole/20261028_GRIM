"""Whole-surface connected reference on the half-slope taper."""
from pathlib import Path
from types import SimpleNamespace
import subprocess
from contextlib import contextmanager
from unittest.mock import patch
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R15=ROOT/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R2'))
import model,connected,interior,fields
from model import mesh
R=.1016
RIM=R*5/6
BASE_SKIN,BASE_PROFILE=mesh.skin,mesh.profile
RUNS={'A_F871':'standard','B_F871':'swept','A_S24':'fine','B_S24':'fineB','A_compact':'compact','B_compact':'compact'}

def skin(z):
    z=np.asarray(z)
    return np.where(z<=.254,R*(5+z/.254)/6,BASE_SKIN(z))

def profile(n,compact=False):
    p,lo=BASE_PROFILE(n,compact)
    # mesh.profile forms inner rings first, then the rim with skin(0).
    p[(p[:,1]==0)&(p[:,0]<RIM),0]*=1.25
    r=p[p[:,1]==0,0]
    np.testing.assert_allclose(r,np.linspace(0,RIM,len(r)),rtol=0,atol=1.e-15)
    return p,lo

@contextmanager
def half_slope():
    with patch.object(mesh,'skin',skin),patch.object(mesh,'profile',profile):
        yield

@contextmanager
def drawing_frame(tag):
    if tag=='B_compact':
        # Keep the compact dimensions but rebuild the physical edge map
        # in the B frame for the independent dense least-squares check.
        with patch.dict(model.sets,{'compact':('B',10000.,(2,4,6),2)}), \
             patch.object(interior,'geometry',SimpleNamespace(physical=model.drawing.physical)):
            yield
    else:
        yield

def run(work,task,tag):
    key=RUNS[tag]
    with half_slope(),drawing_frame(tag):
        if task=='build':
            model.build(work,key)
            if tag=='B_F871':
                subprocess.run([sys.executable,'-B',HERE/'benchmark.py',work],check=True)
        else:
            assert task=='solve'
            (work/'R2').mkdir(exist_ok=True)
            (work/'R5').mkdir(exist_ok=True)
            with patch.object(connected,'HERE',work/'R2'):
                connected.run(work,key)
            source=work/('R2' if key=='compact' else 'R5')/(key+'.npz')
            with np.load(source) as z:
                w,_,a,_,_,m=model.vehicle(key)
                np.savez_compressed(HERE/(tag+'.npz'),**z,tag=tag,rim=RIM,meridian=w[0,:,[0,3]],
                    max_step_mm=m['max_step_mm'],intervals=m['intervals'],arm=a)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),*sys.argv[2:])
