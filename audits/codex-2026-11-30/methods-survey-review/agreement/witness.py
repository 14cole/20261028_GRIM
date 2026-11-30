"""Standalone raw complex field verification for the fixed 1% false agreement, including machine-readable outcomes."""
import json
from pathlib import Path
import numpy as np
h=Path(__file__).resolve().parent
p=h/'results';k='twin-0.3-4'
gal=np.load(p/f'{k}-g-1-40.npz');ny=np.load(p/f'{k}-n-6-1.npz')
a=np.load(h/'prior'/k/'fields.npz');pols=('TE','TM')
refs={tag:{s:a[tag+'_'+s] for s in pols} for tag in ('R','Rgal','Rny','Rny_coarse')};ref=refs['R']
for arr in [gal,ny,a]:assert np.array_equal(arr['angles'],np.arange(0.,360.,2.))
def diff(v,w,d):return {s:float(max(abs(v[s]-w[s]))/max(abs(d[s]))) for s in pols}
rec={'g_error':diff(gal,ref,ref),'n_error':diff(ny,ref,ref),'pair_normalized_by_ghost':diff(gal,ny,gal),'pair_normalized_by_nystrom':diff(gal,ny,ny),'reference_spreads':{k:diff(v,ref,ref) for k,v in refs.items()},'automatic':{}}
for f in sorted(p.glob(k+'-s-*.json')):
 j=json.loads(f.read_text());rec['automatic'][f.stem]={'returned_field':j['ok'],'reason':j.get('reason'), 'limits':j['policy']}
for k in ('g_error','n_error'):assert rec[k]['TE']>.06
for k in ('pair_normalized_by_ghost','pair_normalized_by_nystrom'):assert max(rec[k].values())<.005
assert max(max(s.values()) for s in rec['reference_spreads'].values())<8e-6
(h/'witness.json').write_text(json.dumps(rec,indent=2)+'\n')
print(json.dumps(rec,indent=2))
