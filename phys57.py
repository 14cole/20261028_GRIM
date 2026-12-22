from trial57 import D,trial,h,cached,vary
from fixtures import variant
import circle,numpy as np,json,sys
sys.path.insert(0,str(D.parent/"study"))
import physical
if sys.argv[1]=='series':
    rows=[]
    for k in ('cyl384','cyl768','extreme'):
        circle.eps[2]=400 if k=='extreme' else 100
        circle.k[:]=2*np.pi*1e9/299792458.*np.sqrt(circle.eps)
        a,b=circle.series(22),circle.series(35)
        for tag in ['old0','pow0','seeds' if k=='extreme' else 'compared']:
            p=D/'work'/k/tag
            m=json.loads(p.with_suffix('.json').read_bytes())
            v=np.load(p.with_suffix('.npy'),allow_pickle=False)
            assert m['fields']==trial.sha(v)
            r=v/b
            rows.append(dict(case=k,tag=tag,series_delta=float(abs(a/b-1).max()),
                err=abs(r-1).max(axis=0).tolist(),db=abs(20*np.log10(abs(r))).max(axis=0).tolist(),
                phase=abs(np.angle(r,deg=True)).max(axis=0).tolist()))
    (D/'results/series.json').write_text(json.dumps(rows,indent=2)+'\n')
else:
    import os
    key,arm=sys.argv[1:]
    physical.study=D
    if key in ('weak','stack','loss','ecc'):trial.specimen=variant
    if arm!='dense':
        import norm57
        norm57.install()
        cached.install()
        vary(arm)
        os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    physical.bistatic(key,arm)
