import sys,json, numpy as np
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute as c
print(c.__file__,flush=True)
cases=json.load(open('cases/t5.json'))
def test(c):
 errors=[]
 for layers,f,a,p,r,i,t,j,A in cases:
  s=[c.LoadedLayer(d*.0254,False,0,c.ConstantMaterial(complex(e,l),1),None) for d,e,l in layers]
  m=c.compute_angle_metrics_many([f],a,s,p)
  def field(prefix):return 10**(m[prefix+'_loss_db'][0]/20)*np.exp(1j*np.deg2rad(m[prefix+'_phase_deg'][0]))
  errors.append([abs(field('air')-complex(r,i)),abs(field('insertion')-complex(t,j)),abs(10**(m['air_absorption_db'][0]/10)-A)])
 print(len(errors),np.max(errors,axis=0),flush=True)
 return np.max(errors)
if __name__=='__main__': assert test(c)<1.e-6
