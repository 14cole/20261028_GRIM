"""Read saved results without solving. Fail if key claims are no longer reproducible."""
from bound import *
import re
for p in list(Path('raw').glob('*.gz')):
    data=gzip.decompress(p.read_bytes()).decode()
    json.loads(data)
    assert not re.search(r'/workspace/|/tmp/|/home/|/Users/|[A-Z]:\\\\',data),p
print('raw JSON records',len(list(Path('raw').glob('*.gz'))))
for name in models:
    if name=='touch': continue
    for pre in ['m','b','auto','fixed']:
        r=read(pre+name)['result']
        if pre in ('auto','fixed'): assert r['metadata']['mesh_convergence_certified']
        for j,pol in enumerate(('HH','VV')):
            b=ref(name,j,'b' if pre in ('b','fixed') else 'm')
            a=field(r,pol)
            threshold=.05 if name=='thin' else .01
            assert np.max(abs(a-b))/np.max(abs(b))<threshold,(name,pol)
for j,p in enumerate(['HH','VV']):
    x=field(read('faultbase')['result'],p)
    y=ref('random7',j,'m')
    assert max(abs(x-y))/max(abs(y))>.01
    for unit in ['meters','inches']:
        r=read('ogive_'+unit)['result']
        assert r['metadata']['mesh_convergence_certified'] and not r['metadata']['warnings']
        z=b3('ogive',60)*.001
        assert abs(field(r,p)[0]-z)>180*radius(profile('ogive',12),.001)
    for h in [.001,.0015]:
        r=read('slab-156Truesolve_monostatic_rcs_2d_survey')['result']
        v=np.load(f'volume/slab{h}.npz')
        y=-np.sqrt(2*k)*(1+1j)*(v['total']-v['empty']).diagonal()
        assert abs(field(r,'VV')[0]-y[0])/max(abs(y))>.49
print('saved claims verified')
