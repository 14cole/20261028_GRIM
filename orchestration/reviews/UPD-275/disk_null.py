"""disk_null.py CHECKOUT x: the coated disk of Codex's C3 near its weakest level, 1.44 to 1.455 GHz, nose to tail at elevation 0.

GRIM's own triangles (sides of 0.11 wavelengths) and finer ones against GHOST: at which frequency the weakest level lies, and
how many looks are more than 3 dB off.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
import numpy as np
from known import db
from coated_round import ghost, ohms, turned_in_parts, ETA0
from by_sides import solved_with
def main():
    a,h=0.11591975,0.035975095
    line=[(0,h/2),(a,h/2),(a,-h/2),(0,-h/2)]; ghz=[1.44,1.4425,1.445,1.4475,1.45,1.4525,1.455]
    az=np.arange(90.0,-91.0,-1.0); el=np.zeros(181)
    table=np.array([[0.0]*len(ghz),[ohms('dielectric',g)/ETA0 for g in ghz]])
    right=db(ghost(line,[1,1,1],ghz,az,el,table))
    tri,_=turned_in_parts(line,[1,1,1],192)
    for side in (0.11,0.07,0.05):
        for f,g in enumerate(ghz):
            F,n,t=solved_with(tri,np.ones(len(tri),int),[ohms('dielectric',g)],g,side)
            mine=db(F[:181]); off=mine-right[:,f]
            low=[int(right[:,f,p].argmin()) for p in (0,1)]
            wrong=np.abs(off)>=3; below=right[:,f].max()-right[:,f]
            print(f"{side:.2f} {n:6,} {g:.4f} GHz: misses {wrong.sum()} of 362"+(f", the first {below[wrong].min():.0f} dB below the peak" if wrong.any() else "")+f"; weakest HH: GHOST {right[low[1],f,1]:.1f} dBsm at {low[1]} deg, GRIM there {mine[low[1],1]:.1f}; GRIM's weakest HH {mine[:,1].min():.1f} at {int(mine[:,1].argmin())} deg",flush=True)
if __name__=='__main__': main()
