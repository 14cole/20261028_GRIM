"""Read-only observation of one serial CPU solve. No admission return value is edited."""
from contextlib import contextmanager, ExitStack
from threading import Lock, get_ident, local
from unittest.mock import patch
import weakref, math
import numpy as np
from ghost_backend.execution import memory_budget as mb,dense_memory as dm
from ghost_backend.twod.assembly import scatter
from ghost_backend.compressed.worker_pool import retained_bytes
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.residual_spool import ResidualSpool

_EXCLUSIVE=Lock()
def memory():
    try:
        rss,private=mb.process_memory()
        return [rss,private]
    except Exception:
        return [None,None]

def describe(a,owner,token):
    return (token is not None and token[0]() is a and token[1]() is owner and owner is not None
            and not owner.shared_process and type(a) is np.ndarray and a.flags.owndata
            and a.base is None and a.flags.f_contiguous and a.flags.writeable
            and a.dtype==np.complex128 and a.ndim==2 and a.shape==(len(a),len(a))
            and a.shape==token[2] and len(a)>0 and a.ctypes.data==token[3])

def details(ev,owner,room,amount):
    plan=dm.current(ev['n'])
    if owner is None or not plan: return
    s=owner.last
    n=ev['n']
    rows=min(n,max(ResidualSpool.min_block_rows,ResidualSpool.block_bytes//(16*n)))
    need=dm.factor_workspace(n)+max(0,32*n*rows-plan['residual_spool_workspace_bytes'])
    rss,private=owner.last_process_sample
    ev.update(rss=rss,private=private,baseline=owner.baseline_private,
              workspace=need,width_before=plan['angle_batch_size'],
              net=room,shortfall=max(0,need-room),binding=s['binding_constraint'],
              available_commit_gib=s.get('available_commit_gib'),available_gib=s.get('available_gib'),
              credited_commit_gib=s.get('credited_commit_gib'),registered_gib=s['owned_numeric_gib'],
              ceilings_gib={k:v for k,v in s['limits_gib'].items() if k in (
                'scheduler_reservation','explicit_ram_budget','stable_reservation','live_physical_ram','live_commit_headroom')},
              workers=retained_bytes(),complete=owner.worker_snapshot_complete,
              pending=owner.pending_construction_bytes,shared=owner.shared_process)
    ev['buffers_exclusive']=bool(ev['owned'] and not owner.shared_process and amount==ev['bytes']
        and owner.worker_snapshot_complete and owner.worker_ownership==(0.,0.)
        and not ev['workers'] and not ev['pending'] and not ev['registered_gib']
        and plan['residual_storage']=='disk')
    if ev['buffers_exclusive'] and ev['available_commit_gib'] is not None and ev['available_gib'] is not None:
        counters=[ev['baseline'],ev['before'][1],ev['built'][1],private]
        if all(isinstance(x,int) and x>0 for x in counters):
            ev['overlap_bytes']=min(amount,max(0,min(counters[2:])-max(counters[:2])))
            # Descriptive overlap only. Other allocations can cause this growth.
            ev['observed_only']=True

@contextmanager
def observe(events):
    """Use in a fresh process. Records contain no names, user paths, buffer addresses or messages."""
    if not _EXCLUSIVE.acquire(False):raise RuntimeError('A spool observer is already active')
    try:
        active=local()
        source=get_ident()
        tokens={}
        consumed={}
        assemble,admit,head,restore=scatter.assemble_multi,dm.admit_spool,dm._spool_headroom,DenseFactor.restore_original
        def watch(*args,**kwargs):
            if get_ident()!=source:return assemble(*args,**kwargs)
            before=memory()
            a,layout=assemble(*args,**kwargs)
            try:
                owner=mb.current()
                destination=args[5] if len(args)>5 else kwargs.get('destination')
                if owner is not None and destination is None and not owner.shared_process:
                    tokens[id(a)]=(weakref.ref(a),weakref.ref(owner),a.shape,a.ctypes.data,before,memory())
            except Exception:
                tokens.pop(id(a),None)
            return a,layout
        def check(a):
            if get_ident()!=source:return admit(a)
            t=tokens.pop(id(a),None)
            try:
                o=mb.current()
                ok=describe(a,o,t)
                ev=dict(event='admit',n=len(a),bytes=a.nbytes,owned=bool(ok),
                        before=t[4] if ok else None,built=t[5] if ok else None,
                        overlap_bytes=None,observed_only=False)
                events.append(ev)
            except Exception:
                return admit(a)
            active.req=(ev,o)
            try:
                out=admit(a)
            except BaseException as exc:
                ev.update(outcome=type(exc).__name__)
                raise
            finally:
                active.req=None
            try:
                ev.update(outcome='returned',width_after=(dm.current(len(a)) or {}).get('angle_batch_size'))
                if ok:consumed[id(a)]=t
            except Exception:ev['incomplete']=True
            return out
        def measured(floor):
            value=head(floor)
            current=getattr(active,'req',None)
            if current:
                ev,owner=current
                try:
                    if mb.current() is owner:details(ev,owner,value,floor)
                except Exception:
                    ev.update(incomplete=True,overlap_bytes=None,observed_only=False)
            return value
        def restored(factor,*args,**kwargs):
            if get_ident()!=source:return restore(factor,*args,**kwargs)
            a=getattr(factor,'_spooled_buffer',None)
            if a is None:return restore(factor,*args,**kwargs)
            t=consumed.pop(id(a),None)
            events.append(ev:=dict(event='restore',n=len(a),returned=False))
            try:
                out=restore(factor,*args,**kwargs)
            except BaseException as exc:
                ev['outcome']=type(exc).__name__
                raise
            try:
                if (getattr(factor,'_residual_spool',None) is not None and
                    factor._spooled_buffer is a and describe(a,mb.current(),t)):
                    tokens[id(a)]=t
                    ev['returned']=True
                ev['outcome']='returned'
            except Exception:ev['incomplete']=True
            return out
        with ExitStack() as stack:
            for obj,key,f in [(scatter,'assemble_multi',watch),(dm,'admit_spool',check),
                              (dm,'_spool_headroom',measured),(DenseFactor,'restore_original',restored)]:
                stack.enter_context(patch.object(obj,key,f))
            yield
    finally:
        _EXCLUSIVE.release()
