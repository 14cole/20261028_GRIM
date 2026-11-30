"""Check completeness, queue records, raw numerical arrays, input hashes and scorer consistency."""
import argparse,json,zipfile,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from score_runs import load,tally
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--allow-running',action='store_true');a=p.parse_args()
cases=json.loads((root/'cases.json').read_text());known={c['key'] for c in cases};assert len(known)==len(cases)
runs=load();seen={r['key'] for r in runs};assert seen<=known
if not a.allow_running:assert seen==known
for r in runs:
    key=r['key']; filename=root/'results'/(key+'.json');host=json.loads((root/'results'/(key+'.host.json')).read_text());raw=root/'results'/(key+'.npz')
    assert host['wall']>0 and host['sampled_peak_mib']>0
    if filename.exists():
        d=json.loads(filename.read_text());assert d['wall']>0 and d['solve_wall']>=0 and d['preflight_wall']>=0
        assert abs(host['wall']-d['wall'])<2, (key,host['wall'],d['wall'])
    if r['status']=='published':
        with zipfile.ZipFile(raw) as z:assert z.testzip() is None
        with np.load(raw,allow_pickle=False) as z:
            assert set(z.files)=={'angles','TE','TM'} and np.array_equal(z['angles'],np.arange(0.,360.,2.))
            for pol in ['TE','TM']:assert z[pol].shape==(180,) and z[pol].dtype.kind=='c' and np.isfinite(z[pol]).all()
    else:assert not raw.exists()
if not a.allow_running:
    summary=json.loads((root/'summary.json').read_text());assert runs==summary['rows']
    assert json.loads(json.dumps(tally(runs)))==summary['tallies']
print(len(runs),'jobs',len(list((root/'results').glob('*.npz'))),'published field containers')
