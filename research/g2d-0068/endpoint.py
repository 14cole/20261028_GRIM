"""Probe actual Automatic solutions against a separate stock dense LU. No timing claims."""
from pathlib import Path
import runpy, sys, json
import numpy as np

root,key,tag=sys.argv[1:]
dense=tag=='stock0'
sys.path.insert(0,'extra')
import run
capture_dir='endpoint' if key=='duet' else 'segmented'
out=Path('data')/('direct' if dense else capture_dir)/key/'10'
out.mkdir(exist_ok=True,parents=True)
cache=Path('data')/capture_dir/key/'10'
info=[]
original=run.sweep.solve

def capture(factor,rhs,*args,**kw):
    x=original(factor,rhs,*args,**kw)
    assert np.isfinite(x).all() and x.shape==rhs.shape
    i=len(info)
    row=dict(i=i,b=run.sha(rhs),shape=list(rhs.shape),x=run.sha(x))
    if not dense:
        with (cache/f'{tag}-{i}.npy').open('xb') as fp:
            np.save(fp,x,allow_pickle=False)
    else:
        for arm in ['stock','shared']:
            previous=json.loads((cache/(arm+'.batches')).read_bytes())[i]
            y=np.load(cache/f'{arm}-{i}.npy',allow_pickle=False)
            assert y.shape==x.shape and run.sha(y)==previous['x']
            assert previous['b']==row['b'] and factor._condition_scaling is not None
            physical,eq=factor.backward_errors_by_column(y,rhs,rhs-factor.a@y)
            assert np.isfinite(physical).all() and np.isfinite(eq).all()
            row[arm]={'phys':float(physical.max()),'eq':float(eq.max()),
                      'phys_misses':int(sum(physical>1e-12)),'eq_misses':int(sum(eq>1e-12))}
    info.append(row)
    return x

run.sweep.solve=capture
sys.argv=['q/drive.py',root,key,'10',str(out),tag,'dense' if dense else 'automatic',
          '4' if dense else '1','7' if dense else '3','global']
if dense:
    # The planner can shrink the effective width under the original RAM budget.
    replay=json.loads((cache/'stock.batches').read_bytes())
    sys.argv.append(str(max(v['shape'][1] for v in replay)))
runpy.run_path('q/drive.py',run_name='__main__')
assert len(info)%2==0 and info
widths=[r['shape'][1] for r in info]
assert widths[:len(widths)//2]==widths[len(widths)//2:] and sum(widths)==722
c=json.loads((out/(tag+'.json')).read_bytes())
if not dense:
    other=next((Path('data')/g/key/'10'/(root+'0.json')) for g in ['range','retry','finish']
               if (Path('data')/g/key/'10'/(root+'0.cost')).exists())
    old=json.loads(other.read_bytes())
    assert all(c[k]==old[k] for k in ['scene','mesh','n','fields','backend'])
with (out/(tag+'.batches')).open('x') as fp:json.dump(info,fp,allow_nan=False)
print(key,root,c['backend'],c['n'],c['fields'][:12],flush=True)
