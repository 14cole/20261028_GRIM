from assess import concat
from pathlib import Path
import numpy as np, csv
from collections import defaultdict
from itertools import groupby
keys,D=concat(['singles','body','upper','thin','high'])
def summary(tags):
 opts=[(keys[:,j]==v) if isinstance(v,str) else np.isin(keys[:,j],v) for j,v in tags.items()]
 u=np.logical_and.reduce(opts)
 a=keys[u]
 d=D[u];r,p,e,c,dr,dp,*_=d.transpose(2,0,1)
 def inside(g):
  use=(c!=2)&(r>=r.max(axis=1,keepdims=True)-g)
  fail=use&(c==-1);raw=use&(abs(e)>3)
  x=np.where(fail,abs(e),-1)
  if not fail.any():x=np.where(use,abs(e),-1)
  j,z=np.unravel_index(x.argmax(),x.shape)
  worst=' '.join(a[j])+' '+str(z)+' '+str(round(e[j,z],4))+' '+str(round(r[j,z],4))
  return [use.sum(),(use&(c==1)).sum(),fail.sum(),(use&(c==0)).sum(),raw.sum(),round(abs(e[use]).max(),5),worst]
 return [inside(x) for x in [20,999,10,30]]
with open('results/common.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['band','method','inlet','exhaust','gate','looks','pass','miss','unresolved','raw_over3','max_abs_db','worst_supported_miss_or_max'])
 for band in [['150','300','450'],['750'],['1500']]:
  for met in (['single'] if len(band)>1 else [])+['transfer','matched','side','aft']:
   for pin,ex in [(['near','forward'],['straight','taper']),('forward',['straight','taper']),('near',['straight','taper']),(['near','forward'],'taper'),(['near','forward'],'straight')]:
    stats=summary({0:'main',1:met,2:['straight','swept','delta','wing'],3:pin,4:ex,5:band})
    for gate,row in zip([20,999,10,30],stats):
     w.writerow(['-'.join([band[0],band[-1]]) if len(band)>1 else band[0],met,pin if isinstance(pin,str) else 'both',ex if isinstance(ex,str) else 'both',gate,*row])
for fam in ('main','thin'):
 for pol in ['VV','HH','VH']:
  print(fam,pol,summary({0:fam,1:'single',5:['150','300','450'],7:pol})[0])
print('trace shape',D.shape)
