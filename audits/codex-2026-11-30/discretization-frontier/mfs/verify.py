"""Recompute the raw field comparisons and check axes, quality measurements and process records."""
import json
from pathlib import Path
import numpy as np
from mfs import ANGLES
from holdout_cases import CASES,count
from summarize import compare,load

ROOT=Path(__file__).resolve().parent

def verify():
    meta=json.loads((ROOT/'summary.json').read_text())
    ref=np.load(ROOT/'refs/combined.npz',allow_pickle=False)
    np.testing.assert_array_equal(ref['angles'],ANGLES)
    rows={(r['case'],r['N'],r['offset'],r['placement']):r for r in meta['rows']}
    assert len(rows)==100
    for path in sorted((ROOT/'results').glob('*.json')):
        info=json.loads(path.read_text())
        key=(info['geometry'],info['sources_per_contour_requested'],info['offset'],info.get('placement','radial'))
        r=rows[key]
        with np.load(path.with_suffix('.npz'),allow_pickle=False) as z:
            np.testing.assert_array_equal(z['angles'],ANGLES)
            for pol in ('TE','TM'):
                pred=z[pol]; exact=ref[key[0]+'_'+pol]
                assert pred.shape==exact.shape==(180,) and np.iscomplexobj(pred) and np.isfinite(pred).all()
                np.testing.assert_allclose(r[pol],np.max(abs(pred-exact))/np.max(abs(exact)),rtol=2e-14,atol=0)
                np.testing.assert_allclose(info['quality'][pol]['heldout_max'],np.max(z['heldout_'+pol]),rtol=2e-14)
        assert info['wall_s']>0 and info['process_wall_s']>=info['wall_s'] and info['peak_MiB']>0
    out=[]
    for c in CASES:
        folder=ROOT/'holdout'
        def ext(n):
            a,b=load(folder/f'{c}-{n//2}.npz'),load(folder/f'{c}-{n}.npz')
            return {pol:b[pol]+(b[pol]-a[pol])/3 for pol in b}
        f=load(folder/f'{c}-mfs.npz')
        data=json.loads((folder/f'{c}-mfs.json').read_text())
        err=compare(f,ext(512));unc=compare(ext(256),ext(512))
        assert max(unc.values())<=2e-4
        held=max(data['quality'][pol]['heldout_max'] for pol in ('TE','TM'))
        assert data['sources_per_contour_requested']==count(c) and data['offset']==.75 and data['placement']=='confocal'
        out.append(dict(case=c,fitted_N=count(c),TE=err['TE'],TM=err['TM'],reference_spread=unc,
                        heldout_max=held,passed=held<=1e-3,wrong_publication=held<=1e-3 and max(err.values())>1e-3,
                        process_s=data['process_wall_s'],solve_s=data['wall_s'],MiB=data['peak_MiB']))
    (ROOT/'holdout-results.json').write_text(json.dumps(out,indent=2)+'\n')
    return out

if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
