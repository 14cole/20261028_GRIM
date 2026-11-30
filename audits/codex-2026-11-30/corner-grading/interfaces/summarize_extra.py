"""Verify alignment, compression and 15 GHz controls directly from raw arrays."""
import json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
def load(path):
    with np.load(path) as z:
        assert set(('TE','TM','angles'))<=set(z.files) and np.array_equal(z['angles'],np.arange(0,360,2))
        return {k:z[k] for k in ('TE','TM')}
def error(a,b):
    return {k:float(max(abs(a[k]-b[k]))/max(abs(b[k]))) for k in a}
def records(path):
    return sorted(path.glob('*.json'))
def summarize():
    data={'at_15GHz':[],'at_3GHz_dense_compressed':{},'condition_gate_diagnostic':[]}
    root=here/'results_15ghz'
    refs={name:load(root/f'gap-n{n}-r1.00-p{p}-dense-0.npz') for name,n,p in [('p3s112',112,3),('p3s80',80,3),('p2s80',80,2)]}
    for f in records(root):
        rec=json.loads(f.read_text())
        entry={k:rec[k] for k in ('count','ratio','order','passed','wall','rss')}
        if rec['passed']:
            fields=load(f.with_suffix('.npz'))
            assert rec['frequency_ghz']==15. and rec['metadata']['quality_gate']['passed']
            entry.update(n=rec['unknowns'],condition=rec['metadata']['condition_est_max'],errors={n:error(fields,b) for n,b in refs.items()})
        else:entry['error']=rec['error']
        data['at_15GHz'].append(entry)
    for case in ('thin','gap'):
        a=here/'results'/f'{case}-n40-r0.22-p3-dense-0.npz'
        b=here/'results'/f'{case}-n40-r0.22-p3-compressed-0.npz'
        if a.exists():
            data['at_3GHz_dense_compressed'][case]=error(load(a),load(b))
    for f in records(here/'failed_gate_diagnostic'):
        rec=json.loads(f.read_text())
        out=dict(route=rec['backend'],passed=rec['passed'],wall=rec['wall'],rss=rec['rss'])
        if 'metadata' in rec:
            ref=load(here/'results'/'junction-n80-r1.00-p3-dense-0.npz')
            out.update(reason=rec['metadata']['quality_gate'],n=rec['unknowns'],errors=error(load(f.with_suffix('.npz')),ref))
        else:out['error']=rec.get('error')
        data['condition_gate_diagnostic'].append(out)
    return data
if __name__=='__main__':print(json.dumps(summarize(),indent=2,allow_nan=False))
