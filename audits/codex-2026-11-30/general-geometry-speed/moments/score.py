"""Score the complete alternating jobs from stored complex .grim outputs."""
import json
from pathlib import Path
from statistics import median
import numpy as np

root=Path(__file__).resolve().parent
out={}
for case in ('held','dielectric','diel15','poly','cambered'):
    files=sorted((root/'results').glob(f'{case}-*.host.json'))
    if len(files)!=8:
        print(case, 'pending', len(files))
        continue
    rows={};ref=None;meta0=None
    for host_file in files:
        host=json.loads(host_file.read_text())
        assert host['returncode']==0,(host_file,host)
        prefix=host_file.name.removesuffix('.host.json')
        rec=json.loads((host_file.parent/(prefix+'.json')).read_text())
        with np.load(host_file.parent/(prefix+'.grim')) as data:
            assert data['polarizations'].tolist()==['VV','HH']
            grid=data['azimuths'].ravel()
            np.testing.assert_array_equal(grid,np.arange(rec['angles'])*360/rec['angles'])
            arr=data['rcs_complex'][:,0,0,:]
            assert np.isfinite(arr).all() and arr.shape==(rec['angles'],2)
        meta=rec['solve_meta']
        key={k:meta[k] for k in ('panel_count','polynomial_degree','linear_backend','dense_largest_system','mesh_convergence_certified')}
        assert meta['quality_gate']['passed'] and (meta['mesh_convergence_certified'] or rec['policy']=='fixed')
        if ref is None:ref=arr;meta0=key
        assert key==meta0
        errs=(np.max(abs(ref-arr),axis=0)/np.max(abs(ref),axis=0)).tolist()
        assert max(errs)<1e-9
        rows.setdefault(rec['engine'],[]).append(dict(seconds=host['wall'],solve_s=rec['solve_s'],
            integral_s=sum(rec['moment_s'].values()),rss_mib=rec['rss_mib'],error_te_tm=errs))
    summary={}
    for method,vals in rows.items():
        summary[method]={k:median([v[k] for v in vals]) for k in ('seconds','solve_s','integral_s','rss_mib')}
        summary[method].update(wall_range=[min(v['seconds'] for v in vals),max(v['seconds'] for v in vals)],
                               worst_field_difference=max(max(v['error_te_tm']) for v in vals))
    out[case]=dict(settings=meta0,summary=summary,rows=rows)
    print(case,summary)
(root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
