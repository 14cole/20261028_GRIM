"""Report full complex same-mesh errors, receiver order and peak process memory."""
import argparse
import json
from pathlib import Path
import numpy as np

def score(path, dense, compressed):
    def record(label, suffix='json'):
        return json.loads((path/f'{label}.{suffix}').read_text())
    runs=[record(x) for x in (dense,compressed)]
    result=dict(cases=[dense,compressed],unknowns=runs[0]['operators'][0]['unknowns'],
                regions=runs[0]['regions'],panels=runs[0]['operators'][0]['panels'],grid=runs[0]['grid'],
                timing={x:record(x,'timing.json') for x in (dense,compressed)}, errors={})
    for rec in runs:
        assert rec['status']=='published'
        assert all(q['passed'] for row in rec['metadata'] for q in row.values())
    assert all(op['kind']=='HMatrixOperator' and op['far_lists']>0 for op in runs[1]['operators'])
    with np.load(path/f'{dense}.npz') as d, np.load(path/f'{compressed}.npz') as c:
        for axis in ('frequencies','observation','incidence'):
            assert np.array_equal(c[axis],d[axis])
        for p in ('VV','HH'):
            scale=np.max(np.abs(d[p]),axis=(1,2))
            assert np.isfinite(c[p]).all() and (scale>0.).all()
            delta=np.max(np.abs(c[p]-d[p]),axis=(1,2))/scale
            assert np.max(delta)<1.e-8, (p,delta)
            result['errors'][p]=list(delta)
        result['values_compared']=int(2*d['VV'].size)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('dir',type=Path)
    ap.add_argument('dense');ap.add_argument('compressed'); a=ap.parse_args()
    result=score(a.dir,a.dense,a.compressed)
    text=json.dumps(result,indent=2,allow_nan=False)+'\n'
    (a.dir/f'{a.compressed}.comparison.json').write_text(text)
    print(text)
