"""Recalculate the review's decisions directly from archived numeric fields."""
from pathlib import Path
import json
import numpy as np

root=Path(__file__).resolve().parent
pols=('TE','TM')
def read(path):
    with np.load(root/path) as f:
        for key in ('angles','angles_deg'):
            if key in f:
                np.testing.assert_array_equal(f[key],np.arange(0,360,2))
        data={p:f[p] for p in pols}
    for field in data.values():
        assert field.shape==(180,) and np.iscomplexobj(field) and np.all(np.isfinite(field))
    return data

def rel(a,b):
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in pols}
def diff(x,y):
    return rel(read(x),read(y))

m='modes/results/'
slot='slot/results/'
main='current/offset/'
witness='agreement/offset/slot-0.5-0.2-4.15/'
jobs='claude/audits/claude-2026-11-30/methods-survey/results/jobs/'
refs='references/results/'
reference=read(witness+'ref-p3-28.npz')
ny=read(witness+'n.npz')
out={'exact_6_6_error':rel(ny,reference)}
for name in ('standard95','specified68'):
    g=read(main+name+'.npz')
    a,b=rel(ny,g),rel(g,ny)
    d=max(*a.values(),*b.values())
    error=rel(g,reference)
    assert d<.001<min(error['TE'],out['exact_6_6_error']['TE'])
    out[name]={'max_two_channel_agreement_fraction':d,'relative_errors':error}
assert not json.loads((root/(main+'strict95.json')).read_text())['ok']

sq=m+'square-ref-q3-d9-none-p0.5-ppw7.0-k0.0.npz'
u=m+'u-ref-q3-d12-none-p0.5-ppw10.0-k0.0.npz'
fine=m+'square-candidate-q9-d7-none-p0.5-ppw5.0-k0.0.npz'
out['square_fine']=diff(fine,sq)
out['square_change']=diff(m+'square-candidate-q8-d6-none-p0.5-ppw5.0-k0.0.npz',fine)
assert out['square_fine']['TE']>.06 and max(out['square_change'].values())<.01
out['square_probe_free']=diff('probefree/results/square-n1280-g2-k0.0.npz',sq)
assert max(out['square_probe_free'].values())<4e-6
out['concave_fine']=diff(m+'u-candidate-q9-d9-none-p0.5-ppw5.0-k0.0.npz',u)
assert out['concave_fine']['TE']>.38
for gap,ref,kind in [('0.3',refs+'twin-p3-h30-d15-r0.57-g2/fields.npz','align'),('0.06',slot+'gal-gap0.06-N28-d13-P3.npz','aligngrade')]:
    prefix=slot+f'ny-gap{gap}-o8-d8-q32-'
    before,after=diff(prefix+'stock.npz',ref),diff(prefix+kind+'.npz',ref)
    assert before['TE']/after['TE']>200 and after['TE']<4e-7
    out['gap_'+gap]={'original':before,'projected_tip':after}
out['notch_15']=diff(jobs+'nystrom_notch_15_8_12.npz',refs+'notch-p3-h37-d20-r0.56-g1-floor8e-09/fields.npz')
out['twin_15']=diff(jobs+'nystrom_twin_15_12_16.npz',refs+'twin-p3-h32-d17-r0.54-g2-floor1e-08/fields.npz')
assert max(out['notch_15'].values())<1.2e-7 and 3.9e-6<out['twin_15']['TE']<4.1e-6
out['acute']=diff('tipsize/results/tip-nystrom-6-6.npz','tipsize/results/tip-ghost-152-12.npz')
out['large']=diff('tipsize/results/long-nystrom-6-6.npz','tipsize/results/long-ghost-22-10.npz')
assert out['acute']['TE']>1e-4 and max(out['large'].values())<6e-7
out['homogeneous_seam']=diff('junction/results/equal-p3-um1100-d6.npz','junction/results/plain-p3-um1100-d6.npz')
assert max(out['homogeneous_seam'].values())<3e-10
print(json.dumps(out,indent=2))
