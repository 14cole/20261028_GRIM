"""Score P3 against the exact, intended smooth cylinder and the literal polygon independently."""
import json
import numpy as np
from score import *
truth,delta,detail=references('smooth'); smooth={p:exact_pec_circle(p) for p in ('TE','TM')};geom={'angles':ANG}
for p in smooth:
    np.testing.assert_allclose(smooth[p],exact_pec_circle(p,48),rtol=1e-13,atol=1e-13);geom[p]=smooth[p]
np.savez_compressed(ROOT/'references/analytic-smooth.npz',**geom)
geometry={p:error(truth[p],smooth[p]) for p in smooth}; qualified={p:geometry[p]+(1+geometry[p])*delta[p] for p in smooth};data=dict(curve_to_oracle=geometry,qualified_smooth_difference=qualified,polygon_uncertainty=delta,details=detail,rows=[])
for f in sorted((ROOT/'results').glob('*-smooth-*.json')):
    if f.name.endswith('.host.json'):continue
    d=json.loads(f.read_text());row=classify(d)
    if d['returned']:
        z=load_fields(f.with_suffix('.npz'));row['error_to_exact_smooth']={p:error(z[p],smooth[p]) for p in smooth}; assert max(qualified.values())<=.2*row['target']
    data['rows'].append(row)
(ROOT/'smooth-summary.json').write_text(json.dumps(data,indent=1)+'\n');print(geometry,qualified)
