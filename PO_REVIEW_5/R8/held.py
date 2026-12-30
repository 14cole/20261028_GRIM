"""Out-of-sample case. Change radius, blade count, thickness, sweep and roll."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'R1'),str(HERE.parent/'R2')]
import geometry as g
import solve
import band
from target import configure
configure(g)
band.R=g.R
what,n,f,*args=sys.argv[2].split('/')
n,f=int(n),int(f)
if what=='ref':
    data=solve.calculate('three',n,f,'flip' in args,'dense' in args,False)
elif what=='mix':
    data=band.solve('three',n,f,M=32,control=True)
else:raise ValueError(what)
np.savez_compressed(HERE/(sys.argv[2].replace('/','_')+'.npz'),**data)
