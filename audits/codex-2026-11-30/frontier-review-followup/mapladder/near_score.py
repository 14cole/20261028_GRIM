"""Extract every angular order's physical discrepancy, including refused fields."""
from pathlib import Path
import argparse,json
import numpy as np
from candidate import POL
p=argparse.ArgumentParser();p.add_argument('claude',type=Path);args=p.parse_args()
h=Path(__file__).resolve().parent
assert len(list((h/'results').glob('*/tree.json')))==14
rdir=args.claude/'audits/claude-2026-11-30/frontier-review/results/t2'
with np.load(rdir/'mono_near_5_12_16.npz') as r, np.load(h/'native/near_5_h10_d10/fields.npz') as gr:
    ref={p:r[p] for p in POL}; native={p:gr[p] for p in POL}
def error(f,b):return {p:float(np.max(abs(f[p]-b[p]))/np.max(abs(b[p]))) for p in POL}
data={}
for path in sorted((h/'near-extension').glob('*.npz')):
    with np.load(path) as f:
        data[path.stem]=dict(versus_mono=error(f,ref),versus_native=error(f,native))
x=h/'results/near_5_0.0001'
with np.load(x/'fields.npz') as d:
    rec=json.loads((x/'candidate.json').read_text())
    last=rec['gates'][-1];f={p:d[f'i{last["local_level"]}_L{last["L"]}_{p}'] for p in POL}
    data['refused_final_L40']=dict(versus_mono=error(f,ref),versus_native=error(f,native))
(h/'near-extension/scores.json').write_text(json.dumps(data,indent=2)+'\n')
for tag in ['q9-L16','q9-L40','q9-L56','q9-L80','refused_final_L40']:
    print(tag,data[tag])
