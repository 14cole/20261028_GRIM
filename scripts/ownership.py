"""Research only. No modification of files or ordinary allocations. See accounting notes."""
from contextlib import contextmanager
from unittest.mock import patch
import weakref
import numpy as np
from ghost_backend.execution import memory_budget as mb,dense_memory as dm
from ghost_backend.twod.assembly import scatter
from ghost_backend.compressed.worker_pool import retained_bytes
G=1024**3
def mark(matrix,owner,before):
    return (weakref.ref(matrix),weakref.ref(owner),before,matrix.shape,matrix.ctypes.data)
def identity(token,matrix,owner):
    return (token is not None and owner is not None and token[0]() is matrix
            and token[1]() is owner and not owner.shared_process
            and type(matrix) is np.ndarray and matrix.dtype==np.complex128
            and matrix.ndim==2 and matrix.shape==(len(matrix),len(matrix)) and len(matrix)>0
            and matrix.shape==token[3] and matrix.ctypes.data==token[4]
            and matrix.flags.owndata and matrix.flags.writeable and matrix.flags.f_contiguous
            and matrix.base is None)
def bounded(owner,previous,amount,before):
    """Override only a limiting commit ceiling for this one spool calculation.
    previous is net headroom after RSS subtraction. Reuse the exact OS sample.
    """
    record=owner.last
    limits=record['limits_gib']
    commit='live_commit_headroom'
    if (owner.shared_process or record['owned_numeric_gib'] or
        owner.pending_construction_bytes or not owner.worker_snapshot_complete or
        owner.worker_ownership!=(0.,0.) or record['binding_constraint']!=commit or
        commit not in limits or retained_bytes() or
        record.get('available_commit_gib') is None or
        record.get('available_gib') is None):return previous
    private=owner.last_process_sample[1]
    entry=owner.baseline_private
    if not all(isinstance(b,int) and b>0 for b in (private,entry,before,amount)):return previous
    live=record['available_commit_gib']
    reserve=max(owner.cohort['commit_reserve'],.1*(owner.initial_commit or 0.))
    if live<=reserve or owner.initial_commit is None:return previous
    # No credit from working-set growth, allocator estimates or spool files.
    earned=min(amount,max(0,private-max(entry,before)))
    alt=min(v for k,v in limits.items() if k!=commit)
    max_increase=int(max(0.,alt-limits[commit])*G)
    extra=min(earned,max_increase)
    return max(previous,min(previous+extra,int((live-reserve)*G)))
@contextmanager
def trial(events):
    """Explicit single-buffer provenance. One nonpaired allocation per admission.
    Serial Linux harness only. Shadow on real runs, no credit for unknown telemetry.
    """
    from ghost_backend.linalg.dense import DenseFactor
    restore=DenseFactor.restore_original
    tokens={}
    consumed={}
    def restored(factor):
        a=factor._spooled_buffer
        t=consumed.pop(id(a),None)
        value=restore(factor)
        if identity(t,a,mb.current()):
            tokens[id(a)]=t
        return value
    assemble=scatter.assemble_multi
    admit=dm.admit_spool
    headroom=dm._spool_headroom
    def watch(mesh,infos,pol,obs_order,src_order,destination=None):
        owner=mb.current()
        before=mb.process_memory()[1]
        a,layout=assemble(mesh,infos,pol,obs_order,src_order,destination)
        if owner is not None and destination is None and not owner.shared_process:
            tokens[id(a)]=mark(a,owner,before)
        return a,layout
    def check(a):
        owner=mb.current()
        token=tokens.pop(id(a),None)
        ok=identity(token,a,owner)
        if ok:consumed[id(a)]=token
        def observe(floor):
            old=headroom(floor)
            proposed=old
            if (ok and owner is mb.current() and floor==a.nbytes and
                dm.current(len(a)) is not None and dm.current(len(a))['residual_storage']=='disk'):
                with mb._LOCK:proposed=bounded(owner,old,a.nbytes,token[2])
            events.append(dict(n=len(a),owned=ok,amount=a.nbytes,old=old,new=proposed,
                binding=owner.last.get('binding_constraint') if owner else None))
            return old
        with patch.object(dm,'_spool_headroom',observe):return admit(a)
    with patch.object(DenseFactor,"restore_original",restored),patch.object(scatter,'assemble_multi',watch),patch.object(dm,'admit_spool',check):yield
