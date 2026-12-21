"""Isolated probes on the pinned research candidate."""
import os,sys,time,hashlib,resource,json,tempfile
import numpy as np
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from types import SimpleNamespace
from sample import shape
from ghost_backend.twod import fields,checkpoints as ck
from ghost_backend.twod.solver import solve_monostatic_rcs_2d as mono,solve_bistatic_rcs_2d as bi
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg import sweep
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.compressed import hmatrix as hm
os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
D=Path(os.environ['D'])
def parameters(bistatic,fr,angles=40):
  kw=dict(geometry_snapshot=shape(260,12,'grain'),frequencies_ghz=fr,geometry_units='meters',strict_quality_gate=True,compute_condition_number=True)
  vals=np.arange(angles,dtype=float).tolist()
  if bistatic:kw.update(incidence_angles_deg=vals,observation_angles_deg=[79.,0.,265.])
  else:kw.update(elevations_deg=vals)
  return kw
def settings(width=13):
  return dict(automatic_options(6.),assembly_threads=1,blas_threads=1,basis_order=1,angle_batch_size=width,rhs_compression='auto',factorization='compressed',mesh_strategy='global',dense_residual_storage='auto')
def check(rows,bistatic,fr,angles=40):
  ks=[(r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg'],r['polarization']) for r in rows]
  assert len(ks)==len(set(ks))==len(fr)*angles*2*(3 if bistatic else 1),len(ks)
  assert {k[0] for k in ks}==set(fr)
  amp=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag'])for r in rows])
  assert np.all(np.isfinite(amp))
  return dict(count=len(ks),fields=hashlib.sha256(amp.tobytes()).hexdigest(),order=hashlib.sha256(json.dumps(ks).encode()).hexdigest())
def probe(bistatic,*,fr=(1.,),cause='none',trigger=2,where=0,width=13,channel=1,store=None,desktop=None,angles=40):
  trace=dict(bi=bistatic,cause=cause,target=trigger,channel=channel,width=width,changes=[],delivered=[],calls=[],inj=[],events=[],error=None)
  data=parameters(bistatic,list(fr),angles);options=settings(width)
  if desktop is not None:desktop=RecoveryRun.create(desktop,data,options,'double',False)
  def time_tag():return time.perf_counter()-start
  fbase=fields._solve_fields;solve=sweep.solve;se=HMatrixFactor.sampled_errors
  states=[];ch=-1;k=0;cur=0
  def field(*args,**kw):
    nonlocal ch,k
    ch+=1;k=0
    rec=kw.get('receive_cut')
    if rec:
      def watcher(i,amp,res):
        rec(i,amp,res)
        trace['delivered'].append([ch,i])
      kw['receive_cut']=watcher
    return fbase(*args,**kw)
  def sample(f,x,b):
    v=se(f,x,b)
    if cur==where and ch%2==channel and k==trigger and not trace['inj'] and cause in ['rebuild','twice','abort','guard']:
      trace['inj'].append([ch,k,int(f.a.assembly_generation)])
      return np.full_like(v,2e-12)
    if cur==where and ch%2==channel and cause=='twice' and len(trace['inj'])==1 and f.a.assembly_generation:
      trace['inj'].append([ch,k,int(f.a.assembly_generation)])
      return np.full_like(v,2e-12)
    return v
  def batch(f,b,*a,**kw):
    nonlocal k
    k+=1
    if k==1:states.append(f.event)
    first=f.a.assembly_generation
    if cur==where and ch%2==channel and k==trigger+1 and cause=='abort':
        trace['inj'].append([ch,k,int(first)])
        raise InterruptedError("interrupted in replay")
    x=solve(f,b,*a,**kw)
    if cur==where and ch%2==channel:
      if cause=='guard' and k==trigger+1:
        f.a.assembly_generation+=1
        trace['inj'].append([ch,k,int(first)])
      if cause=='skip' and k==trigger:
        f.a.assembly_generation+=2
        trace['inj'].append([ch,k,int(first)])
    end=f.a.assembly_generation
    trace['calls'].append([ch,k,b.shape[1],int(first),int(end)])
    if first!=end:trace['changes'].append(trace['calls'][-1])
    return x
  seen=[];real=bi if bistatic else mono
  def wrapper(**kw):
    nonlocal cur
    cur=list(fr).index(kw['frequencies_ghz'][0])
    seen.append(cur)
    return real(**kw)
  start=time.perf_counter()
  with execution_scope(options,limit_blas=True),compact_samples(),patch.object(fields,'_solve_fields',field),patch.object(sweep,'solve',batch),patch.object(HMatrixFactor,'sampled_errors',sample),patch.object(hm,'secrets',SimpleNamespace(randbits=lambda n:777)):
    try:
      if store is not None:res=ck.run_checkpointed(wrapper,data,store,options,'double',False,frequency_workers=1)
      elif desktop is not None:res=run_fresh(wrapper,data,options,'double',False,frequency_workers=1,recovery=desktop)
      else:res=wrapper(**data)
      trace.update(check(res['samples'],bistatic,list(fr),angles))
      trace.update(gate=res['metadata'].get('quality_gate',{}).get('passed'),backend=res['metadata'].get('linear_backend'))
    except (RuntimeError,InterruptedError,MemoryError) as err:
      trace.update(error=str(err)[:180],error_class=type(err).__name__)
  trace.update(wall=time_tag(),peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,seen=seen,events=[{k:v for k,v in e.items() if 'generation' in k or 'tightened' in k}for e in states])
  if desktop is not None:
    rr=RecoveryRun.open(desktop.directory);rr.verify_inputs()
    trace['saved']=rr.completed()
    trace['committed']=[check(rr.load(f)['samples'],bistatic,[f],angles)for f in rr.completed()]
    trace['published']=len(list((rr.directory/'completed').glob('*.grim')))
    if rr.completed():
       part=rr.result()
       trace['partial']=part['metadata'].get('partial_result',False)
       trace['snapshot']=check(part['samples'],bistatic,rr.completed(),angles)
  if store is not None:
    identity=ck.input_identity(data,options,'double',False)
    cp=ck.FrequencyCheckpoints(store,identity,False)
    trace['saved']=[v for v in fr if cp.available(v)]
    trace['checkpoint']=[check(cp.load(v)['samples'],bistatic,[v],angles)for v in trace['saved']]
    trace['replay_records']=[[{k:v for k,v in e.items() if 'generation'in k}for e in cp.load(f)['metadata'].get('compressed_factors',[])] for f in trace['saved']]
  return trace
def write(name,d):
  import gzip
  with gzip.open(D/(name+'.gz'),'xt')as f:json.dump(d,f,allow_nan=False)
  print(name,round(d['wall'],2),d['error'],d.get('seen'),d.get('saved'),d.get('gate'),d['changes'],len(d['delivered']),d['events'],flush=True)
if __name__=='__main__':
  with tempfile.TemporaryDirectory() as folder:
    name,mode,cause,trigger=sys.argv[1:5]
    write(name,probe(mode.startswith('bi'),cause=cause,trigger=int(trigger),desktop=folder if mode.endswith('desk')else None))
