import sys,os,run,numpy as np
os.environ['GHOST_CPU_RHS_COMPRESSION']='off'
n,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else 1.
G,m,w=run.call(n,s,'dense',1,fs);np.save(f'{run.S}/D-{n}-{s}-{fs}.npy',G);print('ref',n,m['linear_backend'],m['dense_largest_system'],round(w,1))
