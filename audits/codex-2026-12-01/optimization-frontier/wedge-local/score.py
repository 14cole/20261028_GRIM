"""Check stored fields, residual arrays, mesh geometry, solve notices, and gates."""
import json
import statistics
from pathlib import Path

import numpy as np

folder=Path(__file__).with_name('results')
base_record=json.loads((folder/'job-base-1.json').read_text())
with np.load(folder/'job-base-1.npz') as z:
    baseline=dict(z)
summary={}
for mode in ('base','trial'):
    wall=[];rss=[];counts=[]
    for rep in (1,2,3):
        record=json.loads((folder/f'job-{mode}-{rep}.json').read_text())
        for key in ('meshes','information','warnings','quality','mesh_certified'):
            assert record[key]==base_record[key],(mode,rep,key)
        assert record['quality'] and not record['mesh_certified']
        with np.load(folder/f'job-{mode}-{rep}.npz') as results:
            assert set(results.files)==set(baseline)
            for key,array in baseline.items():
                actual=results[key]
                assert array.dtype==actual.dtype and array.shape==actual.shape
                assert array.tobytes()==actual.tobytes(),(key,mode,rep)
        wall.append(record['wall_seconds'])
        rss.append(record['peak_mib'])
        counts.append(record['calls'])
    tones=len(baseline['frequencies'])
    assert counts==[10*(tones**2 if mode=='base' else tones)]*3
    summary[mode]=dict(seconds=wall,median_seconds=statistics.median(wall),rss_mib=rss,
                       median_rss_mib=statistics.median(rss),exponents=counts)
summary['wall_reduction_percent']=100*(1-summary['trial']['median_seconds']/summary['base']['median_seconds'])
summary['wall_ratio']=summary['base']['median_seconds']/summary['trial']['median_seconds']
summary.update(tones=len(baseline['frequencies']), angles=len(baseline['angles']),
               ncomplex=baseline['VV'].size+baseline['HH'].size,
               identical_arrays=sorted(baseline),same_mesh_every_tone=len(set(tuple(x) for x in base_record['meshes']))==1,
               panels=base_record['meshes'][0][0])
(folder/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
