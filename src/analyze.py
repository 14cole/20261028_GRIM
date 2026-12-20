"""Read-only recomputation. Review whether blocks add coherently at the largest error."""
from pathlib import Path
import csv,json,sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
names=['outer_flux','outer_trace','inner_flux','inner_trace']
def read(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
def save(dst,rows):
    with dst.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def projections():
    for folder in sorted([*(ROOT/'data').iterdir(),*(ROOT/'transfer').iterdir()]):
        if not (folder/'comparisons.csv').exists():continue
        tag=folder.name
        ref=np.load(folder/'raw'/(tag+'-lu.npy'),allow_pickle=False)
        spec=json.loads((folder/'spec.json').read_text())
        for s in spec[1:]:
            k,seed,method=s.split(',')
            key=tag+'-'+k
            x=np.load(folder/'raw'/(key+'.npy'),allow_pickle=False)
            q=np.load(folder/'dual'/(key+'.npy'),allow_pickle=False)
            assert x.shape==ref.shape==(361,2) and q.shape==(361,2,13)
            for j,channel in enumerate(('VV','HH')):
                amp=abs(ref[:,j]).max()
                d=(x[:,j]-ref[:,j])/amp
                v=q[:,j,:]/amp
                peak=int(np.argmax(abs(d)))
                op,ret,lur=np.split(v[:,1:],3,axis=1)
                y=dict(tag=key,method=method,seed=seed,pol=channel,max_angle=peak,error=abs(d[peak]),misses=int(sum(abs(d)>1e-10)),
                       direct_check=max(abs(v[:,0]-d)),closure=max(abs(v[:,1:].sum(axis=1)-d)),
                       fit=max(abs(op.sum(axis=1))),retained=max(abs(ret.sum(axis=1))),dense=max(abs(lur.sum(axis=1))))
                for i,name in enumerate(names):
                    y[name+'_max']=max(abs(op[:,i]))
                    y[name+'_peak_abs']=abs(op[peak,i])
                    y[name+'_aligned']=float((op[peak,i]/d[peak]).real)
                yield y
def conditions():
    for f in sorted((ROOT/'conditions').glob('*.json')):
        d=json.loads(f.read_text())
        for pol,c in zip(('VV','HH'),d['channels']):
            a=c['alternatives']
            result=dict(case=d['case'],channel=pol,exact=c['literal'],gate=d['gate'],worst=c['worst'],
                  scaled_defect=c['scaled_defect'],inv_cpu=c['full_cpu'],production=c['estimated'])
            for label in ('2','4','8','16','repeat1','repeat2','repeat3'):
                result['est'+label]=a[label][0]
                result['cpu'+label]=a[label][1]
            yield result
if __name__=='__main__':
    save(ROOT/'sensitivity.csv',list(projections()))
    save(ROOT/'condition.csv',list(conditions()))
