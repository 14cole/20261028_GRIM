"""Separate whole-conductor mesh check for the four withheld spans."""
from family import *
s=int(sys.argv[2])
g.CASES['full']=(4,[(12+90*i,s,5,27,0) for i in range(4)])
out={}
for n,flip in [(3,True),(4,False)]:
    a=direct.calculate('full',n,3,flip,False,False)
    for k in ['amp','cpu_s','wall_s','peak_MiB','triangles','unknowns']:
        out[k+str(n)]=a[k]
np.savez_compressed(HERE/f'fine_{s}.npz',**out)
