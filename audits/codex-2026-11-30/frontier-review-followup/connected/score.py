"""Raw-array scoring and integrity checks for the regional transmission experiments."""
from pathlib import Path
import json
import numpy as np
H=Path(__file__).resolve().parent
def fields(path):
    with np.load(path) as z:
        if 'angles' in z:np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
        v={p:z[p] for p in ('TE','TM')}
        assert all(a.shape==(180,) and np.iscomplexobj(a) and np.isfinite(a).all() for a in v.values())
        return v
def diff(x,y):
    x,y=fields(x),fields(y)
    return {p:float(np.max(abs(x[p]-y[p]))/np.max(abs(y[p]))) for p in x}
def reference(tag):
    if tag.startswith('j-'):
        m=tag.split('-')[1];return ('contrast' if m=='reverse' else m)+'-p3-um1100-d6.npz'
    if 'square' in tag:return 'square_0.0001_12_16.npz' if tag.startswith('detuned') else 'square_0_12_16.npz'
    if 'twin' in tag:return 'twin5_12_16.npz'
    return 'ref_'+('3' if 'three' in tag else 'near' if 'near-q' in tag else 'star')+'_8_12.npz'
def score():
    rows={}
    for path in sorted((H/'results').glob('*.npz')):
        r=json.loads(path.with_suffix('.json').read_text());ref=reference(path.stem)
        rows[path.stem]=dict(reference=ref,err=diff(path,H/'reference'/ref),unknowns=r['checks']['TE']['unknowns'],conds={p:r['checks'][p]['cond1'] for p in ('TE','TM')},elapsed=r['wall_s'],peak_MiB=r['peak_MiB'])
    pairs={}
    for x,y in [('j-contrast-q6d5','j-reverse-q6d5'),('j-equal-q6d5','j-plain-q6d5'),('exact-q6d6','exact-q8d8'),('twin-q6d6','twin-q8d8'),('direct-exact-q5d4','exact-q5d4')]:
        pairs[x+' vs '+y]=diff(H/'results'/(x+'.npz'),H/'results'/(y+'.npz'))
    cross={}
    for x,y in [('exact-q8d8','../volume/results/held-star-local-p4-a12-d10.npz'),('twin-q8d8','../twin/results/ref3/fields.npz'),('twin-q8d8','../twin/results/trace8/fields.npz')]:
        if (H/y).is_file():cross[x+' vs '+y]=diff(H/'results'/(x+'.npz'),H/y)
    assert max(rows['exact-q6d6']['err'].values())<1e-4 and max(rows['twin-q6d6']['err'].values())<1e-4
    assert min(rows['direct-exact-q5d4']['err'].values())>1 and max(rows['direct-near-q5d4']['err'].values())<1e-4
    assert max(rows['fourwidth-twin-q6d6']['err'].values())<1e-4 and max(rows['fourwidth-twin-q6d6']['err'].values())>1e-5
    assert rows['square-d8']['err']['TE']>.1
    assert max(pairs['j-contrast-q6d5 vs j-reverse-q6d5'].values())<1e-12
    assert rows['robin-square-q8d7']['err']['TE']<1e-4 and rows['robin-held-q6d6']['err']['TM']>.001
    out=dict(rows=rows,fixed_mesh_controls=pairs,cross_method=cross)
    (H/'scores.json').write_text(json.dumps(out,indent=2)+'\n')
    return out
if __name__=='__main__':
    scores=score()
    print('Verified',len(scores['rows']),'dual-polarization files.')
    for tag in ('exact-q4d2','exact-q5d4','exact-q6d6','exact-q8d8','twin-q6d6','fourwidth-twin-q6d6','fourwidth-held-q6d6'):
        print(tag,scores['rows'][tag])
