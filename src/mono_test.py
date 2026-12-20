"""End-to-end monostatic 361-angle equality test and same-mesh dense audit."""
import hashlib,json,sys,os
import numpy as np
from pathlib import Path
from unittest.mock import patch
import model
from mono import mono
from scenes import spec
from score import scores,analytic
def run(case,arm,method,threads):
    if case=="coatw":
        spec[case]=spec["coat"]
        orig_geometry=model.geometry
        model.geometry=lambda b,name,n: orig_geometry(b,"coat",n)
    n,f,p=spec[case]
    root=Path('mono')
    tmp=Path(os.environ['R'])
    def fname(i):return tmp/(case+str(i)+'.npz')
    target=root/(case+'-'+method+'-'+arm)
    orig=model.b.sweep.solve
    records=[]
    def hook(fac,b,*args,**kw):
        start=b.copy()
        x=orig(fac,b,*args,**kw)
        record=dict(x=hashlib.sha256(x.tobytes()).hexdigest(),b=hashlib.sha256(start.tobytes()).hexdigest(),cols=x.shape[1])
        i=len(records)
        if arm=='fast':
            if method!='dense':
                np.savez(fname(i),b=start,x=x)
            else:
                with np.load(fname(i),allow_pickle=False) as prev:
                    assert start.tobytes()==prev['b'].tobytes()
                    y=prev['x']
                a,z=fac.backward_errors_by_column(y,start,start-fac.a@y)
                record.update(physical=float(a.max()),eq=float(z.max()),
                              misses=int(((a>1e-12)|(z>1e-12)).sum()))
        records.append(record)
        return x
    with patch.object(model.b.sweep,'solve',hook):
        x,r=mono(case,n,f,np.arange(361.),method,'off' if method=='dense' else 'auto',int(threads))
    assert len(records)==4 and sum(q['cols'] for q in records)==722
    r.update(arm=arm,batches=records)
    if arm=='fast':
        old=json.load(open(root/(case+'-'+method+'-base.json')))
        assert old['digest']==r['digest']
        for a,b in zip(old['batches'],records):
            assert a['b']==b['b'] and a['x']==b['x']
        np.save(str(target)+'.npy',x,allow_pickle=False)
        if method=='dense':
            y=np.load(next(p for p in root.glob(case+'-*-fast.npy') if 'dense' not in p.name))
            r['agreement']=scores(y[None],x[None])
            if case.startswith('circle'):
                ref=analytic(case,np.array([0.]),np.array([0.]),40)
                r['series']=float(np.max(abs(x-ref[0,0])/abs(ref[0,0])))
    with open(str(target)+'.json','x') as fp:json.dump(r,fp,allow_nan=False)
    print(case,method,arm,r['gate'],round(r['seconds'],2),r.get('agreement',{}).get('field'),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
