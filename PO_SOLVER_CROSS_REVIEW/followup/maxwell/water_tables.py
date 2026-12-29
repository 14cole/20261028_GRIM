from metrics import *
def main():
 c,a,b=[np.load('water_ref_'+k+'.npy') for k in ['0','48','30']]
 with open('waterline.csv','w') as out,open('waterline_summary.csv','w') as tab:
  w=csv.writer(out);s=csv.writer(tab)
  w.writerow('GHz method az el pol original_EFIE EFIE_48 previous_change reference_dBsm result_dBsm error_dB ref_depth result_depth residual_dB screened over3 complex_error_m phase_error_deg'.split())
  s.writerow('method pol stable misses misses_plus_change above_reference below_reference unfiltered_misses median_abs p90_abs max_abs strongest_miss_depth az_worst worst_pol ref result error ref_depth both_stable both_misses'.split())
  for label in ['PO','Hybrid']:
   z=np.load('water_'+('PO' if label=='PO' else 'hybrid')+'.grim')['rcs_complex'][:,0,0]
   r=db(b);t=db(z);d=t-r;u=abs(db(a)-r)
   pol=['VV','HH','VH']
   assert np.allclose(b[A],ref('rocket',1,30)[:,0],rtol=0,atol=1e-10)
   for i,j in np.ndindex(a.shape):
    q=i,j
    w.writerow([1,label,i,0,pol[j],db(c[q]),db(a[q]),abs(db(c[q])-db(a[q])),r[q],t[q],d[q],r.max()-r[q],t.max()-t[q],u[q],int(u[q]<=.5),int(abs(d[q])>3),abs(z[q]-b[q]),np.angle(z[q]*np.conj(b[q]),deg=True)])
   for k,name in enumerate(pol+['copol']):
    match=np.zeros_like(d,dtype=bool)
    if k==3:match[:,:2]=True
    else:match[:,k]=True
    keep=match&(u<=.5)
    if not keep.any():continue
    i,j,q=(*np.unravel_index(np.argmax(np.where(keep,abs(d),-1)),d.shape),abs(d)>3)
    s.writerow([label,name,keep.sum(),(q&keep).sum(),(abs(d[keep])>3+u[keep]).sum(),(d[keep]>3).sum(),(d[keep]<-3).sum(),(q&match).sum(),*np.percentile(abs(d[keep]),[50,90,100]),np.min(r.max()-r[keep&q]) if (keep&q).any() else '',i,pol[j],r[i,j],t[i,j],d[i,j],r.max()-r[i,j],np.sum(keep&(abs(db(c)-db(a))<=.5)),np.sum(keep&q&(abs(db(c)-db(a))<=.5))])
if __name__=='__main__':main()
