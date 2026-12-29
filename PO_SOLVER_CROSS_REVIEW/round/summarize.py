import csv, numpy as np, json
from pathlib import Path
def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
summary=[]
for name,fs in [('short',[1,5,10]),('coated',[1,5,10]),('long',[1,3])]:
 if not Path(name+'.npz').exists():continue
 data=np.load(name+'.npz')
 ref=data['ref']; print(name)
 print('Remainder added to GHOST',abs(db(data['hybrid'][:,:,:2])-db(data['ghost'][:,:,:2])).max(),'dB',abs(data['sub']-data['whole']).max(),'m')
 print('Cross-pol peak',db(data['hybrid'][:,:,2]).max(),'dBsm')
 for method in ['po','hybrid','ghost']:
  z=data[method][:,:,:2]
  d=db(z)-db(ref)
  print(method,'maximum',abs(d).max(),'mae',abs(d).mean(),'95%',np.percentile(abs(d),95),'over 3 dB',(abs(d)>3).sum(),'RMS voltage ratio dB',20*np.log10(np.linalg.norm(z-ref)/np.linalg.norm(ref)))
  for j,h in enumerate(fs):
   i,k=np.unravel_index(np.argmax(abs(d[:,j])),d[:,j].shape);u=d[:,j]
   summary.append([name,h,method,len(u.ravel()),(abs(u)>3).sum(),abs(u).mean(),np.percentile(abs(u),95),abs(u).max(),[0,3,10,15,25,35,45,55,65,75,80,85,89,90][i],['VV','HH'][k],db(ref[i,j,k]),db(z[i,j,k]),d[i,j,k]])
with open('summary.csv','w') as w:
 o=csv.writer(w)
 o.writerow('case GHz method samples count_gt3 mae p95_abs max_abs worst_az worst_pol ref_dbsm test_dbsm delta_db'.split())
 o.writerows(summary)
