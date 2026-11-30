from pathlib import Path
import json,numpy as np
root=Path(__file__).resolve().parent
prior=root.parent/'agreement/offset/slot-0.5-0.2-4.15'
def fields(p):
    with np.load(p) as z:
        np.testing.assert_array_equal(z['angles'],np.arange(0,360,2))
        return {k:z[k] for k in ('TE','TM')}
def difference(a,b,den):
    return {k:float(np.max(abs(a[k]-b[k]))/np.max(abs(den[k]))) for k in a}
r=fields(prior/'ref-p3-28.npz'); n=fields(prior/'n.npz')
out={}
for case,orig in [('standard95','s-95-standard'),('specified68','g-3-68')]:
    f=fields(root/'offset'/(case+'.npz'));old=fields(prior/(orig+'.npz'))
    out[case]=dict(current_error=difference(f,r,r),nystrom_error=difference(n,r,r),
                   normalized_on_current=difference(f,n,f),normalized_on_nystrom=difference(f,n,n),
                   baseline_vs_current=difference(old,f,f))
    assert max(*out[case]['normalized_on_current'].values(),*out[case]['normalized_on_nystrom'].values()) < .001
    assert out[case]['current_error']['TE'] > .002 and out[case]['nystrom_error']['TE']>.002
    assert max(out[case]['baseline_vs_current'].values())<1.e-9
s=json.loads((root/'offset/strict95.json').read_text())
assert not s['ok'] and 'mesh convergence failed' in s['reason']
out['scaled_strict95']=s['reason']
(root/'offset-check.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=1))
