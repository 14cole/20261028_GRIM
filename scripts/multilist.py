"""G2D-0032. Explicit experiments on single and paired in-memory assemblies only."""
import copy,sys,json,time,os
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from ghost_backend.compressed import hmatrix as hm

class Decline(Exception): pass
class StopProbe(BaseException): pass
ORIGINAL=hm.HMatrixOperator._validate
SAMPLE=hm._sample
BUILD=hm._assemble
MAKE=hm.BlockRow.__init__
LIMIT=hm.OPERATOR_ERROR_LIMIT
def select(op):
    # Attribute every failing physical and scaled row independently, including
    # tails in the denominator. Dense and near discrepancies cannot earn credit.
    selected={}
    floor=1.
    for j,pos in enumerate(op.sample_rows):
        if j%16==0: op.checkpoint()
        err=abs(op.sample_values[j]-op._get_positions(np.array([pos]),np.arange(op.n))[0])
        c=op.compression_columns
        for v,tail,norm in ((err,op.sample_tail[j],op.operator_norm),
                            (err*c,op.sample_tail[j]*max(c),op.compression_norm/op.compression_rows[pos])):
            total=v.sum()+tail
            if not (np.isfinite(total) and np.isfinite(norm) and norm>0):raise Decline('invalid')
            if total<=LIMIT*norm:continue
            parts=sorted(((float(v[b.columns].sum()),b) for b in op.far if b.start<=pos<b.stop),
                         key=lambda kv:-kv[0])
            covered=0.
            for amount,b in parts:
                if amount<=0:break
                selected[id(b)]=b
                if len(selected)>3:raise Decline('list cap')
                covered+=amount
                if covered>=.8*total and total-covered<.9*LIMIT*norm:break
            if covered<.8*total or total-covered>=.9*LIMIT*norm:raise Decline('not localized')
            floor=min(floor,float(covered/total))
    if not selected:raise Decline('no dominant rows')
    return list(selected.values()),floor

def recover(op,ev,cal,mode,count):
    if op.validation_seed is None:raise Decline('calibration')
    op.verify_integrity('before localization')
    start=time.perf_counter()
    with hm._cross_allocation(128*op.n+65536):
        blocks,coverage=select(op)
    entries=sum((b.stop-b.start)*len(b.columns) for b in blocks)
    ev.update(entries=int(entries),coverage=coverage,selected=[int(b.row) for b in blocks])
    if entries>(1 if mode=='entrycap' else 524288):raise Decline('entry cap')
    if mode=='single' and len(blocks)>1:raise Decline('single cap')
    if op.sample_values.size*3>2097152:raise Decline('audit cap')
    # Private draft with an independent storage ledger, reserved in full
    # against the same ceiling, no release credit for the old blocks.
    trial=copy.copy(op)
    trial.ledger=copy.copy(op.ledger)
    if mode=='lowram':trial.ledger.budget=trial.ledger.bytes+1
    added=sum(16*(b.stop-b.start)*len(b.columns)+b.columns.nbytes+b.offsets.nbytes for b in blocks)
    trial._reserve(added)
    trial.far=[b for b in op.far if b not in blocks]
    trial.dense_far=op.dense_far.copy()
    q=[]
    # Reserve work across fetch, draft norms/indices, and exact resampling.
    with hm._cross_allocation(96*entries+4*op.sample_values.nbytes+256*op.n+16*1024**2):
        for i,b in enumerate(blocks):
            if mode=='cancel' and i==1:raise InterruptedError('cancel during draft')
            fetch=hm._Fetcher(op.oracle,op.order,op.checkpoint,tail_rows=np.arange(b.start,b.stop))
            exact,=fetch(np.arange(b.start,b.stop),b.columns)
            if np.any(fetch.tails[0]):raise Decline('nonzero oracle tail')
            q.append((fetch.calls,fetch.entries))
            z=hm.BlockRow(b.row,b.start,b.stop,b.ranges,exact,None,2)
            if not np.array_equal(z.columns,b.columns):raise Decline('layout')
            trial.dense_far.append(z)
            trial.dense_far_rows+=1
        op.verify_integrity('before draft index')
        trial._block_layout=trial._layout()
        trial._index()
        trial._norms()
        trial.verify_integrity('after draft index')
        def assess(which):
            ORIGINAL(trial)
            ev.setdefault('checks',{})[which]=[trial.sampled_row_error,trial.scaled_sampled_row_error]
        assess('original')
        original_draw={k:getattr(op,k) for k in ('sample_rows','sample_values','sample_norm','sample_tail','validation_seed','sample_leaf_count','sampled_leaf_count')}
        f=hm._Fetcher(op.oracle,op.order,op.checkpoint,tail_rows=cal)
        trial.sample_rows=cal
        trial.sample_values,=f(cal,np.arange(op.n))
        trial.sample_tail=f.tails[0]
        q.append((f.calls,f.entries))
        trial.sample_norm=hm._sample_row_norm(trial.sample_values,trial.checkpoint)+trial.sample_tail
        assess('calibration')
        trial.calibration_error=trial.sampled_row_error
        trial.scaled_calibration_error=trial.scaled_sampled_row_error
        for seed in (1751,8147):
            assert op.validation_seed!=seed
            with patch.object(hm,'secrets',SimpleNamespace(randbits=lambda n:seed)):
                SAMPLE(op.oracle,[trial],q.append,validation=True)
            if mode=='holdout' and seed==8147:trial.sample_values[0,0]+=1.
            assess(str(seed))
        vars(trial).update(original_draw)
        assess('restored')
        if mode=='crc':trial.dense_far[-1].u[0,0]+=1.
        trial.verify_integrity('before release')
        op.verify_integrity('before publication')
        ev.update(extra=int(sum(x[1] for x in q)),reserve=int(trial.bytes-op.bytes),
                  elapsed=time.perf_counter()-start)
        for vec in q:count(vec)
        # Single target, private, still inside construction. Publish once.
        op.ledger.reserve(trial.bytes-op.bytes)
        trial.ledger=op.ledger
        op.__dict__=trial.__dict__
    ev['repaired']=True

