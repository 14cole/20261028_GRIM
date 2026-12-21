"""Postprocess the analytic comparison. Run in the research root."""
from circle import series,concentric
from collect import read,matrix,save,table,resources,compare,records
from pathlib import Path
import numpy as np
def summarize():
    a=series(22)
    b=series(30)
    assert np.max(abs(a-b))<1e-13
    data={'limit':[[f.real,f.imag] for f in a],'series_delta':float(np.max(abs(a-b)))}
    rows=[]
    for n in (384,768):
        path=Path('data')/('cyl'+str(n))
        d,y=records(path,'dense0')
        trial={}
        for arm in ['stock','local','energy','weighted','dense']:
            tag=arm+'0'
            z,x=records(path,tag)
            assert z['scene']==d['scene'] and z['mesh']==d['mesh']
            assert [r['b'] for r in z['batches']]==[r['b'] for r in d['batches']]
            trial[tag]=z
            err=abs(x/a-1).max(axis=0)
            col=dict(sides=n,n=z['n'],arm=arm,relative_vv=err[0],relative_hh=err[1],
                    db=float(abs(20*np.log10(abs(x/a))).max()),phase=float(abs(np.angle(x/a,deg=True)).max()))
            if arm!='dense':
                e=compare(x,y)
                assert d['comparisons'][tag]==e
                batches=[r['audit'][tag] for r in d['batches']]
                col.update(field=e['peak'],field_misses=e['misses'],physical=max(t[0] for t in batches),
                           equilibrated=max(t[1] for t in batches),eq_misses=sum(t[3] for t in batches),**resources(z))
            rows.append(col)
        data[str(n)]=trial
    save('annulus.json',data)
    table('annulus.csv',rows)
if __name__=='__main__':summarize()
