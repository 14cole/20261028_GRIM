"""Compare two independent checkouts. The old research installers are never called."""
from pathlib import Path
import json, subprocess, sys, os

def audit(group,key,rep=0,threads=1):
    dest=Path('data',group,key)
    dest.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    if group=='project':env['GHOST_HMATRIX_PROJECTION_CHECK']='1'
    if group=='tile':env['GHOST_HMATRIX_MIN_UNKNOWNS']='1000000'
    for root,label in [('stock','main'),('rc','rc'),('stock','ref')]:
        if (dest/(label+'.json')).exists():continue
        args=[sys.executable,'challenge/run.py',root,key,'dense' if label=='ref' else 'stock',
              str(rep),str(dest),label,str(threads),'compressed']
        with (dest/(label+'.log')).open('ab')as f:
            code=subprocess.call(args,env=env,stdout=f,stderr=f)
        if code:
            print('FAIL',group,key,label,code,flush=True)
            for x in dest.glob(label+'-x*.npy'):x.unlink()
            continue
        if label=='ref':
            ref=json.loads((dest/'ref.json').read_bytes())
            for x in dest.glob('*-x*.npy'):x.unlink()
            print(group,key,{l:(v['misses'],'%.2g'%v['peak'],sum(b['audit'][l][3]for b in ref['batches']))for l,v in ref['comparisons'].items()},flush=True)
