"""Normalize a previous release or an independent fresh rerun to a small array-only bundle."""
from pathlib import Path
import numpy as np,sys
def grab(src):
 data={}
 for key in ('four','cup','fore','aft','combined'):
  for f,res in [(1,3 if key in ('four','cup') else 2),(3,4 if key in ('four','cup') else 3)]:
   if key=='combined' and f==3:continue
   for n in range(1 if f==1 else 2,res+1):
    name='ref_%s_%d_%d'%(key,f,n)
    where=src/(name+'.npy')
    if not where.exists():where=src/'raw'/(name+'.npy')
    data[name]=np.load(where)
   for m in ('all','hyb'):
    name='po_%s_%d_1_%s'%(key,f,m)
    if (src/(name+'.grim')).exists():
     data[name]=np.load(src/(name+'.grim'))['rcs_complex'][:,:,0]
    else:data[name]=np.load(src/'raw/po_fields.npz')[name]
 np.savez('prior.npz',**data)
if __name__=='__main__':grab(Path(sys.argv[1]))
