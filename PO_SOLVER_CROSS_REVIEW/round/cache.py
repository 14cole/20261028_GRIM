"""Test the same extracted GHOST input in two fin material variants.
The in-memory prototype stores one exact solver call within this process.
"""
import copy
from validate_round import *
from ghost_backend.bor import dispatch
from pathlib import Path
ex=Path(m.__file__).parents[1]/'example'
raw=dispatch.solve_monostatic_rcs_bor
store={}
rows=[]
def key(args,kw):
 return json.dumps(['91c53fe8c1774ec8b623cfed70f16566618f332d',args,{x:y for x,y in kw.items() if x!='abort_event'}],sort_keys=True,allow_nan=False)
def memoized(*args,**kw):
 abort=kw.get('abort_event')
 if abort is not None and abort.is_set():raise InterruptedError
 k=key(args,kw)
 t=time.perf_counter()
 if k not in store:
  v=raw(*args,**kw)
  if abort is not None and abort.is_set():raise InterruptedError
  if record:
   store.clear()
   store[k]=copy.deepcopy(v)
  rows.append(('real',time.perf_counter()-t));return v
 v=copy.deepcopy(store[k])
 rows.append(('cached',time.perf_counter()-t));return v
def run(d,tag,kind,nose=None):
 coating={'nose':nose,'body':None,'fins':ex/f'{kind}_100mil.csv'}
 with patch.object(options,'fresh_cpu_budget',lambda *a,**kw:1),patch.object(dispatch,'solve_monostatic_rcs_bor',memoized):
  t=time.perf_counter()
  result=m.estimate_body_from_mesh(ex/'rocket.exo',units='inches',output_grim=Path(d)/(tag+'.grim'),frequencies_ghz=[1.0],azimuths_deg=a,elevations_deg=[0],block_coatings=coating,round_body=True)
  wall=time.perf_counter()-t
  v=np.load(result['output'])['rcs_complex']
 print(tag,kind,'time',wall,'ghost',rows[-1],flush=True)
 return v,wall
if __name__=='__main__':
 with tempfile.TemporaryDirectory(dir='.') as d:
  record=False
  # Force uncached case B. Then populate from case A, request case B.
  real_b,t1=run(d,'B_uncached','magnetic')
  record=True
  real_a,t2=run(d,'A_seed','dielectric')
  cached_b,t3=run(d,'B_reuse','magnetic')
  assert rows[-1][0]=='cached'
  print('B only speedup',t1/t3,'amortized two variants',(t1+t2)/(t2+t3),'max difference m',abs(real_b-cached_b).max(),'levels',abs(db(real_b)-db(cached_b)).max(),'max material change m',abs(real_b-real_a).max())
  print('bitwise',np.array_equal(real_b,cached_b))
  with open('cache.csv','w') as w:
   wr=csv.writer(w)
   wr.writerow(['az','el','GHz','pol','dieskin_dbsm','magskin_dbsm','cached_magskin_dbsm','cache_delta_db'])
   for i,b in enumerate(a):
    for j,pol in enumerate(['VV','HH','VH']):
     x,y,z=[db(v[i,0,0,j]) for v in (real_a,real_b,cached_b)]
     wr.writerow([b,0,1,pol,x,y,z,z-y])

  before=next(iter(store))
  # Change the rounded part while keeping the fins and grid fixed.
  changed,t4=run(d,'C_new_nose','magnetic',ex/'magnetic_100mil.csv')
  assert rows[-1][0]=='real' and next(iter(store))!=before
  print('changed nose cache miss, max m against B',abs(changed-real_b).max())
  for test in ['frequency','angle','drawing','resolution','units','version']:
   version,args,kw=json.loads(before)
   if test=='frequency':args[1][0]+=1.
   if test=='angle':args[2][0]+=.1
   if test=='drawing':args[0]['segments'][0]['point_pairs'][0]['y1']+=.0001
   if test=='resolution':args[0]['segments'][0]['properties'][1]=-20
   if test=='units':kw['geometry_units']='inches'
   candidate=key(args,kw) if test!='version' else before.replace(version,'new_revision')
   print(test,'miss',candidate!=before)
   assert candidate!=before
