"""Reuse R3 standalone assembly with a different panel integration rule."""
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
R3=HERE.parent/'R3'
sys.path.insert(0,str(R3))
import control

def run(folder,code):
    rule=tuple(map(int,code))
    original=control.whole.matrix
    def integrate(a,b,c,d,k,r):
        assert r==(2,4,6)
        return original(a,b,c,d,k,rule)
    control.whole.matrix=integrate
    control.HERE=HERE
    control.calculate(folder,56,code)
    path=HERE/(code+'.npz')
    with np.load(path) as s:
        data=dict(s)
    data.update(rule=rule,frozen=True)
    np.savez_compressed(path,**data)

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2])
