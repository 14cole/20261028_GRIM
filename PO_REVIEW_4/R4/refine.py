"""One more nested uniform refinement of the attached reference only."""
from bor import *
if __name__=='__main__':
    rows=[]
    for name in CASES:
        for f in FREQ:
            data={}
            for eq in ('cfie','efie'):
                a,s=solve(name,f,True,60,112,eq)
                data[eq[0]]=a
                rows.append(s)
            write('refine_cost.csv',rows)
            np.savez(HERE/f'refine_{name}_{f}.npz',looks=LOOKS,**data)
