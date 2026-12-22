"""Compare two independent checkouts. The old research installers are never called."""
from pathlib import Path
import json, subprocess, sys, os
sys.path.insert(0,'share')
from campaign import panel,transfer
from validate import controls
from runner import one

cases=panel+transfer+controls
difficult=['pecnear','skew400','extreme','xfer_p2','xfer_three','xfer_mag']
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
def times(key,i):
    for policy in ['automatic','compressed']:
        for rep in range(3):
            order=['rc','stock'] if ((i+rep)%2)^(policy=='compressed') else ['stock','rc']
            for root in order:
                one(policy,key,0,root,rep,policy=policy,threads=1,gb=2)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='audit':
        for key in cases[int(sys.argv[2])::2]:audit('audit',key)
    if mode=='times':
        for i in range(int(sys.argv[2]),len(panel),2):times(panel[i],i)
    if mode=='hard':
        for key in difficult[int(sys.argv[2])::2]:
            if key not in cases:audit('audit',key)
            for group in ['project','tile']:audit(group,key)
    if mode=='threads':
        for key in ['notch','strips','insert','loose','pecnear','xfer_p2']:audit('threads',key,threads=4)
