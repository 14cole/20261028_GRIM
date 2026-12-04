"""Single-process survey harness. All selection and retry state is local to this diagnostic job."""
from contextlib import contextmanager
from contextvars import ContextVar
import math,sys,time
import numpy as np
from types import FunctionType
state=ContextVar('research_order_deg',default=0)
record={}
@contextmanager
def ordering(deg):
    token=state.set(deg)
    try: yield
    finally: state.reset(token)
def install(rec):
    global record
    record=rec
    from ghost_backend.linalg import hierarchical as h
    from ghost_backend.compressed import hmatrix
    old=h.spatial_order
    g=dict(old.__globals__)
    split=FunctionType(old.__code__,g,old.__name__,old.__defaults__,old.__closure__)
    g['spatial_order']=split
    def order(xy,ids,leaf=128):
        if state.get()==0: return split(xy,ids,leaf)
        c=math.cos(math.radians(30));s=math.sin(math.radians(30))
        coords=np.array(xy,copy=True)
        coords[:,:2]=coords[:,:2]@np.array([[c,s],[-s,c]])
        return split(coords,ids,leaf)
    h.spatial_order=hmatrix.spatial_order=order
def announce(selection,exc):
    record['regroup_reason']=dict(initial_mode=selection['selected'],admitted_retry_order=selection['retry_order'],initial_failure=str(exc),
                   dense_advisory=getattr(exc,'solver_diagnostics',{}).get('dense_override',{}),phase=exc.research_stall,grouping_degrees=30)
    print('Starting one research recovery after',str(exc)[:100],flush=True)
