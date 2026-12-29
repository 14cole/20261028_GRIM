"""Recheck the 5 GHz tail contrast against the combined-field solutions."""
from metrics import *
def checks(nfine):
 z={}
 for kind in ['four','cup']:
  for n in [nfine-1,nfine]:
   z[kind,n]=load(f'{kind}_5_{n}_both.npz')
  assert np.max(abs(z[kind,nfine][-1,:,:,:3]-ref(kind,5,nfine)))<1e-10
 stem='five_alt' if nfine==4 else 'five_alt_coarse'
 with open(stem+'.csv','w') as h,open(stem+'_summary.csv','w') as f:
  w=csv.writer(h);s=csv.writer(f)
  w.writerow('target az el pol A_dBsm B_dBsm A_depth B_depth EFIE CFIE PO hybrid EFIE_change CFIE_change disagreement max_residual stable PO_error hybrid_error'.split())
  s.writerow('target mode kept_co misses strong_changes wrong_sign max_abs_error'.split())
  def delta(args):return args[-1]-args[0] if len(args)>1 else args[0]
  def arrays(q):
   y=[q]
   if len(q)>1:y.append([delta(q)])
   return np.array(sum(y,[]))
  for group in [['four'],['cup'],['four','cup']]:
   target='_to_'.join(group)
   c,c0=[arrays([db(z[k,j][1,:,:,:3]) for k in group]) for j in [nfine,nfine-1]]
   e,e0=[arrays([db(ref(k,5,j)) for k in group]) for j in [4,3]]
   p,b=[delta([db(po(k,5,m)) for k in group]) for m in ['all','hyb']]
   u,v,d=[np.max(abs(x-y),axis=0) for x,y in [(e,e0),(c,c0),(e,c)]]
   r=np.maximum.reduce([u,v,d])
   good=r<=.5
   for i,j,h0 in np.ndindex(p.shape):
    t=i,j,h0
    w.writerow([target,A[i],E[j],['VV','HH','VH'][h0],c[0][t],c[1][t] if len(group)>1 else '',c[0].max()-c[0][t],c[1].max()-c[1][t] if len(group)>1 else '',e[-1][t],c[-1][t],p[t],b[t],u[t],v[t],d[t],r[t],int(good[t]),p[t]-c[-1][t],b[t]-c[-1][t]])
   good[...,2]=False
   for mode,y in [('PO',p),('hybrid',b)]:
    q=c[-1][good];x=y[good];err=abs(x-q)
    s.writerow([target,mode,len(q),np.sum(err>3),np.sum(abs(q)>3) if len(group)>1 else '',np.sum((q*x<0)&(abs(q)>3)) if len(group)>1 else '',max(err,default='')])
if __name__=='__main__':checks(3);checks(4)
