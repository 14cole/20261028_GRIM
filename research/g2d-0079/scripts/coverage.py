"""coverage.py SPEC ...: how much of each system the far operator handles. Geometry only; nothing is solved."""
import sys,json
paths=sys.argv[1:]
import numpy as np
for path in paths:
    sys.argv=['x',path,'x']
    if 'dissect' not in sys.modules:import dissect
    import solve
    from fmm import Tree
    spec=json.load(open(path))
    with solve.execution_scope(dict(solve.options('fmm',1,8.,spec.get('degree',1)),rhs_compression='off'),limit_blas=True):f=dissect.capture(solve.build(spec),spec['ghz'],'TM',spec.get('degree',1))
    if not f:print(json.dumps(dict(name=spec['name'],captured=False)));continue
    n=f['oracle'].n;pts=len(np.unique(np.round(f['xy'],12),axis=0));row=dict(name=spec['name'],n=n)
    for leaf in(150,40):
        t=Tree(f['xy'],f['radius'],int(round(leaf*max(1.,n/pts))),.8);size=t.stop-t.start
        row['far_entries_leaf%d'%leaf]=round(sum(int(size[a])*int(size[b]) for a in t.far for b in t.far[a])/n**2,3);row['pairs_leaf%d'%leaf]=sum(map(len,t.far.values()))
    print(json.dumps(row),flush=True)
