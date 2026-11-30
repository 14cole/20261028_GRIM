"""Re-score each published native field vs reference for its own frequency and polarization."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
claude=root.parent/'claude-review'/'upstream/results'
from itertools import combinations
rows=[];up=json.loads((claude/'twin_check.json').read_text())
for f in sorted((root/'results').glob('*.host.json')):
    tag=f.name.removesuffix('.host.json');host=json.loads(f.read_text()); rec=json.loads((f.parent/(tag+'.json')).read_text());assert host['exit']==0 and not host['timed_out'];md=rec.get('solver',{}); g=md.get('mesh_convergence',{});row=dict(job=tag,status=rec['status'],wall=host['wall_seconds'],rss=max(host['sampled_peak_mib'],rec['peak_mib']),generation=rec['geometry_seconds'],degree=md.get('polynomial_degree'),panels=md.get('panel_count'),mesh_change=g.get('complex_max_normalized'),reason=rec.get('reason'))
    if rec['status']=='published':
        freq=rec['ghz'];fn=f'{freq:g}'; pols=['TE','TM']
        with np.load(f.parent/(tag+'.npz')) as z:
            a=z['angles'];assert len(a)==180 and np.array_equal(a,np.arange(0,360,2)); v={p:z[p] for p in pols}
        refs=[]
        if freq in (4.,4.4):
            for name in ['nys','gal','nys_previous','gal_previous']:
                with np.load(root/'references'/f'{fn}_{name}.npz') as z:
                    assert np.array_equal(a,z['angles']); refs.append({p:z[p] for p in pols})
            u={p:float(max(np.max(abs(aa[p]-bb[p])) for aa,bb in combinations(refs,2))/np.max(abs(refs[0][p]))) for p in pols}; row['reference']='two-code polygon'
        else:
            with np.load(claude/'twin_fields.npz') as z:
                assert np.array_equal(a,z['angles_deg']);refs.append({p:z[f'ref_{fn}_{p}'] for p in pols})
            u=next(r['reference_uncertainty'] for r in up if r['ghz']==freq);row['reference']='Claude uniform Galerkin'
        for p in pols:
            row[p]=float(np.max(abs(v[p]-refs[0][p]))/np.max(abs(refs[0][p]))); row[p+'_ref_spread']=u[p]
    rows.append(row)
print(json.dumps(rows,indent=2))
