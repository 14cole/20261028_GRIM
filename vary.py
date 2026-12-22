"""Two additional paired fit and validation seeds on the two-body threshold crossing."""
from isolate import D,trial,run,load,cases,key,out
import sys,json,numpy as np,isolate
labels=['radial','stream','base','joint','weightedJoint','weighted']
cases['base']=('stock','standard','auto','compressed')
cases['joint']=('joint','standard','auto','compressed')
def launch(seed,tag):
    isolate.target=D/'isolate'/('v'+str(seed))
    entry=trial.entry
    def seeded(k,a,i,d,tag,threads):
        entry(k,a,0 if tag=='ref' else seed,d,tag,threads)
    trial.entry=seeded
    run(tag)
def combine():
    a,base=load(out,'ref')
    rows=[]
    for seed in (2,4):
        path=D/'isolate'/('v'+str(seed))
        ref,v=load(path,'ref')
        assert np.array_equal(v,base) and a['mesh']==ref['mesh']
        baseline,st=load(path,'base')
        for tag in labels:
            r,x=load(path,tag)
            assert r['scene']==a['scene'] and r['mesh']==a['mesh'] and r['rep']==seed
            assert r['quality'] and r['backend']=='cpu_hmatrix' and r['seeds']==baseline['seeds']
            assert [b['b'] for b in r['batches']]==[b['b'] for b in a['batches']]
            vv=trial.compare(x,base)
            assert vv==ref['comparisons'][tag]
            err=abs(x-base)/abs(base).max(axis=0)
            audits=[b['audit'][tag] for b in ref['batches']]
            z=dict(arm=tag,seed=seed,condition=r['condition'],n=r['n'],backend=r['backend'],factor_rhs=r['rhs'],physics=max(t[0] for t in audits),
                equilibrated=max(t[1] for t in audits),p_miss=sum(t[2] for t in audits),eq_miss=sum(t[3] for t in audits),
                delta_stock=trial.compare(x,st)['peak'],hh_241_244=err[241:245,1].tolist(),seeds=r['seeds'],
                missed=np.argwhere(err>1.e-10).tolist(),fields=r['fields'],reference=a['fields'],**vv)
            rows.append(z)
            print(seed,tag,vv['peak'],vv['misses'],z['delta_stock'],z['equilibrated'],flush=True)
    (D/'results/seed-check.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='report':combine()
    else:launch(int(sys.argv[1]),sys.argv[2])
