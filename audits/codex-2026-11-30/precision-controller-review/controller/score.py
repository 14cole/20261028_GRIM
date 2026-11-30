"""Recompute whole-job resources, mesh decisions, true discrepancies and equality checks."""
import json
from pathlib import Path
from statistics import median
import numpy as np

root=Path(__file__).resolve().parent;rows={}
with np.load(root/'references/w35_4.2_p3_deeper.grim') as ref, np.load(root/'references/w35_4.2_p3_ref160.grim') as ref2:
    truth=dict(zip(('TE','TM'),ref['rcs_complex'][:,0,0,:].T))
    other=dict(zip(('TE','TM'),ref2['rcs_complex'][:,0,0,:].T))
    drift={k:float(max(abs(other[k]-v))/max(abs(v))) for k,v in truth.items()}
for path in sorted((root/'runs').glob('*/record.json')):
    rec=json.loads(path.read_text());md=rec.get('metadata',{});adapt=md.get('adaptive_mesh') or {}
    hostfile=path.with_name('host.json'); host=json.loads(hostfile.read_text()) if hostfile.exists() else {}
    row=dict(passed=rec['passed'],reason=rec.get('reason'),parent_wall_s=host.get('wall'),solve_wall_s=rec['wall'],peak_mib=max(host.get('peak_mib',0),rec['peak_mib']),degree=md.get('polynomial_degree'),panels=md.get('panel_count'),strategy=adapt.get('strategy'),steps=adapt.get('steps',[]))
    if rec['passed'] and path.parent.name!='multi':
        with np.load(path.with_name('fields.npz')) as fields:
            assert np.array_equal(fields['angles'],np.arange(0,360,2))
            row['error']={k:float(max(abs(fields[k]-v))/max(abs(v))) for k,v in truth.items() if k in fields}
    rows[path.parent.name]=row
groups={}
for mode in ['shipping','shipping-off','research']:
    items=[rows[f'{mode}-{k}'] for k in range(3)]
    groups[mode]=dict(wall=[r['parent_wall_s'] for r in items],peak=[r['peak_mib'] for r in items],median_wall=median(r['parent_wall_s'] for r in items),median_peak=median(r['peak_mib'] for r in items),TE=items[0]['error']['TE'],TM=items[0]['error']['TM'])
out=dict(repetitions=groups,reference_difference=drift,rows=rows); print(json.dumps(out,indent=2))
