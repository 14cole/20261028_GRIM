from score import *
with open('coarse_pairs.csv','w') as a,open('coarse_pairs_summary.csv','w') as b:
 w=csv.writer(a);s=csv.writer(b)
 w.writerow('A B GHz ref_n approx_n az el pol fine_A fine_B approx_A approx_B fine_delta approx_delta error fine_A_depth fine_B_depth max_refinement stable'.split())
 s.writerow('A B GHz ref_n approx_n stable_count misses3 reference_changes_gt3 wrong_sign_gt3 p90_abs max_abs'.split())
 for f,n,x,y in [(1,3,'plain','four'),(1,3,'four','cup'),(3,4,'four','straight'),(3,4,'four','cup')]:
  coarse,finer,fine=[[db(ref(k,f,i)) for k in [x,y]] for i in [n-2,n-1,n]]
  da,dbb,dc=[j-i for i,j in [coarse,finer,fine]]
  u=np.maximum.reduce([abs(dc-dbb),abs(finer[0]-fine[0]),abs(finer[1]-fine[1])])
  keep=(u<=.5);keep[...,2]=False
  change=abs(dc)>3
  err=abs(da-dc)
  s.writerow([x,y,f,n,n-2,keep.sum(),(err[keep]>3).sum(),(keep&change).sum(),(keep&change&(dc*da<0)).sum(),np.percentile(err[keep],90),err[keep].max()])
  for i,j,h in np.ndindex(dc.shape):
   t=i,j,h
   w.writerow([x,y,f,n,n-2,A[i],E[j],['VV','HH','VH'][h],*[v[t] for v in fine+coarse],dc[t],da[t],da[t]-dc[t],*[v.max()-v[t] for v in fine],u[t],int(u[t]<=.5)])
