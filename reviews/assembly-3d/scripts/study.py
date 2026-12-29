"""Configuration definitions, read independently calculated fields, dispatch actual Assembly builds."""
from batch import path,az,el,out,FINS,AFT,PORTS
import sys,numpy as np,json,tempfile,itertools
from pathlib import Path
checkdir=out.parent/'checks'
freq=[.15,.30,.45]
def key(f,i='none',e='flat'):return '_'.join([f,i,e])
B=key('none')
def plans():
 M={}
 for f,i,e in itertools.product(FINS,PORTS,AFT):
  a=f if f!='wing' else 'swept'
  w=key(f)
  name=key(f,i,e)
  def case(method,vals):
   if name in vals:raise ValueError('joint target in predictors')
   M[method+'_'+name]=vals
  I=([key('none',i),B] if i!='none' else [])
  E=([key('none','none',e),B] if e!='flat' else [])
  if f!='none':
   singles=[B]
   for n in [0,3,6,9]:singles+=[a+str(n),B]
   if f=='wing':
    for n in (0,6):singles+=['wing'+str(n),B]
    case('pair',[key('swept'),'wingpair',B]+I+E)
   case('single',singles+I+E)
  if (f!='none' and (I or E)) or (f=='none' and I and E):
   case('transfer',[w]+I+E)
  if f!='none' and I and E:
   case('matched',[w,key(f,i),w,key(f,'none',e),w])
   case('side',[w,key(f,i),w]+E)
   case('aft',[w]+I+[key(f,'none',e),w])
 return M
def read(level,freq=freq,kinds=None,qual=1):
 L=[]
 for x in freq:
  W={}
  for f in (kinds or (*FINS,'single')):
   with np.load(path(x,level,f,qual)) as z:
    assert np.array_equal(z['az'],az) and np.array_equal(z['el'],el) and z['freq']==x
    for k in z.files:
     if z[k].ndim!=3:continue
     W[k if f=='single' else f+'_'+k]=z[k]
  L.append(W)
 d={k:np.stack([u[k] for u in L],axis=2) for k in L[0]}
 if B in d and 'control' in d:print('independent repeat max |dF|',np.max(abs(d[B]-d['control'])),file=sys.stderr)
 return d
def predict(d,ids):
 a=d[ids[0]].copy()
 for u,v in zip(ids[1::2],ids[2::2]):a+=d[u]-d[v]
 return a
def build(level,mode='all'):
 from bridge import run
 W=read(level,kinds=FINS if mode=='body' else None)
 M={k:v for k,v in plans().items() if mode=='all' or (mode=='body')==(k.split('_')[0] not in ['single','pair'])}
 data=dict(az=az,el=el,freq=np.array(freq),models=np.array(json.dumps(M)),**W)
 with tempfile.TemporaryDirectory() as folder:res=run(Path(folder),data)
 for k,v in M.items():assert abs(res[k]-predict(W,v)).max()<1e-12
 np.savez(out/f'assembly_{int(level*2)}_{mode}.npz',**res)
if __name__=='__main__':
 (checkdir/'models.json').write_text(json.dumps(plans(),indent=1))
 build(float(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else 'all')
