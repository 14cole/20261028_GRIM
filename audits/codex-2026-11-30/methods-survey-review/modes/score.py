"""Re-score every candidate against its same-frequency finest shipping reference."""
from pathlib import Path
import json
from itertools import combinations
import numpy as np

root=Path(__file__).resolve().parent/'results'
def read(f):
    with np.load(f) as v:return {p:v[p] for p in ('TE','TM')}
def relative(candidate,reference):
    return {p:float(np.max(abs(candidate[p]-reference[p]))/np.max(abs(reference[p]))) for p in ('TE','TM')}
data={f.stem:(json.loads(f.with_suffix('.json').read_text()),read(f)) for f in sorted(root.glob('*.npz'))}
records={}
pair_changes={}
for prefix in ('u','square'):
    local={n:p for n,p in data.items() if n.startswith(prefix+'-')}
    for hz in sorted({p[0]['ghz'] for p in local.values()}):
        matches={n:p for n,p in local.items() if np.isclose(p[0]['ghz'],hz,rtol=2e-13,atol=0)}
        refs=sorted(((p[0]['unknowns'],n) for n,p in matches.items() if '-ref-' in n))
        if not refs: continue
        ref=refs[-1][1]
        for n,(info,f) in matches.items():
            records[n]=dict(reference=ref,error=relative(f,matches[ref][1]),n=info.get('n',info.get('unknowns')))
        cand=[(p[0]['n'],n) for n,p in matches.items() if '-candidate-' in n and '-none-' in n]
        for (_,coarse),(_,fine) in combinations(sorted(cand),2):
            change=relative(matches[coarse][1],matches[fine][1]);err=records[fine]['error']
            pair_changes[coarse+' -> '+fine]=dict(change=change,ratio={p:err[p]/max(change[p],1e-300) for p in err})
out=dict(scored=records,pairs=pair_changes)
(root/'scores.json').write_text(json.dumps(out,indent=2)+'\n')
for n,v in records.items():print(n,v['error'])
for n,v in pair_changes.items():print(n,v)
