from score import *
import collections
def report():
 make()
 with open('contrasts.csv') as f:g=list(csv.DictReader(f))
 ans=[]
 for a,b,f,n,m in dict.fromkeys((r['A'],r['B'],r['GHz'],r['ref_n'],r['mode']) for r in g):
  v=[r for r in g if r['A']==a and r['B']==b and r['GHz']==f and r['mode']==m and r['pol']!='VH' and int(r['stable'])]
  if not v:continue
  large=[r for r in v if abs(float(r['ref_B_minus_A']))>3]
  wrong=[r for r in large if int(r['sign_mismatch'])]
  false=[r for r in v if abs(float(r['ref_B_minus_A']))<1 and abs(float(r['test_B_minus_A']))>3]
  worst=max(v,key=lambda r:abs(float(r['test_error'])))
  ans.append([a,b,f,n,m,len(v),sum(int(r['over3']) for r in v),len(large),len(wrong),len(false),worst['az'],worst['el'],worst['pol'],round(float(worst['ref_B_minus_A']),2),round(float(worst['test_B_minus_A']),2)])
 with open('contrast_summary.csv','w') as f:
  w=csv.writer(f);w.writerow('A B GHz ref_n mode stable_count error_gt3 ref_gt3 reverse_gt3 spurious_gt3 worst_az worst_el worst_pol ref_change test_change'.split());w.writerows(ans)
 with open('modes.csv','w') as f,open('mode_summary.csv','w') as q:
  w=csv.writer(f);w.writerow('model GHz az el pol one two all peak_minus_all max_hits unfollowed_after_two single_frequency all_minus_single same_shape_split split_minus_all'.split())
  z=csv.writer(q);z.writerow('model GHz n one_vs_all_over3 two_vs_all_over3 max_reflections max_left_pct all_vs_single_over3 split_vs_all_over3'.split())
  for kind in ['four','wing','cup']:
   if not Path(f'modes_{kind}_1_50.npz').exists():continue
   n=1
   amp=[]
   for b in [1,2,50]:
    g=np.load(f'modes_{kind}_{n}_{b}.npz');amp.append(db(g['amp']))
    if b==2:rest=g['rest'].reshape(len(A),len(E))
    if b==50:most=g['most'].reshape(len(A),len(E))
   peak=amp[2].max()
   for j,freq in enumerate([1,3,5,10]):
    o,t,v=[x[:,:,j] for x in amp]
    single=po(kind,freq,'all')
    s=np.full_like(o,np.nan) if single is None else db(single)
    split=Path(f'modes_{kind}_2_50.npz')
    h=db(np.load(split)['amp'][:,:,j]) if split.exists() else np.full_like(o,np.nan)
    def count(x):
     return int(np.sum(abs((x-v)[...,:2])>3)) if np.isfinite(x).all() else ''
    z.writerow([kind,freq,v[...,:2].size,count(o),count(t),most.max(),round(100*rest.max(),3),count(s),count(h)])
    for i,l,p in np.ndindex(o.shape):
     at=i,l,p
     w.writerow([kind,freq,A[i],E[l],['VV','HH','VH'][p],o[at],t[at],v[at],peak-v[at],most[i,l],rest[i,l],s[at],v[at]-s[at],h[at],h[at]-v[at]])
if __name__=='__main__':report()
