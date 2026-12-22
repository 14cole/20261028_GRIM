from job import D,trial,install
import json,numpy as np
from bistatic import evaluate
import panels,radial,circle
def bistatic():
    info={}
    for k in ('notch','shield','ramp','magnet','backed','insert','islands','loose'):
        a,b=evaluate(k)
        install('joint')
        try:c,d=evaluate(k)
        finally:
            panels.op._integrate_linear_pairs_box_sk_batched=panels.stock
            radial.op._integrate_linear_touching_pairs_sk_batched=radial.base
        er=trial.compare(c.reshape(-1,2),a.reshape(-1,2))
        info[k]=dict(stock=b,joint=d,error=er)
        print(k,er['peak'],max(d['reciprocity']),max(d['scatter_extinction_max']),flush=True)
    (D/'results/bistatic.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')
def convergence():
    out=[]
    for case in ['cyl192','cyl384','cyl768','extreme']:
        circle.eps[2]=400. if case=='extreme' else 100.
        circle.k[:]=2*np.pi*1e9/299792458.*np.sqrt(circle.eps)
        a,b=circle.series(25),circle.series(41)
        for name in ('ref','autostock','autojoint','compressedstock','compressedjoint'):
            p=D/'work'/case/name
            m=json.loads(p.with_suffix('.json').read_bytes())
            x=np.load(p.with_suffix('.npy'),allow_pickle=False)
            assert trial.sha(x)==m['fields']
            q=x/b
            out.append(dict(case=case,tag=name,series_delta=float(abs(a/b-1).max()),
                err=abs(q-1).max(axis=0).tolist(),db=abs(20*np.log10(abs(q))).max(axis=0).tolist(),
                phase=abs(np.angle(q,deg=True)).max(axis=0).tolist()))
    (D/'results/series.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
    import sys
    {'series':convergence,'bistatic':bistatic}[sys.argv[1]]()
