"""Stock dense direct RHS references. Keep the measured batch size and geometry."""
from runner import one
from pathlib import Path
import sys,subprocess,os,time,json
cases=[('airfoil',1),('airfoil',2),('airfoil',3),('duet',10),('mantle',10)]
for index in [int(i) for i in sys.argv[1:]] or range(len(cases)):
    k,f=cases[index]
    if k=='airfoil':
        one('direct',k,f,'stock',policy='dense',gb=7.,threads=1 if index==0 else 4)
    else:
        d=Path('data/direct')/k/str(f)
        if (d/'stock0.cost').exists():continue
        # Complete missing captures serially before auditing. Old partial captures stay isolated.
        cache=Path('data')/('endpoint' if k=='duet' else 'segmented')/k/'10'
        for arm in ('stock','shared'):
            if not (cache/(arm+'.batches')).exists():
                subprocess.run([sys.executable,'q/endpoint.py',arm,k,arm],check=True)
        d.mkdir(exist_ok=True,parents=True)
        start=time.perf_counter()
        before=os.times()
        with (d/'stock0.log').open('xb') as fp:
            p=subprocess.run([sys.executable,'q/endpoint.py','stock',k,'stock0'],stdout=fp,stderr=fp)
        after=os.times()
        cpu=after.children_user+after.children_system-before.children_user-before.children_system
        cost=dict(wall=time.perf_counter()-start,cpu=cpu,exit=p.returncode)
        print('dense replay',k,cost,flush=True)
        (d/('stock0.failed' if p.returncode else 'stock0.cost')).write_text(json.dumps(cost))
        p.check_returncode()
