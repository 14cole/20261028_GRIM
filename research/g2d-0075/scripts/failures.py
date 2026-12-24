"""failures.py MODE SPEC OUT: missing library | kernels off | cancel during assembly, on the candidate."""
import sys,json,time;mode,path,out=sys.argv[1:];sys.argv=['x',path,'compressed','x']
import numpy as np
from unittest.mock import patch
from pathlib import Path
from solve import build,request,spec
from ghost_backend.twod.assembly.native import near,construction as c
from ghost_backend.twod import solver
from solve import options
from ghost_backend.execution.options import execution_scope
if mode=='missing':near.library_path=lambda name:Path('absent.so');near._dll.cache_clear();near._mode.cache_clear();assert not near.available()
if mode=='off':c.shared=c.recurrence=c.moments=lambda *a:None
if mode in('missing','off','plain'):
    y,m,_=request(build(spec),spec['ghz'],np.arange(361.),'compressed',1,8.,spec['degree'],True);np.save(out,y);print(json.dumps(dict(mode=mode,case=spec['name'],accepted=True,residual=m['residual_norm_max'])))
else:
    import threading
    calls=[0];at=int(mode);event=threading.Event();stamp=[None]
    def watch(f):
        def g(*a):
            calls[0]+=1
            if calls[0]==at:stamp[0]=time.time();event.set()
            return f(*a)
        return g
    s=build(spec);real={n:getattr(c,n) for n in('shared','recurrence','moments')}
    for n,f in real.items():setattr(c,n,watch(f))
    try:
        with execution_scope(options('compressed',1,8.,spec['degree']),limit_blas=True):solver.solve_monostatic_rcs_2d(s,[spec['ghz']],list(np.arange(361.)),geometry_units='meters',material_base_dir='.',strict_quality_gate=True,abort_event=event)
        print(json.dumps(dict(mode=mode,result='not cancelled',calls=calls[0])))
    except InterruptedError as e:print(json.dumps(dict(mode='cancel at kernel call '+mode,result=str(e),kernel_calls_after=calls[0]-at,seconds_after_request=round(time.time()-stamp[0],3))))
    for n,f in real.items():setattr(c,n,f)
    y,m,_=request(s,spec['ghz'],np.arange(361.),'compressed',1,8.,spec['degree'],True);np.save(out,y);print(json.dumps(dict(after='cancel',accepted=True)))
