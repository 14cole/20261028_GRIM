from metrics import *
def test():
 with open('agreement.csv','w') as out,open('agreement_summary.csv','w') as tab:
  w=csv.writer(out);s=csv.writer(tab)
  w.writerow('A B GHz az el pol A_ref B_ref depth_A depth_B ref_change PO_change hybrid_change residual stable methods_agree_0p5 same_sign_above3 PO_error hybrid_error PO_A PO_B hybrid_A hybrid_B'.split())
  s.writerow('A B GHz stable n_close close_both_errors_over3 n_both_same_sign_gt3 both_opposite_to_ref_gt3 both_below_1_ref_above_3'.split())
  for a,b,f,n in [('four','cup',1,3),('four','cup',3,4),('four','cup',5,4),('fore','aft',1,2),('fore','aft',3,3),('four','fore',1,2),('four','fore',3,3)]:
   if ref(a,f,n) is None or ref(b,f,n) is None:continue
   H,J=[db(ref(k,f,n)) for k in (a,b)]
   C,D=[db(ref(k,f,n-1)) for k in (a,b)]
   r=J-H;u=np.maximum.reduce([abs(H-C),abs(J-D),abs(r-D+C)])
   pa,pb,ha,hb=[db(po(q,f,m)) for m in ('all','hyb') for q in (a,b)]
   x,y=pb-pa,hb-ha
   v=u<=.5;close=abs(x-y)<=.5
   direction=(abs(x)>3)&(abs(y)>3)&(x*y>0)
   for i,j,p in np.ndindex(r.shape):
    t=i,j,p
    w.writerow([a,b,f,A[i],E[j],['VV','HH','VH'][p],H[t],J[t],H.max()-H[t],J.max()-J[t],r[t],x[t],y[t],u[t],int(v[t]),int(close[t]),int(direction[t]),x[t]-r[t],y[t]-r[t],pa[t],pb[t],ha[t],hb[t]])
   v[...,2]=False
   s.writerow([a,b,f,v.sum(),(close&v).sum(),(close&v&(abs(x-r)>3)&(abs(y-r)>3)).sum(),(direction&v).sum(),(direction&v&(x*r<0)&(abs(r)>3)).sum(),(v&(abs(r)>3)&(abs(x)<1)&(abs(y)<1)).sum()])
if __name__=='__main__':test()
