"""Connected bare-body control with the same boundary locations and projection as the finned solver."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_8/R4'))
from fast import fixed
fixed.HERE=HERE
def solve(n,f,p,M,tag):
    normal=fixed.compress.run
    def trial(n,f,original,**kw):
        kw.update(bare=True,cap2=12 if M==16 else 16,flip=tag=='flip',accurate=tag=='high')
        return normal(n,f,M,**kw)
    fixed.compress.run=trial
    fixed.solve(n,f,p,tag)
if __name__=='__main__':solve(*map(int,sys.argv[2:6]),sys.argv[6])
