"""Compare all public full-precision monostatic fields and aggregate paired timings."""
from pathlib import Path
from collections import defaultdict
import json
from statistics import median
import numpy as np

base=Path(__file__).resolve().parent / "results"
sets=defaultdict(list)
for path in sorted(base.glob("*_*.json")):
    j=json.loads(path.read_text())
    if "case" not in j:
        continue
    rr=base/(j["case"]+"_off_"+str(j["repeat"])+".npz")
    if not rr.exists():
        continue
    with np.load(path.with_suffix(".npz")) as got, np.load(rr) as want:
        errors={}
        channel_peak={}
        max_db={}
        for p in ("VV","HH"):
            s=got[p+"_table"]; r=want[p+"_table"]
            np.testing.assert_array_equal(s[:,:3],r[:,:3])
            z=s[:,5]+1j*s[:,6]; y=r[:,5]+1j*r[:,6]
            errors[p] = np.max(abs(z-y))/np.max(abs(y))
            channel_peak[p]=np.max(abs(y))
            max_db[p]=np.max(abs(s[:,4]-r[:,4]))
        worst=max(errors.values())
        assert worst < 1e-9,(path,worst)
        j.update(worst_field_over_channel_peak=worst, field_errors_by_channel=errors,
                 reference_channel_peaks=channel_peak,max_db_diff=max(max_db.values()))
    sets[(j["case"],j["route"])].append(j)
summary=[]
for (case,route), arr in sets.items():
    def sum_pol(j,key):
        return sum(v[key] for v in j['channels'])
    def field(j,key,default=0.):
        return [v.get(key,default) for v in j['channels']]
    def col(v):
        if 'production' in v:
            return v['production']['solved_columns']
        return v['kept_columns']+sum(b['failed'] for b in v['batches'])
    ang=[]
    for j in arr:
        x={'wall_s':j['wall_s'],'sweep_s':sum_pol(j,'sweep_s'),'requested_rhs_s':sum_pol(j,'requested_rhs_s')}
        x['rhs_plus_sweep_s']=x['sweep_s']+x['requested_rhs_s']
        for key in ('training_rhs_s','dft_and_selection_s','modal_solve_s','setup_s'):
            x[key]=sum(field(j,key))
        for key in ('reconstruction_s','checks_s','fallback_s'):
            x[key]=sum(b[key] for s in j['channels'] for b in s['batches'])
        ang.append(x)
    rows=[b for j in arr for v in j['channels'] for b in v['batches']]
    out=dict(case=case,route=route,repetitions=len(arr), solved_columns_per_pol=[[col(v) for v in j['channels']] for j in arr],
             n=arr[0]['channels'][0]['n'],kR=arr[0]['channels'][0]['k_radius'],median={k:median(x[k] for x in ang) for k in ang[0]},
             wall_range=[min(x['wall_s'] for x in ang),max(x['wall_s'] for x in ang)],
             rhs_plus_sweep_range=[min(x['rhs_plus_sweep_s'] for x in ang),max(x['rhs_plus_sweep_s'] for x in ang)],
             max_field_over_peak=max(j['worst_field_over_channel_peak'] for j in arr),max_db_diff=max(j['max_db_diff'] for j in arr),
             max_proposed_rel=max((b['max_proposed_relative'] for b in rows),default=0.),
             max_proposed_rhs_error=max((b['max_relative_rhs_error'] for b in rows),default=0.),
             max_proposed_backward=max((max(b['max_proposed_scaled'],b['max_proposed_physical']) for b in rows),default=0.),
             failed_columns_per_pol=[[sum(b['failed'] for b in v['batches']) for v in j['channels']] for j in arr],
             numerical_fields=[dict(repeat=j['repeat'],peak=j['reference_channel_peaks'],errors=j['field_errors_by_channel']) for j in arr])
    summary.append(out)
    print(f"{case:12s} {route:7s} {len(arr):d} {out['solved_columns_per_pol'][0]} {out['median']['rhs_plus_sweep_s']:.3f} {out['median']['wall_s']:.3f} {out['wall_range'][0]:.3f}..{out['wall_range'][1]:.3f} {out['max_field_over_peak']:.2e}")
(base/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
