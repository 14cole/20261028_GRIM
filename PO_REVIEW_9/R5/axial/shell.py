"""Axial refinement on the smooth control with the 96 angular cells held fixed."""
from pathlib import Path
import sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'R1'))
import whole
whole.library(sys.argv[1])
n=int(sys.argv[2])
M=96
p,i,*_=whole.make(n,M)
az=np.arange(0,90,5)
el=np.array([-60,0,60])
d,e=whole.looks(az,el)
rule=(3,5,8) if n==32 or len(sys.argv)>3 else (2,4,6)
s=whole.run(p,i,2*np.pi*10/.299792458,rule,d,e)
for k in ('bare','amp'):
    s[k]=np.tile(s[k].reshape(18,3,2),(4,1,1))
panels=M*p.shape[1]
np.savez_compressed(here/('bare_'+str(n)+('_high' if len(sys.argv)>3 else '')+'.npz'),**s,GHz=10,M=M,n=n,panels=panels,
    meridian=p.shape[1],unknowns=2*panels-M,az=np.arange(0,360,5),el=el)
