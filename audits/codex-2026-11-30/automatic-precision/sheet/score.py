"""Verify all published sheet fields on three independently resolved reference meshes."""
from pathlib import Path
import json,numpy as np
root=Path(__file__).resolve().parent
rows=[]
for f in sorted((root/'results').glob('*.host.json')):
    token=f.name.removesuffix('.host.json');host=json.loads(f.read_text()); dpath=f.with_name(token+'.json');d=json.loads(dpath.read_text()) if dpath.exists() else {};m=d.get('metadata',{});g=m.get('mesh_convergence') or {}
    row=dict(job=token,target=d.get('target'),status=d.get('status','timeout' if host['timeout'] else 'failed'),reason=d.get('error'),change=g.get('complex_max_normalized'),estimate=g.get('estimated_published_complex_max_normalized'),degree=m.get('polynomial_degree'),panels=m.get('panel_count'),wall=host['wall'],peak_mib=max(host['sampled_peak_mib'],d.get('peak_mib',0)))
    if row['status']=='returned':
        assert m['mesh_convergence_certified']
        with np.load(f.with_name(token+'.npz')) as z,np.load(root/'references/n1024_p3.npz') as r:
            for p in ['TE','TM']:
                assert np.array_equal(r['angles'],z['angles']) and len(r[p])==180
                peak=max(abs(r[p])); row[p]=float(max(abs(z[p]-r[p]))/peak)
                shifts=[]
                for name in ['n512_p3','n1024_p2']:
                    with np.load(root/f'references/{name}.npz') as q:shifts.append(float(max(abs(q[p]-r[p]))/peak))
                row[p+'_drift']=max(shifts)
            row['outside_after_drift']=max(row[p]-row[p+'_drift'] for p in ['TE','TM'])>row['target']
    rows.append(row)
print(json.dumps(rows,indent=2))
