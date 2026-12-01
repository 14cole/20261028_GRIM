"""Compare fresh job fields to release, higher-order references and native gates."""
from pathlib import Path
import json
import numpy as np
p=Path(__file__).resolve().parent;r=p/'results';prev=p.parent/'claude/audits/claude-2026-12-01/sparse-assembly/results'
def fields(path):
    with np.load(path) as z:
        if 'angles' in z:np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
        out=[z[k] for k in ('TE','TM')]
    assert all(x.shape==(180,) and x.dtype.kind=='c' and np.isfinite(x).all() for x in out)
    return out
def compare(a,b):return [float(max(abs(x-y))/max(abs(y))) for x,y in zip(a,b)]
out={'mixed':{},'foil':{},'exhaustive':{}}
for f in sorted(r.glob('*.tree.json')):
    tag=f.name.removesuffix('.tree.json')
    row=json.loads((r/(tag+'.json')).read_text());cost=json.loads(f.read_text());m=row.get('metadata',{})
    rec=dict(wall=cost['wall_s'],mib=cost['tree_peak_mib'],cpu=row.get('process_cpu_s'),tol=row['tol'],gate=row['gate'],published=row['published'],backend=m.get('linear_backend'),unknowns=m.get('dense_largest_system'),quality=m.get('quality_gate',{}).get('passed'),max_residual=m.get('residual_norm_max'),operators=[dict(tol=z['tol'],s=z['seconds'],entries=z['stats'][0]['entries'],sampled_error=max([j['scaled'] or 0 for j in z['stats']]+[j['physical'] or 0 for j in z['stats']])) for z in row['assembly']])
    foil=tag.startswith('foil-');out['foil' if foil else 'mixed'][tag]=rec
    if not row['published']:
        rec['failure']=row.get('error');continue
    F=fields(r/(tag+'.npz'))
    if foil:
        rec['vs_dense']=compare(F,fields(r/'foil-dense.npz'))
        rec['vs_stock']=compare(F,fields(r/'foil-base.npz'))
    else:
        rec['vs_stock']=compare(F,fields(r/'base1.npz'));rec['vs_original']=compare(F,fields(prev/'time_mixed24_shipping_1.npz'));rec['vs_ref_p3']=compare(F,fields(prev/'ref_p3_8.npz'));rec['vs_ref_nystrom']=compare(F,fields(prev/'ref_ny.npz'))
for f in sorted(r.glob('*audit*.json')):
    row=json.loads(f.read_text());key=f.stem;sums=np.load(f.with_suffix('.npz'))['row_error']
    np.testing.assert_allclose(sums.max(axis=2),row['aggregate'])
    out['exhaustive'][key]={k:row[k] for k in ('tol','gate','n','far_lists','entries','bad_release','bad_experimental','aggregate','gate_rejections','targets','build_s','verify_s')}
    for keyname in ('bad_release','bad_experimental'):
        out['exhaustive'][key][keyname]=int(row[keyname])
(p/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for case,rows in out.items():
 for name,z in rows.items():
    if case=='exhaustive':print(name,z['bad_release'],z['bad_experimental'],np.max(z['aggregate']))
    else:print(name,round(z['wall'],2),z['backend'],[j['entries'] for j in z['operators']],z.get('vs_stock'),z.get('failure',''))
