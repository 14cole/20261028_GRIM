"""Independent mesh check on the four reserved tip positions."""
import sys
import numpy as np
from family import HERE,setup
import direct
for j in map(int,sys.argv[2:]):
    key=setup(j)
    out={}
    for n,flip in [(3,True),(4,False)]:
        z=direct.calculate(key,n,3,flip,False,False)
        for name in ('amp','cpu_s','wall_s','peak_MiB','triangles','unknowns'):
            out[name+str(n)]=z[name]
    np.savez_compressed(HERE/f'fine_{j}.npz',**out)
