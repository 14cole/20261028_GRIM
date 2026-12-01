"""Replay the published fields and the sampled/withheld residual records."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
res=root/'results'
def read_field(tag,folder=res):
    with np.load(folder/(tag+'.npz')) as f:
        np.testing.assert_array_equal(f['angles'],np.arange(180)*2)
        out={k:f[k] for k in ('TE','TM')}
        assert all(len(x)==180 and np.iscomplexobj(x) and np.isfinite(x).all() for x in out.values())
        return out
def field_delta(a,b):
    return {k:float(np.max(abs(a[k]-b[k]))/np.max(abs(b[k]))) for k in a}
same=read_field('dense-0')
fine=read_field('reference-56')
s=dict(metric='Peak-normalized max absolute complex field difference, separately per polarization',fine_dense_spread=field_delta(read_field('reference-32'),fine),dense_P1_to_P3=field_delta(same,fine),runs={})
volume=read_field('p4-14',root/'volume_results')
vol_coarse=read_field('p4-9',root/'volume_results')
s['volume_refinement']=field_delta(vol_coarse,volume)
s['P3_to_volume']=field_delta(fine,volume)
s['dense_P1_to_volume']=field_delta(same,volume)
for f in sorted(res.glob('*.json')):
    rec=json.loads(f.read_text());tag=f.stem
    if tag.startswith('reference-'):continue
    row=dict(returned=rec['published'],wall=rec['wall_s'],rss=rec['peak_mib'])
    if rec['published']:
        ff=read_field(tag)
        row.update(backend=rec['linear_backend'],quality=rec['quality_gate']['passed'],vs_same_mesh=field_delta(ff,same),vs_fine_P3=field_delta(ff,fine),vs_volume_P4=field_delta(ff,volume),published_max_residual=rec['residual_norm_max'],sample_operator_error=next((x.get('gate') for x in rec['operators'] if x['pol']=='TE'),None),rejection=rec['hmatrix_fallback'])
        err=[v for v in rec['exact_residuals'] if v['cols']==180]
        if err:row.update(selected_row_solution_residual=err[-1]['withheld'],sampled_solution_residual=err[-1]['sampled'])
    if 'injection' in rec:
        row['list_units']=rec['injection']['scaled_perturbation_over_list_tolerance']
        row['row_relative_gain']=rec['injection']['effective_gain']
    s['runs'][tag]=row
assert len(s['runs'])==14,sorted(s['runs'])
assert max(s['runs']['none-0']['vs_same_mesh'].values())<1e-8
assert max(s['P3_to_volume'].values())<.0001
assert s['runs']['hidden-1']['vs_volume_P4']['TE']>.001
assert s['runs']['hidden-1']['vs_fine_P3']['TE']>.001
for mode in ('sampled','hidden'):
 for size in ('10','10000'):
    row=s['runs'][f'list-{mode}-{size}']
    assert abs(row['list_units']-float(size))<1e-8
    assert bool(row['rejection'])==(mode=='sampled')
for mode in ('hidden','sampled'):
 for gain in ('1e-7','1e-3','1','20'):
    data=s['runs'][mode+'-'+gain]
    assert data['returned'] and data['quality']
    if mode=='sampled':
        assert data['rejection'] and max(data['vs_same_mesh'].values())<1e-8
    else:
        assert not data['rejection']
        assert data['sample_operator_error']==s['runs']['none-0']['sample_operator_error']
(root/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
print('reference',s['fine_dense_spread'],s['dense_P1_to_P3'])
for tag,v in s['runs'].items():
 print(tag,v['backend'],float('nan') if 'list_units' not in v else v['list_units'],v['vs_same_mesh']['TE'],v['vs_fine_P3']['TE'],v['published_max_residual'],v.get('selected_row_solution_residual'),v.get('sample_operator_error'))
