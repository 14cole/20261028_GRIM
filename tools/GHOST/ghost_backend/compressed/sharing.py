"""Lossless dormant TM block representation for transmission operators only."""
from __future__ import annotations
from weakref import ref
import numpy as np
from ghost_backend.execution.memory_budget import admit_reload
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.metrics import timed_stage

CAP=16*1024**2
MINIMUM=128*1024

def admit(size):
    # This is additional scratch only. Logical partner storage is never discounted.
    admit_reload(size,workspace=0)

class Patch:
    """The original TE storage plus the original bits of differing TM entries."""
    def __init__(self,source,mask,changed):
        self.source=source
        self.mask=mask
        self.changed=changed
        self.nbytes=source.nbytes
        self.shape=source.shape
        self.dtype=source.dtype

    @property
    def packed(self):
        return self.changed.nbytes+self.mask.nbytes

    def unpack(self):
        if self.nbytes!=self.source.nbytes or self.source.shape!=self.shape or self.source.dtype!=self.dtype:
            raise OperatorIntegrityError('Invalid shared block shape.')
        active=np.unpackbits(self.mask,count=self.source.size).view(np.bool_)
        if np.count_nonzero(active)!=len(self.changed):
            raise OperatorIntegrityError('Invalid shared block selection.')
        out=self.source.copy(order='C')
        out.ravel()[active]=self.changed
        return out

    def __getitem__(self,key):
        # Required by the operator's independent integrity scan.
        return self.unpack()[key]

def pack(te,tm):
    if te.shape!=tm.shape or not MINIMUM<=tm.nbytes<=CAP:
        return None
    if not all(x.dtype==np.complex128 and x.flags.c_contiguous for x in (te,tm)):
        return None
    if not te.flags.owndata or np.shares_memory(te,tm):
        return None
    left=te.view(np.uint64).reshape(-1,2)
    right=tm.view(np.uint64).reshape(-1,2)
    # Complex comparison cannot distinguish positive and negative zero.
    active=left[:,0]!=right[:,0]
    active|=left[:,1]!=right[:,1]
    if 16*np.count_nonzero(active)+(active.size+7)//8 > .8*tm.nbytes:
        return None
    return Patch(te,np.packbits(active),tm.ravel()[active])

def try_store(left,right):
    try:
        saved=pack(left.u,right.u)
    except MemoryError:
        # The pair already owns both original blocks.
        return
    if saved is not None:
        right.u=saved

def eligible(oracle):
    from ghost_backend.compressed.regional_coefficients import PairedOracle
    from ghost_backend.compressed.coefficients import PairedNativeOracle
    native=(type(oracle) is PairedNativeOracle and
            all(source.kind=='dielectric' for source in oracle.oracles))
    return (type(oracle) is PairedOracle or native) and getattr(oracle,'partner_spool',None) is None

def prepare(oracle,targets):
    if len(targets)!=2 or not eligible(oracle):
        return False
    try:
        admit(2*CAP)
    except MemoryError:
        return False
    return True

@timed_stage('partner_pack')
def finish(left,right,late):
    # Both calibration and validation have finished. No partial reads.
    for a,b in zip(left.near,right.near,strict=True):
        left.checkpoint()
        try_store(a,b)
    blocks=[b.u for b in right.near if isinstance(b.u,Patch)]
    if not blocks:return
    left._cold_partner=ref(right)
    right._cold=True
    right.evidence.update(shared_blocks=len(blocks),
        saved_bytes=sum(t.nbytes-t.packed for t in blocks),
        logical_bytes=sum(t.nbytes for t in blocks))
    if right.evidence['saved_bytes']>=8*1024**2:
        from ghost_backend.execution.memory import release_free_heap
        release_free_heap()

@timed_stage('partner_restore')
def restore(op):
    if not getattr(op,'_cold',False):return
    # Never trust the compact object as the checksum authority. Keep the worker CRC.
    for row in op.near:
        if not isinstance(row.u,Patch):continue
        op.checkpoint()
        admit(row.u.nbytes*2)
        row.u=row.u.unpack()
        if row._checksum()!=row.checksum:
            raise OperatorIntegrityError('Shared TM block changed before use.')
    op.verify_integrity('after shared TM reload')
    op._cold=False

def before_rebuild(op):
    partner=getattr(op,'_cold_partner',lambda:None)()
    if partner is not None:restore(partner)
