"""Smooth closed cone, independent magnetic reference. No fitted field values."""
import sys
from pathlib import Path
import numpy as np
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_11/R1'))
import magnetic

def cone(shape,h,grading):
    rows=[]
    nodes=np.array([[0.,0.],[.1016*2/3,0.],[.1016,.254],[.1016,1.8288],[0.,2.4384]])
    for j,(x,y) in enumerate(zip(nodes,nodes[1:])):
        d=y-x
        L=np.linalg.norm(d)
        count=int(np.ceil(L/h))
        s=np.linspace(0,1,count+1)
        half=.5**np.arange(1,grading+1)/count
        s=np.sort(np.r_[s,half if j else [],1-half])
        xy=x+s[:-1,None]*d
        rows.append(np.column_stack([xy,np.full(len(xy),np.arctan2(*d)),np.zeros(len(xy)),L*np.diff(s)]))
    return np.ascontiguousarray(np.vstack(rows))

if __name__=='__main__':
    g=int(sys.argv[2])
    with patch.object(magnetic,'profile',cone):
        z=magnetic.solve(sys.argv[1],'cone',10.,8,.81,g,34)
    print('dBsm',10*np.log10(4*np.pi*abs(z['amp'])**2))
    np.savez_compressed(HERE/f'M{g}.npz',**z)
