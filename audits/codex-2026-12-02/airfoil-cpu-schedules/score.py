"""Compare all complex fields locally. Write numeric errors and timing summaries only."""
import json
from pathlib import Path
import sys

import numpy as np


def load(directory):
    with np.load(directory/'result.grim',allow_pickle=False) as archive:
        fields=archive['rcs_complex']
        assert np.iscomplexobj(fields) and np.isfinite(fields).all()
        assert str(archive['storage_domain'])=='raw_field' and archive['raw_complex_amplitude_preserved']
        assert fields.shape == (181,1,2,2)
        assert np.array_equal(archive['azimuths'],np.arange(-90.,91.))
        assert np.array_equal(archive['frequencies'],[9.,10.])
        labels=archive['polarizations'].tolist()
        meta=json.loads(str(archive['solver_metadata_json']))['metadata']
    diagnoses={}
    for r in meta['frequency_metadata']:
        m=r['metadata']
        assert m['mesh_convergence_certified'] and m['quality_gate']['passed']
        diagnoses[str(r['frequency_ghz'])]=[m['linear_backend'],m['panel_count'],m['polynomial_degree'],m['published_mesh']]
    return fields,labels,diagnoses


root=Path(sys.argv[1])
reference,pols,meshes=load(root/'A1')
out={}
for run in sorted(p for p in root.iterdir() if (p/'run.json').is_file()):
    field,labels,diag=load(run)
    assert labels==pols and diag==meshes
    rec=json.loads((run/'run.json').read_text())
    events=[json.loads(s) for s in (run/'events.jsonl').read_text().splitlines()]
    grants={str(e['frequency']):e['cpus'] for e in events if e['kind']=='worker_start'}
    assert grants=={'serial':{},'equal':{'9.0':1,'10.0':1},'split':{'9.0':1,'10.0':2}}[rec['arm']]
    assert len(rec['publications'])==2
    budget,=[e for e in events if e['kind']=='budget']
    assert (budget['cpus'],budget['blas_cores'])==(3,3)
    execution=rec['execution']
    assert execution['computed_frequencies']==2 and execution['reused_frequencies']==0
    if rec['arm']!='serial':
        assert execution['maximum_active_workers']==2 and execution['cpu_budget']==3
        assert execution['units_lost_to_worker_failure']==0 and execution.get('units_deferred_for_scratch',0)==0
    err=np.max(abs(field-reference),axis=(0,1))/np.max(abs(reference),axis=(0,1))
    rec.update(relative_errors=err.tolist(),worst=float(np.max(err)),
               channel_axis=labels,frequency_axis_ghz=[9,10],mesh=diag,
               raw_complex_sample_count=field.size,worker_cpus=grants)
    out[run.name]=rec
dest=Path(sys.argv[2]);dest.parent.mkdir(exist_ok=True,parents=True)
dest.write_text(json.dumps(out,indent=2)+'\n')
for k,r in out.items():
    print(k,r['arm'],round(r['wall_seconds'],2), round(r['peak_tree_rss_gib'],3),r['worst'])
assert all(r['worst']<=1e-8 for r in out.values())
