import cProfile,sys,os,pstats,io
from mono import mono
from scenes import spec
import numpy as np
name=sys.argv[1]
n,f,p=spec[name]
pr=cProfile.Profile()
pr.enable()
a,r=mono(name,n,f,np.arange(361.),'weighted' if name=='grain' else 'standard','auto')
pr.disable()
print(name,r['stages'],r['seconds'],r['unknowns'],r['gate'])
for key in ('tottime','cumtime'):
    pstats.Stats(pr).strip_dirs().sort_stats(key).print_stats(50)
