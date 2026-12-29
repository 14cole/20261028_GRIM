from independent import *
from models import *
for case in sys.argv[1:]:
 kind,f,res=case.split('/')
 fine=res.endswith('q')
 n=int(res.rstrip('q'))
 path=Path('ref_'+case.replace('/','_')+'.npy')
 if path.exists():continue
 print(case,flush=True)
 F=solve(model(kind,n),A,E,float(f),nq=12 if fine else 8,fine=fine)
 np.save(path,F)
 if n>1:
  other=path.with_name('ref_%s_%s_%d.npy'%(kind,f,n if fine else n-1))
  if other.exists():
   b=level(np.load(other)); d=abs(level(F)-b)
   print('delta P50/90/100',np.percentile(d[:,:,:2],[50,90,100]),flush=True)