def setup(mode,seed):
    hm.secrets=SimpleNamespace(randbits=lambda n:seed)
    log=[]
    ctx={}
    def build(oracle,targets):
        if getattr(oracle,'partner_spool',None) is not None:raise StopProbe('unsupported')
        events={id(t):dict(pol=t.oracle.pol,repaired=False,damaged=[]) for t in targets}
        log.extend(events.values())
        ctx.update(events=events,damaged=[])
        BUILD(oracle,targets)
    def sample(oracle,targets,count,*,validation=False):
        SAMPLE(oracle,targets,count,validation=validation)
        if not validation:ctx.update(cal=targets[0].sample_rows.copy(),count=count)
    def make(self,row,start,stop,ranges,u,v,kind=0):
        # Controlled input to worker checksum. Calibration rows untouched.
        # This simulates a biased low-rank fit, not post-checksum corruption.
        size={'plain':0,'four':4,'three':3}.get(mode,2)
        if kind==1 and v is not None and (int(row) in ctx['damaged'] or len(ctx['damaged'])<size):
            mask=~np.isin(np.arange(start,stop),ctx['cal'])
            u=u.copy()
            u[mask]*=1.+2.e-6
            if int(row) not in ctx['damaged']:ctx['damaged'].append(int(row))
        MAKE(self,row,start,stop,ranges,u,v,kind)
    def validate(op):
        try:ORIGINAL(op)
        except hm.HMatrixRejected:
            if op.validation_seed is None:raise
            ev=ctx['events'][id(op)]
            ev['damaged']=ctx['damaged']
            ev['initial']=[op.sampled_row_error,op.scaled_sampled_row_error]
            saved=(op._block_layout,op.bytes,op.ledger.bytes,op.sample_values.tobytes())
            try:
                recover(op,ev,ctx['cal'],mode,ctx['count'])
            except (Decline,MemoryError,InterruptedError,hm.HMatrixRejected,hm.OperatorIntegrityError) as ex:
                op.verify_integrity('rollback')
                assert saved==(op._block_layout,op.bytes,op.ledger.bytes,op.sample_values.tobytes())
                ev.update(rollback=True,stop=type(ex).__name__,why=str(ex)[:120])
                raise StopProbe from ex
    hm._sample=sample
    hm._assemble=build
    hm.BlockRow.__init__=make
    hm.HMatrixOperator._validate=validate
    return log

if __name__=='__main__':
    import sample as driver
    desc,arm,mode,fold,ref=sys.argv[1:]
    if mode!='dense':
        def install(lib,rule,seed):
            os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if arm=='W' else 'standard'
            return setup(mode,seed)
        driver.install=install
    try:driver.run(desc,arm,fold,mode,ref,'32')
    except StopProbe as e:
        # The outer caller expects a failed attempt, never numerical output.
        if e.__cause__ is None:raise
        t=e.__traceback__
        while t.tb_next:t=t.tb_next
        print(json.dumps(t.tb_frame.f_locals['ev'],allow_nan=False))
