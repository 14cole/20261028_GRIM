"""Post-timing comparison against refined native fields with exact angle-order checks."""
from pathlib import Path
from statistics import median
import json,numpy as np
root=Path(__file__).resolve().parent

def reference(case,count):
    if case=='asymmetric' and count==360:
        full=root.parent/'adaptive/full_angle_reference/asymmetric_s64_p2.npz'
        if full.exists(): return full
    return root.parent/'reference'/f"{case}_s{16 if case=='regular32' else 128}.npz"


def field_errors(trial,ref):
    with np.load(trial) as x,np.load(ref) as z:
        axis=x['angles_deg']; desired=z['angles_deg']
        ids=np.searchsorted(axis,desired)
        assert np.array_equal(axis[ids],desired)
        return {p:float(np.max(abs(z[p]-x[p][ids]))/np.max(abs(z[p]))) for p in ('TE','TM')}, len(ids)


ship=[]
for p in sorted((root/'results').glob('*_r0.json')):
    records=[json.loads(p.with_name(p.name.replace('_r0.',f'_r{r}.')).read_text()) for r in (0,1)]
    assert all(m['success'] for m in records),p
    ref=reference(records[0]['case'],records[0]['angles'])
    m=records[0]['metadata'];d=records[0]
    err,links=field_errors(p.with_suffix('.npz'),ref)
    repeated,_=field_errors(p.with_suffix('.npz'),p.with_name(p.name.replace('_r0.','_r1.')).with_suffix('.npz'))
    paired_path=root/'results'/f"{d['case']}_dense_{d['angles']}_r0.npz"
    native_delta,_=field_errors(p.with_suffix('.npz'),paired_path)
    fine=m['mesh_convergence']
    route=m.get('backend_selection',{}).get('selected',d['route'])
    ship.append(dict(case=d['case'],angles=d['angles'],route=d['route'],actual=route,
        time_s=[v['wall_s'] for v in records],median_s=median(v['wall_s'] for v in records),
        peak_mib=[v['peak_rss_mib'] for v in records],max_mib=max(v['peak_rss_mib'] for v in records),
        n=m['dense_largest_system'],cp=int(fine['base_panel_count']),fp=int(fine['fine_panel_count']),mesh_drift=fine['complex_max_normalized'],
        actual_quadrature=d['kernel_libraries_loaded'],reference=ref.relative_to(root.parent).as_posix(),overlap_angles=links,
        method=m['solver_method'],repeat_delta=repeated,versus_dense=native_delta,error=err))
mat=[]
all_levels=[]
for p in sorted((root/'matched').glob('*/record.json')):
    j=json.loads(p.read_text())
    for row in j['levels']:
        ref=reference(j['case'],180)
        err,n=field_errors(p.parent/f"s{row['sub']}.npz",ref)
        all_levels.append(dict(case=j['case'], route=j['route'], repeat=j['repeat'], sub=row['sub'],
            n=row['unknowns'], local_s=row['level_s'],cumulative_s=row['cumulative_s'],peak_mib=row['peak_mib'],error=err))
    for limit,row in j['accepted'].items():
        ref=reference(j['case'],180); err,n=field_errors(p.parent/f"s{row['sub']}.npz",ref)
        assert n==180
        mat.append(dict(case=j['case'],route=j['route'],repeat=j['repeat'],target=float(limit),s=row['sub'],
            n=row['unknowns'],panels=row['panels'],cumulative_s=row['cumulative_s'],peak_mib=row['peak_mib'],error=err,
            reference=ref.relative_to(root.parent).as_posix(),two_change=[max(level['changes'].values()) for level in j['levels'] if level['sub'] in (row['sub'],row['sub']//2)]))
diag=[]
for p in sorted((root/'results').glob('*_r9.json')):
    j=json.loads(p.read_text());m=j['metadata']
    comp=[dict(tiles=f['compressed']['tiles'], compressed_tiles=f['compressed']['compressed_tiles'], inverse=p['inverse_builder'],dense_fallbacks=p.get('dense_fallbacks'), gmres=f['gmres_columns']) for f in m['compressed_factors'] for p in f['preconditioners']]
    diag.append(dict(case=j['case'],route=j['route'],native=j['trace_counts'],compressed=comp))
(root/'summary.json').write_text(json.dumps(dict(shipping=ship,matched=mat,matched_levels=all_levels,trace=diag),indent=2)+'\n')
for s in ship:
 print(s['case'],s['angles'],s['route'],round(s['median_s'],3),round(s['max_mib'],1),s['overlap_angles'],f"{100*max(s['error'].values()):.5f}%")
for s in mat:
 print('match',s['case'],s['route'],s['repeat'],s['target'],s['s'],round(s['cumulative_s'],2),round(s['peak_mib'],1),f"{100*max(s['error'].values()):.5f}%")
