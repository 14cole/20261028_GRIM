import numpy as np
from methods import *
angles=np.deg2rad(np.arange(180.0))
for k in (8.,32.,96.,192.):
    n = int(2*k+100)
    ref=run(k,'nystrom',0,int(2*k+180),angles)['field']
    for method in ('nystrom','hna','no_po','polynomial_po','po_only'):
        for p in ((0,) if method in ('nystrom','po_only') else (3,6,10,15)):
            r=run(k,method,p,n,angles)
            e=np.max(np.abs(r['field']-ref))/np.max(np.abs(ref))
            rel=np.max(np.abs(r['field']-ref)/np.maximum(np.abs(ref),1e-6*np.max(np.abs(ref))))
            print(k,method,p,r['rows'],r['rank'],f'{e:.2g}', f'{rel:.2g}',flush=True)
