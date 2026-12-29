"""Fourth grid on a large VV discrepancy. No Fourier upsampling. Small selected angular cut."""
from study import *
from mom import solve
from solid import mesh
from bridge import run
import time
az=np.array([0.,30.,45.,57.,58.,59.,90.,120.,150.,180.,210.,240.,270.,300.,330.])
el=np.array([30.])
k=.3e9*(2*np.pi/299792458)
def make(part):
 q=1.5
 if part=='base':
  M={B:mesh(level=q),key('none','none','straight'):mesh(exhaust='straight',level=q)}
  for g in ('swept','wing'):
   for j in ([0,3,6,9] if g=='swept' else [0,6]):
    M[g+str(j)]=mesh(g,level=q,enabled={(g,j)})
 else:
  M={key('wing','none',a):mesh('wing','none',a,q) for a in ['flat','straight']}
 res=solve(list(M.values()),k,az,el,1)
 np.savez(out/('fourth_'+part+'.npz'),**dict(zip(M,res[:,:, :,None,:])))
def compare():
 W={**dict(np.load(out/'fourth_base.npz')),**dict(np.load(out/'fourth_joint.npz'))}
 M={m:v for m,v in plans().items() if m in ('single_wing_none_straight','single_wing_none_flat')}
 with tempfile.TemporaryDirectory() as t:
  preds=run(Path(t),dict(az=az,el=el,freq=np.array([.3]),models=np.array(json.dumps(M)),**W))
 with open(out.parent/'results/fourth.csv','w') as stream:
  print('model,az,el,channel,reference_dBsm,assembly_dBsm,error_dB',file=stream)
  for m in M:
   r=W[m.split('_',1)[1]];p=preds[m]
   db=lambda a:10*np.log10(4*np.pi*np.maximum(abs(a),1e-18)**2)
   for j,x in enumerate(az):
    for l,c in enumerate(['VV','HH','VH']):
     print(m,x,30,c,db(r[j,0,0,l]),db(p[j,0,0,l]),db(p[j,0,0,l])-db(r[j,0,0,l]),sep=',',file=stream)
if sys.argv[1]=='compare':compare()
else:make(sys.argv[1])
