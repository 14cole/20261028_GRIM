"""Score the fixed 6,6 scan; require a separate higher reference before validating any case."""
import numpy as np,json
from pathlib import Path
h=Path(__file__).resolve().parent
rows=[]
for d in sorted((h/'offset').iterdir()):
 if not (d/'n.npz').exists() or not (d/'ref.npz').exists():continue
 n=np.load(d/'n.npz');r=np.load(d/'ref.npz')
 def diff(a,b,den):return {s:float(max(abs(a[s]-b[s]))/max(abs(den[s]))) for s in ('TE','TM')}
 for f in d.glob('g-*.npz'):
  g=np.load(f);ge=diff(g,r,r);ne=diff(n,r,r);delta=max(*diff(g,n,n).values(),*diff(g,n,g).values());high=min(max(ge.values()),max(ne.values()))
  rows.append(dict(case=d.name,g=f.stem,g_error=ge,n_error=ne,delta=delta,upper=high,ratio=high/delta))
(h/'offset_scores.json').write_text(json.dumps(rows,indent=1)+'\n')
for x in sorted(rows,key=lambda x:-x['ratio'])[:10]:print(x['case'],x['g'],x['g_error']['TE'],x['n_error']['TE'],x['delta'],x['ratio'])
