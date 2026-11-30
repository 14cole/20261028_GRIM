"""Score every attempted job against both independent P3 meshes."""
import json
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
rows=[]
for directory in ['runs','density']:
 for f in sorted((root/directory).glob('*.host.json')):
    stem=f.name.removesuffix('.host.json'); host=json.loads(f.read_text())
    case=root/directory/(stem+'.json'); zpath=case.with_suffix('.npz')
    d=json.loads(case.read_text()) if case.exists() else {}; freq=int(stem.split('-')[0]); policy=stem.split('-')[2]
    md=d.get('metadata',{}); g=md.get('mesh_convergence') or {}; am=md.get('adaptive_mesh') or {}
    target=d.get('target'); target=0.05 if target=='standard' else (float(target) if target else None)
    rec=dict(suite=directory,job=stem,status=d.get('status','timeout' if host['timed_out'] else 'failed'),reason=d.get('error'),seconds=host['parent_wall'],peak_mib=max(host['sampled_peak_mib'],d.get('peak_mib',0)),degree=md.get('polynomial_degree'),panels=md.get('panel_count'),hp=am.get('used'),change=g.get('complex_max_normalized'),estimate=g.get('estimated_published_complex_max_normalized'),passed=md.get('mesh_convergence_certified'),target=target,fine_factor=(d.get('policy') or {}).get('fine_factor'))
    if zpath.exists():
        with np.load(zpath) as z,np.load(root/f'references/{freq}-fine.npz') as b,np.load(root/f'references/{freq}-coarse.npz') as c:
            assert np.array_equal(z['angles'],b['angles']) and np.array_equal(b['angles'],c['angles'])
            for p in ['TE','TM']:
                scale=np.max(np.abs(b[p])); rec[p]=float(np.max(abs(z[p]-b[p]))/scale);rec[p+'_drift']=float(np.max(abs(c[p]-b[p]))/scale)
            rec['outside_after_drift']=max(rec[p]-rec[p+'_drift'] for p in ['TE','TM']) > target
    rows.append(rec)
print(json.dumps(rows,indent=2))
