"""Rescore two complex channels without a phase fit. A pair passes only if both pass."""
from pathlib import Path
import json
import numpy as np
from suite_cases import cases
p=Path(__file__).resolve().parent;rows=[];modes=('TE','TM')
for kind,g,f in cases+[('narrow',.06,15.)]:
 key=f'{kind}-{g:g}-{f:g}'
 prior=p/'prior'/key
 if not (prior/'fields.npz').exists(): continue
 base=np.load(prior/'fields.npz'); ref={s:base['R_'+s] for s in modes}
 def split(d,tag): return {s:d[tag+'_'+s] for s in modes}
 def diff(a,b,den):return {s:float(np.max(abs(a[s]-b[s]))/np.max(abs(den[s]))) for s in modes}
 uncertainty={s:max(diff(split(base,t),ref,ref)[s] for t in ('Rgal','Rny','Rny_coarse')) for s in modes}
 gov={t[:-3]:split(base,t[:-3]) for t in base.files if t.startswith('G-') and t.endswith('_TE')}
 for suf in ('g','s'):
  for fn in sorted((p/'results').glob(key+'-'+suf+'-*.npz')):
   gov[fn.stem[len(key)+1:]]=np.load(fn)
 for fn in sorted((p/'results').glob(key+'-n-*.npz')):
  n=np.load(fn);ne=diff(n,ref,ref)
  for tag,gal in gov.items():
   ge=diff(gal,ref,ref);d1=diff(n,gal,n);d2=diff(n,gal,gal)
   agree=max([*d1.values(),*d2.values()])
   # Demand both individual peaks independently exceed target after subtracting the largest observed cross/refinement spread.
   high=min(max(e[s]-uncertainty[s] for s in modes) for e in [ne,ge])
   rows.append(dict(case=key,n=fn.stem[len(key)+1:],g=tag,g_error=ge,n_error=ne,pair_on_g=d2,pair_on_n=d1,agree=agree,conservative_upper_target=high,uncertainty=uncertainty,targets=[x for x in [.01,.001,.0001] if agree<x<high]))
(p/'scored.json').write_text(json.dumps(rows,indent=1)+'\n')
wins=[r for r in rows if r['targets']]
for r in sorted(wins,key=lambda r: (r['n']!='n-6-6', -r['conservative_upper_target']/r['agree']))[:22]: print(r['case'],r['g'],r['n'],r['targets'],'d',r['agree'],'N',r['n_error'],'G',r['g_error'])
if not wins:
 print('No exact target. Closest intervals:')
 for r in sorted(rows,key=lambda x:-x['conservative_upper_target']/x['agree'])[:8]: print(r['case'],r['g'],r['n'],r['agree'],r['conservative_upper_target'])
print('tested',len(rows))
