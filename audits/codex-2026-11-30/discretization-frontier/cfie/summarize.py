"""Recheck raw arrays and compare polygon, close-interaction, and timing evidence."""
from pathlib import Path
from statistics import median
import json,numpy as np
from reference.coated_reference import bare_fields
root=Path(__file__).resolve().parent
a=np.arange(0.,360.,2.)
def read(arr):
    with np.load(arr) as z:
        np.testing.assert_array_equal(z['angles_deg'],a)
        res=np.stack([z[pol] for pol in ('TE','TM')])
        assert res.shape==(2,180) and np.isfinite(res).all()
        return res
def err(x,y):
    return dict(zip(('TE','TM'),(np.max(abs(x-y),axis=1)/np.max(abs(y),axis=1)).tolist()))
out={'root_cases':{},'literal_ellipses':{},'smooth_ellipses':{},'withheld':{}}
for jf in sorted((root/'results').glob('*.json')):
    j=json.loads(jf.read_text())
    if j['ref']=='independent analytic series':
        g=j['geometry'];ref=bare_fields(j['freq_hz'],g['core_radius'],g['outer_radius'],complex(*j['eps']),j['mu'],a,g['center'])
        target=np.stack([ref[pol] for pol in ('TE','TM')])
    else: target=read(root/'reference'/(j['ref']+'.npz'))
    error=err(read(jf.with_suffix('.npz')),target)
    np.testing.assert_allclose(list(error.values()),[j['error_peak'][p] for p in ('TE','TM')],rtol=1e-6,atol=2e-14)
    out['root_cases'][jf.stem]=error
d=root/'asymmetric';smooth=read(d/'smooth-128-1.npz')
for file in d.glob('literal-*.npz'):
    facets=file.stem.split('-')[1]
    out['literal_ellipses'][file.stem]=err(read(file),read(d/f'ship-{facets}-3-sub2.npz'))
for f in d.glob('smooth-*.npz'):out['smooth_ellipses'][f.stem]=err(read(f),smooth)
for k in (48,96,192,384):
    out['smooth_ellipses'][f'ship-{k}']=err(read(d/f'ship-{k}-3.npz'),smooth)
for k in (192,384):
    extrap=(4*read(d/f'ship-{k}-3.npz')-read(d/f'ship-{k//2}-3.npz'))/3
    out['smooth_ellipses'][f'extrap-{k}']=err(smooth,extrap)
for shape in ['notch','gap']:
    ref=read(root/'withheld'/f'{shape}-ghost-5-48.npz')
    for f in (root/'withheld').glob(f'{shape}*.npz'):
        out['withheld'][f.stem]=err(read(f),ref)
rows=json.loads((root/'timed/summary.json').read_text())
out['full_job_medians']={name:{
   's':median(x['process_start_to_exit_s'] for x in rows if x['name']==name),
   'rss_mib':median(x['peak_mib'] for x in rows if x['name']==name)}
   for name in sorted({r['name'] for r in rows})}
rows=json.loads((root/'paired/summary.json').read_text())
out['paired_medians']={case:{
   's':median(r['sequential_worker_wall_s'] for r in rows if r['case']==case),
   'max_worker_rss_mib':median(r['peak_worker_mib'] for r in rows if r['case']==case),
   'change':next(r['two_grid_change'] for r in rows if r['case']==case)}
   for case in sorted({r['case'] for r in rows})}
for shape in ['root','notch','gap']:
   for r in [r for r in rows if r['case']==shape]:
       d=root/'paired'/f"{shape}-{r['run']}"
       g=err(read(next((d/'0').glob('*.npz'))),read(next((d/'1').glob('*.npz'))))
       np.testing.assert_allclose([r['two_grid_change'][p] for p in ('TE','TM')],list(g.values()),atol=1e-14)
rows=json.loads((root/'matched/results.json').read_text())
out['matched_tree']={}
for case in ('root','notch','gap'):
    out['matched_tree'][case]={}
    for method in ('stock','pair'):
        observations=[r for r in rows if r['case']==case and r['method']==method]
        out['matched_tree'][case][method]={
            'n':len(observations),'median_wall_s':median(r['total_s'] for r in observations),
            'range_s':[f(r['total_s'] for r in observations) for f in (min,max)],
            'median_tree_rss_mib':median(r['sum_rss_mib'] for r in observations)}
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['full_job_medians','paired_medians']},indent=2))
