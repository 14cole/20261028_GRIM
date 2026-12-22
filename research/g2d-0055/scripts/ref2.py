# second dense direct solve of the same system: the reference's own reproducibility under a different arithmetic order
import sys,os,run,numpy as np
os.environ['GHOST_CPU_RHS_COMPRESSION']='off'
n,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
import ghost_backend.linalg.dense as D,scipy.linalg as la
F,m,w=run.call(n,s,'dense',1,fs);G=np.load(f'{run.S}/D-{n}-{s}-{fs}.npy');np.save(f'{run.S}/D1-{n}.npy',F)
print('dense 1 thread vs reference',n,abs(F-G).max(0)/abs(G).max(0),round(w))
