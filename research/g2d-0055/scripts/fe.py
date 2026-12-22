import sys,run,numpy as np,time,os
from ghost_backend.compressed import hmatrix as H
name,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else 1.
F,m,w=run.call(name,s,'compressed',1,fs);G=np.load(f'{run.S}/D-{name}-{s}-{fs}.npy')
def dig(d,o):
    if isinstance(d,dict):
        if 'geometry_coefficients' in d:o.append(d['sampled_row_error'])
        else:[dig(v,o) for v in d.values()]
    elif isinstance(d,list):[dig(v,o) for v in d]
    return o
print({k:v for k,v in os.environ.items() if k[:2]=='X_'},name,'field',['%.1e'%(abs(F[:,i]-G[:,i]).max()/abs(G[:,i]).max()) for i in (0,1)],'op',sorted({'%.1e'%x for x in dig(m,[])}),'wall %.1f'%w,(getattr(H,'LAST',None) or {}).get('mean_skeleton'))
