"""check the MoM against Mie series through GHOST's BOR for a sphere and a short rounded cylinder"""
from shapes17 import *
from mom import *
asp=np.arange(0,181,20.); L=looks3(asp,.13)
sph=[(max(a,0.),b) for a,b in arc(0,0,1,90,-180,16)]
t=turned(sph,28); g=3.
ex=exact3([(max(a,0.),b) for a,b in arc(0,0,1,90,-180,60)],g,asp)
f,m=exact_mom(t,g,L); print('sphere r 1 in, 3 GHz: unknowns',m.N,'fill %.1f solve %.1f s'%(m.fill,m.solve)); print('exact VV',row(ex[:,0])); print('mom   VV',row(f[:,0])); print('exact HH',row(ex[:,1])); print('mom   HH',row(f[:,1]))
line=disk(3,.5,.1,2); T=turned([line[0],(1.,.25),(2.,.25)]+line[1:-1]+[(2.,-.25),(1.,-.25),line[-1]],32)
ex=exact3(disk(3,.5,.1,2),g,asp); f,m=exact_mom(T,g,L); print('disk r 3 in, .5 thick: unknowns',m.N,'fill %.1f solve %.1f s'%(m.fill,m.solve)); print('exact VV',row(ex[:,0])); print('mom   VV',row(f[:,0])); print('exact HH',row(ex[:,1])); print('mom   HH',row(f[:,1]))
