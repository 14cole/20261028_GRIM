"""Check the double-layer normal derivative using independent parallel offsets."""
import json
import numpy as np
from combined import mesh,operators
from run import rectangle,breaks
v=rectangle(.103,.088,np.array([.003,-.001]))
s=mesh(v,breaks(3),(.21,.73))
# Exact polynomial trace density represented on the source panels.
nodes=np.empty_like(s['z']);nodes[::2]=s['a'];nodes[1::2]=s['a']+s['d']/2
density=.7-.3j+(nodes[:,0]+1j*nodes[:,1])*3+nodes[:,0]**2*60
k=54.
S,D,K,H=operators(s,s,k,36)
rows=np.array([2,3,8,9,14,15,20,21])
z=s['z'][rows]; parallel={key:s[key][rows] for key in ('z','nt','tt')}
slope=[]
for delta in [.0004,.0002,.0001,.00005]:
    estimates=[]
    for sign in (-1,1):
        v1=dict(parallel,z=z+sign*delta*s['nt'][rows]);v2=dict(parallel,z=z+sign*2*delta*s['nt'][rows])
        d1=operators(s,v1,k,75)[1]@density;d2=operators(s,v2,k,75)[1]@density
        estimates.append((d2-d1)/(delta*sign))
    slopes=np.mean(estimates,axis=0);slope.append(slopes)
    print(delta,np.max(abs(slopes-(H@density)[rows]))/np.max(abs((H@density)[rows])))
print('Richardson corrected',np.max(abs(2*slope[-1]-slope[-2]-(H@density)[rows]))/np.max(abs((H@density)[rows])))
