"""Targeted 3D follow-up at 5 GHz on the shifted ring."""
from triangles import *
if __name__=='__main__':
    v,s=calculate('offset',5,96,1.5)
    write('null_cost.csv',[s])
    np.savez(HERE/'null.npz',looks=LOOKS,n96=v)
