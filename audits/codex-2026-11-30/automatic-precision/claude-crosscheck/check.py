"""Re-score selected raw Claude solves without importing its study or solver."""
import json
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent/'upstream/results'; data=json.loads((root/'jobs_auto_summary.json').read_text());summary={(r['case'],r['method']):r for r in data};rows=[]
for f in sorted((root/'jobs_auto').glob('*.npz')):
    method,case=f.stem.split('__'); row=summary[case,method]; d={'case':case,'method':method}
    with np.load(f) as cand,np.load(root/('ref' if case.startswith('wedge') else 'mixed_ref')/(case+'.npz')) as ref:
        idx=[np.flatnonzero(np.isclose(ref['angles_deg'],angle,rtol=0.,atol=1e-12)).item() for angle in cand['angles_deg']]
        for p in ['TE','TM']:
            truth=ref['ref_'+p][idx]; field=cand[p];assert len(field)==len(truth)==180
            d[p]=float(max(abs(field-truth))/max(abs(truth)));assert np.isclose(d[p],row['error'][p],rtol=2e-12,atol=1e-15)
    rows.append(d)
ratios=[]
for case in ['wedge_15','mixed_x1_15','mixed_x2_15']:
    base=summary[case,'auto_tight_L0']; deep=summary[case,'auto_tight_L12'];uni=summary[case,'uniform_dense_1e-4' if case!='mixed_x2_15' else 'uniform_compressed_1e-4']
    ratios.append(dict(case=case,ladder_method=uni['method'],baseline_auto_seconds=base['wall_s'],baseline_auto_mib=base['peak_rss_mib'],uniform_over_auto_wall=uni['wall_s']/base['wall_s'],uniform_over_auto_rss=uni['peak_rss_mib']/base['peak_rss_mib'],layers12_wall_saved_percent=100*(1-deep['wall_s']/base['wall_s']),layers12_peak_saved_percent=100*(1-deep['peak_rss_mib']/base['peak_rss_mib']),layers12_error_factor={p:base['error'][p]/deep['error'][p] for p in ['TE','TM']}))
print(json.dumps(dict(raw_fields=rows,ratios=ratios),indent=2))
