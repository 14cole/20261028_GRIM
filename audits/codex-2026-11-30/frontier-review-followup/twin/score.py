"""Recalculate the twin controller's field failure and the gap interventions from raw arrays."""
from pathlib import Path
import os,json
import numpy as np
root=Path(__file__).resolve().parent
survey=Path(os.environ.get('SURVEY',root.parent/'claude/audits/claude-2026-11-30/frontier-review')).resolve()
base=root/'results';angles=np.arange(0.,360.,2.)
def load(p):
    with np.load(p) as z:
        if 'angles' in z: np.testing.assert_array_equal(z['angles'],angles)
        vals={k:z[k] for k in ('TE','TM') if k in z}
        assert all(np.iscomplexobj(v) and v.shape==(len(angles),) and np.isfinite(v).all() for v in vals.values())
        return vals
def diff(x,y):
    return {k:float(np.max(abs(v-y[k]))/np.max(abs(y[k]))) for k,v in x.items() if k in y}
def read(name):
    return load(base/name/'fields.npz')
def rec(p,n):
    return json.loads((p/n).read_text())
native=read('ref3');trace=read('trace8')
original=load(survey/'results/cxref/twin5_12_16.npz')
out={'raw_scores':{},'claude_cxref_controls':{},'controller':{},'cost':{}}
for file in sorted(base.glob('*/fields.npz')):
    x=load(file)
    out['raw_scores'][file.parent.name]={'vs_reference_P3':diff(x,native),'vs_reference_trace8':diff(x,trace),'vs_claude_reference':diff(x,original)}
for file in sorted((survey/'results/cxref').glob('twin5*.npz')):
    out['claude_cxref_controls'][file.stem]=diff(load(file),native)
old=[load(survey/f'results/t1c/twin_{lab}.npz') for lab in ('coarse','fine')]
new=[read(lab) for lab in ('coarse','fine')]
out['controller']['original_change']=diff(*old)
out['controller']['replay_change']=diff(*new)
out['controller']['archived_vs_rerun']={lab:diff(x,y) for lab,x,y in zip(('coarse','fine'),new,old)}
out['controller']['ratio_fine_error_over_change']={k:diff(new[1],native)[k]/diff(*new)[k] for k in ('TE','TM')}
out['controller']['1e-3_both_changes_le_half_target']=all(v<=5e-4 for v in diff(*new).values())
out['controller']['1e-3_both_fine_errors_le_target']=all(v<=1e-3 for v in diff(new[1],native).values())
assert out['controller']['1e-3_both_changes_le_half_target'] and not out['controller']['1e-3_both_fine_errors_le_target']
assert all(max(v.values())<5e-13 for v in out['controller']['archived_vs_rerun'].values())
assert max(diff(trace,native).values())<2e-7
assert max(diff(read('ref2'),native).values())<1e-7
assert diff(read('actual-project'),native)['TE']>1e-4
assert max(diff(read('actual-gap2'),native).values())<2e-6
assert max(diff(read('actual-gap1'),native).values())<2e-7
assert all(np.array_equal(np.load(base/t/'solved-mesh.npz')['endpoints'].shape[1:],[2,2]) for t in ('actual-fine','actual-gap1'))
out['actual_geometry']={}
for p in sorted(base.glob('actual-*/record.json')):
    inp=json.loads(p.read_text());out['actual_geometry'][p.parent.name]={key:inp[key] for key in ('submitted','solved','panels','unknowns')}
for p in sorted(base.glob('*/host.json')):
    out['cost'][p.parent.name]={k:v for k,v in json.loads(p.read_text()).items() if k in ['wall_s','tree_peak_mib']}
out['transfer_held']={p.stem:json.loads(p.read_text()) for p in sorted((base/'held-filter').glob('*.json'))}
assert len(out['transfer_held'])==3 and all(v['max_h_over_gap']>4 and max(v['archived_fine_error'].values())<2e-7 for v in out['transfer_held'].values())
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['controller'],indent=2))
