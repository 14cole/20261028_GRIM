"""Verify whole-field and block comparisons from retained arrays and independently computed controls."""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--results',type=Path,default=Path(__file__).resolve().parent/'results');args=p.parse_args()
base=args.results;pols=('TE','TM')
def read(stem):
    with np.load(base/(stem+'.npz')) as f:
        a={p:f[p] for p in pols}
        assert all(z.shape==(180,) and np.isfinite(z).all() for z in a.values())
        if 'angles' in f:np.testing.assert_equal(f['angles'],np.arange(0.,360.,2.))
        return a
def diff(x,y):return {p:float(np.max(abs(x[p]-y[p]))/np.max(abs(y[p]))) for p in pols}
rows={};refs=['original-ref_held_3_g8','original-top_held_3']
for job in ('stock-8-12','compensated-8-12','compensated-5-8','applied-patch-5-8','local-5-8','local-8-12'):
    x=read(job);r=json.loads((base/(job+'.json')).read_text()); assert r['status']=='passed' and r['metadata']['quality_passed']
    rows[job]=dict(comparisons={ref:diff(x,read(ref)) for ref in refs},seconds=r['s'],rss_MiB=r['rss_MiB'],residual=r['metadata']['residual'])
assert all(np.array_equal(read('compensated-5-8')[p],read('applied-patch-5-8')[p]) for p in pols)
assert all(np.array_equal(read('stock-8-12')[p],read('compensated-8-12')[p]) for p in pols)
assert max(rows['compensated-5-8']['comparisons'][refs[1]].values())<1.1e-6
blocks=json.loads((base/'comp-blocks.json').read_text())
assert max(blocks['witness']['compensated']['physical_floor_ratio'])<1e-9
assert blocks['witness']['local']['physical_floor_ratio'][1]>1e-9
with np.load(base/'comp-blocks.npz') as f:
    assert all(np.array_equal(f[key+'-stock'],f[key+'-compensated']) for key in blocks if key!='witness')
for method in ['stock','compensated']:
    hard=json.loads((base/'hard-control.json').read_text())[method]
    assert hard['4.11e-07']['completed']
    assert not hard['4.11e-14']['completed'] and hard['4.11e-14']['normalized_K00']>.03
for f in ['verified-native','verified-fallback']:
    rec=json.loads((base/(f+'.json')).read_text())
    assert max(max(r['difference']) for r in rec['transforms'])<1e-9
(base.parent/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Native gate retained; exact finer shipping fields; independently integrated blocks and hard refusals verified.')
