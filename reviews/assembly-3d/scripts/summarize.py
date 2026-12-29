from assess import *
from collections import defaultdict
def summary(keys,D,outfile=None):
 R,P,E,C,dr,dp,*_=D.transpose(2,0,1)
 group_sets=[('family method MHz','0 1 5'),('family method panels','0 1 2'),('family method panels inlet exhaust MHz','0 1 2 3 4 5'),('family method polarization','0 1 7'),('family method inlet exhaust','0 1 3 4'),('family method','0 1')]
 # Upper band is a separate experiment.
 keys=keys.copy();keys[keys[:,5]=='750',0]='upper';keys[keys[:,5]=='1500',0]='high'
 f=open(outfile or dest/'table.csv','w',newline='')
 w=csv.writer(f)
 w.writerow(['group','values','window_below_peak_dB','n','supported_pass','supported_miss','uncertain','raw_misses','max_abs_db','worst_supported_miss','az','signed_db','reference_dbsm','reference_rel_db','pred_dbsm','delta_ref','delta_pred','largest_supported_pass_or_miss'])
 for header,cols in group_sets:
  cols=list(map(int,cols.split()));groups=defaultdict(list)
  for i,k in enumerate(keys[:,cols]):groups[' '.join(k)].append(i)
  for key,g in sorted(groups.items()):
   rr=R[g];ee=E[g];cc=C[g];rel=rr-rr.max(axis=1,keepdims=True)
   for gate in [999,10,20,30]:
    use=(cc!=2)&(rel>=-gate)
    passed=use&(cc==1);fail=use&(cc==-1);unk=use&(cc==0);raw=use&(abs(ee)>3)
    if not use.any():continue
    wst=np.where(fail,abs(ee),-1)
    a,j=np.unravel_index(wst.argmax(),wst.shape);idx=(g[a],j)
    item=[' '.join(keys[g[a]]),j,*[round(float(x),5) for x in (E[idx],R[idx],rel[a,j],P[idx],dr[idx],dp[idx])]] if fail.any() else ['']*8
    w.writerow([header,key,gate,use.sum(),passed.sum(),fail.sum(),unk.sum(),raw.sum(),round(abs(ee[use]).max(),5),*item,round(abs(ee[passed|fail]).max(),5) if (passed|fail).any() else ''])
 f.close()
def dump(keys,D):
 import zlib,base64
 R,P,E,C,dr,dp,*_=D.transpose(2,0,1)
 # Data for offline display. Round to 0.01 dB. Preserve unrounded flags separately.
 r=R-R.max(axis=1,keepdims=True)
 flags=(C%4).astype('i2')+4*(abs(E)>3)+8*(r>=-10)+16*(r>=-20)+32*(r>=-30)
 q=np.clip(np.stack((R,P,E,dr,dp))*100,-32767,32767).round().astype('<i2')
 q=np.concatenate([q,flags[None].astype('<i2')])
 # Difference coding before compression
 delta=np.diff(q,axis=2,prepend=np.zeros_like(q[:,:,:1]))
 raw=zlib.compress(delta.tobytes(),6)
 (dest/'plot.b64').write_text(base64.b64encode(raw).decode())
 (dest/'keys.json').write_text(json.dumps(keys.tolist(),separators=(',',':')))
def csvdump(keys,D):
 # Numeric stack avoids large expanded string arrays on each pass.
 with (dest/'angles.csv').open('w',newline='') as f:
  f.write('cut_id,az_deg,reference_dbsm,assembly_dbsm,error_db,code,reference_change_db,assembly_change_db,reference_coarse_minus_fine_db,assembly_coarse_minus_fine_db,phase_error_deg\n')
  for n,row in enumerate(D):
   f.writelines([('%i,%i,%.5f,%.5f,%.5f,%i,%.5f,%.5f,%.5f,%.5f,%.4f\n'%(n,j,*a)) for j,a in enumerate(row)])
 with (dest/'cut_index.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['cut_id','family','method','panels','inlet','exhaust','MHz','el_deg','pol'])
  for n,k in enumerate(keys):w.writerow([n,*k])
def group_table():
 ks,D=concat(['singles','body','upper','thin','high']);summary(ks,D);dump(ks,D);csvdump(ks,D)
if __name__=='__main__':
 if len(sys.argv)>1:summary(*concat(sys.argv[1:]),dest/'preview.csv')
 else:group_table()
