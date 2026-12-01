"""Run all PPW and exact-collinear controls in fresh shipping processes."""
from pathlib import Path
import subprocess,sys,os,time,json
import numpy as np
root=Path(__file__).resolve().parent
if __name__=='__main__':
 src=Path(os.environ['REBUTTAL']).resolve();sys.path.insert(0,str(src));import bodies,multi
 spec=json.loads((root/'inputs/sweep.json').read_text())
 rows=[]
 original,m=bodies.oblique()
 for primary in ('star','plus1'):
  f=next(f for n,f,g in spec if n==primary)
  for kind in ['ppw'+str(x) for x in (16,18,19,21,22,24)]+['outer','core','both']:
   chain=[];ppw=int(kind[3:]) if kind.startswith('ppw') else 20
   for i,(line,l,r) in enumerate(original):
    pts=[np.asarray(v) for v in line]
    if ((i==0 and kind in ('outer','both')) or (i==1 and kind in ('core','both'))):
     # In the CCW source, the outer 18mm face is R -> T; the core top is C2 -> C3.
     j=3 if i==0 else 2
     pts.insert(j+1,(pts[j]+pts[j+1])/2)
    chain.append((pts,l,r))
   tag=primary+'_'+kind; fn='var-'+kind
   (root/'inputs'/(fn+'.geo')).write_text(multi.geo(chain,m,density=ppw))
   rows.append([tag,f,fn])
 (root/'inputs/variants.json').write_text(json.dumps(rows,indent=2)+'\n')
 for n,f,fn in rows:
  out=root/'results'/f'{n}-auto'
  if out.with_suffix('.json').exists():continue
  tic=time.perf_counter()
  with out.with_suffix('.log').open('w') as log:
   code=subprocess.call([sys.executable,str(root/'native.py'),n,'auto'],stdout=log,stderr=log)
  out.with_suffix('.host.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-tic,exit=code))+'\n')
  if code:raise RuntimeError(n)
