from cyclic import *
import csv,resource
def trial(kind,n,f):
 for mode in ['dense','reduced','reduced','dense']:
  t=time.process_time();w=time.perf_counter()
  if mode=='dense':z=solve(model(kind,n),A,E,f)
  else:z=cyclic(kind,n,f,2 if kind=='wing' else 4)
  elapsed=time.process_time()-t;wall=time.perf_counter()-w
  if mode=='dense':r=z
  yield kind,n,f,mode,elapsed,wall,np.max(abs(z-r)),np.max(abs((level(z)-level(r))[...,:2])),resource.getrusage(0).ru_maxrss/1024
with open('sym_speed.csv','w') as output:
 w=csv.writer(output);w.writerow('model n GHz method cpu_s wall_s complex_error_m max_copol_dB process_HWM_MiB'.split())
 for k,n,f in [('four',1,1),('four',2,3)]:
  for row in trial(k,n,f):w.writerow(row);output.flush()
