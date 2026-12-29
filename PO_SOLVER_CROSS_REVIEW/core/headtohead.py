"""Compute stage comparison at fixed sample count. Excludes disk and GUI."""
from cyclic import *
from start import m,radar_frame_basis
from score import db,ref,po
import csv
def work(kind,f,mode):
 ts=time.process_time()
 if mode=='C4_EFIE':
  n=1 if f==1 else 2
  F=cyclic(kind,n,f)
  check=ref(kind,f,n)
 else:
  n=1
  D,B=radar_frame_basis(A,E,90)
  u=m.MeshBody(m.MeshShape(m.to_axis_frame(model(kind,n))))
  x=u.fields(D,np.array([f]),workers=1)
  J=x[:,:,[0,2,2,1]].reshape(len(D),1,2,2)
  F=np.einsum("nai,nfab,nbj->nfij",B,J,B).reshape(len(A),len(E),4)[...,[0,3,1]]
  check=po(kind,f,'all')
 t=time.process_time()-ts
 fine=3 if f==1 else 4
 r=db(ref(kind,f,fine));last=db(ref(kind,f,fine-1))
 stable=(abs(r-last)<=.5)[...,:2]
 d=abs(db(F)-r)[...,:2]
 return kind,f,n,mode,t,abs(check-F).max(),stable.sum(),(d[stable]>3).sum(),d[stable].max(),(d>3).sum(),d.max()
with open('headtohead.csv','w') as f:
 w=csv.writer(f);w.writerow('model GHz n method cpu_s versus_saved_m stable_count over3_stable max_stable_dB over3_all max_all_dB'.split())
 for freq in [1,3]:
  for mode in ('PO','C4_EFIE','C4_EFIE','PO'):
   w.writerow(work('four',freq,mode));f.flush()
