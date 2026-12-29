"""A full azimuth cut at the waterline of the supplied bare metal example."""
from rocket import *
def run_ref(cut):
 a=np.arange(360);t=shape(cut)
 # Exact 180-degree y rotation maps the waterline onto itself with both basis signs flipped.
 q=np.minimum(a,(180-a)%360);unique,index=np.unique(q,return_inverse=True)
 x,info=system(t,1,4,az=unique,el=[0],weights=(1.,),cond=False)
 field=x[0,index,0,:3]
 np.save('water_ref_'+cut+'.npy',field)
 if cut in ('0','48','30'):
  fast=np.load('r_1_'+cut+('_both' if cut=='0' else '_e')+'.npz')['amp'][-1,:,0,:3]
  print('individually solved angle control',np.max(abs(field[A]-fast)))
def run_grim():
 from start import m,rocket
 from ghost_backend.execution import options
 options.fresh_cpu_budget=lambda **kw:1
 for hyb in (False,True):
  p=Path('water_'+('hybrid' if hyb else 'PO')+'.grim')
  tic=time.process_time()
  info=m.estimate_body_from_mesh(rocket,units='inches',output_grim=p,frequencies_ghz=[1.],azimuths_deg=np.arange(360),elevations_deg=[0],round_body=hyb)
  print('GRIM',hyb,time.process_time()-tic,info['warnings'],flush=True)
if __name__=='__main__':
 for case in sys.argv[1:]:
  if case=='po':run_grim()
  else:run_ref(case)
