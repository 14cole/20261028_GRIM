"""reference.py SPEC RUN[.npy] ...: error of each run against the exact series, relative to each channel's peak."""
import json,sys,numpy as np
from series import fields
dec=lambda b:[{k:complex(*v) if k in('eps','mu','zs') and isinstance(v,list) else dec(v) if k=='inside' else v for k,v in x.items()} for x in b]
def exact(spec,angles=np.arange(361.),extra=30):
    b=dec(spec['bodies']);return np.column_stack([fields(b,spec['ghz'],angles,p,extra) for p in('VV','HH')])
if __name__=='__main__':
    s=json.load(open(sys.argv[1]));a=np.linspace(*s['scan'][:2],s['scan'][2]) if 'scan' in s else np.arange(361.);x=s.get('extra',30);e=exact(s,a,x);print(s['name'],'series change with 14 more orders',abs(exact(s,a,x+14)-e).max(0)/abs(e).max(0))
    for f in sys.argv[2:]:
        y=np.load(f.removesuffix('.npy')+'.npy');print('  ',f,abs(y-e).max(0)/abs(e).max(0))
