"""Research hook. Recover one shared list before release of two paired operators."""
import copy,time,sys,json,hashlib,resource
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from screen import request,hm
from multilist import select,Decline
from validate import compare
SEED=1108550776434041670
ORIG=hm.HMatrixOperator._validate
SAMPLE=hm._sample
BUILD=hm._assemble
LIMIT=hm.OPERATOR_ERROR_LIMIT
def require(ok,msg):
    if not ok:raise hm.HMatrixRejected(msg)
def errors(t):
    return [float(t.sampled_row_error),float(t.scaled_sampled_row_error)]
def plan(ops,log):
    nodes=set()
    for t in ops:
        t.verify_integrity('before paired repair')
        try:ORIG(t)
        except hm.HMatrixRejected:
            try:chosen,coverage=select(t)
            except Decline as ex:raise hm.HMatrixRejected('incomplete attribution') from ex
            log['failures'][t.oracle.pol]=[errors(t),coverage]
            nodes.update(int(b.row) for b in chosen)
        log['initial'][t.oracle.pol]=errors(t)
    require(len(nodes)==1,'need exactly one shared list')
    k,=nodes
    blocks=[]
    for t in ops:
        found=[b for b in t.far if b.row==k]
        require(len(found)==1,'no matching low rank partner')
        blocks.append(found[0])
    a,b=blocks
    require(a.start==b.start and a.stop==b.stop and a.ranges==b.ranges and
            np.array_equal(a.columns,b.columns) and np.array_equal(ops[0].order,ops[1].order),'partner layout mismatch')
    log.update(node=k,start=int(a.start),stop=int(a.stop),columns=len(a.columns),
               ranks=[v.rank for v in blocks])
    return blocks

def recover(oracle,ops,cal,count,event,fault):
    start=time.perf_counter()
    first,second=ops
    require(first.ledger is second.ledger and first.validation_seed==second.validation_seed and
            np.array_equal(first.sample_rows,second.sample_rows),'unshared operator')
    n=first.n
    with hm._cross_allocation(192*n+65536):
        blocks=plan(ops,event)
    a=blocks[0]
    rows=np.arange(a.start,a.stop)
    entries=len(rows)*len(a.columns)
    event['entries']=entries
    require(entries<=524288 and fault!='cap','one-list cap')
    require(3*first.sample_values.size<=12*1024**2,'holdout query cap')
    cost=2*(16*entries+a.columns.nbytes+a.offsets.nbytes)
    ledger=copy.copy(first.ledger)
    if fault=='storage':ledger.budget=ledger.bytes+cost-1
    ledger.reserve(cost)
    new=[copy.copy(t) for t in ops]
    q=[]
    # No release credit for old blocks. All drafts use a single private ledger.
    with hm._cross_allocation(160*entries+6*first.sample_values.nbytes+512*n+32*1024**2):
        fetch=hm._Fetcher(oracle,first.order,first.checkpoint,tail_rows=rows)
        exact=fetch(rows,a.columns)
        require(len(exact)==2 and all(not np.any(v) for v in fetch.tails),'nonzero tails')
        q.append((fetch.calls,fetch.entries))
        for i,(d,old,x) in enumerate(zip(new,blocks,exact)):
            z=hm.BlockRow(old.row,old.start,old.stop,old.ranges,x,None,2)
            require(np.array_equal(z.columns,old.columns),'list columns changed')
            d.far=[b for b in d.far if b is not old]
            d.dense_far=d.dense_far+[z]
            d.dense_far_rows+=1
            d.ledger=ledger
            d.bytes+=z.nbytes
            d._block_layout=d._layout()
            d._index()
            if i==0 and fault=='cancel':raise InterruptedError('injected between drafts')
            d._norms()
            d.verify_integrity('after paired index')
        def validate(key):
            event[key]={}
            for d in new:
                ORIG(d)
                event[key][d.oracle.pol]=errors(d)
        validate('trigger')
        # Re-fetch the actual original calibration row IDs in both channels.
        f=hm._Fetcher(oracle,first.order,first.checkpoint,tail_rows=cal)
        values=f(cal,np.arange(n))
        q.append((f.calls,f.entries))
        for d,x,tail in zip(new,values,f.tails):
            d.sample_rows=cal
            d.sample_values=x
            d.sample_tail=tail
            d.sample_norm=hm._sample_row_norm(x,d.checkpoint)+tail
        validate('calibration')
        for d in new:
            d.calibration_error,d.scaled_calibration_error=errors(d)
        for seed in (1751,8147):
            require(first.validation_seed!=seed,'duplicate validation draw')
            with patch.object(hm,'secrets',SimpleNamespace(randbits=lambda n:seed)):
                SAMPLE(oracle,new,q.append,validation=True)
            if fault=='probe' and seed==8147:new[1].sample_values[0,0]+=1
            validate(str(seed))
        del values
        for d,o in zip(new,ops):
            for label in ('sample_rows','sample_values','sample_tail','sample_norm','validation_seed','sample_leaf_count','sampled_leaf_count'):
                setattr(d,label,getattr(o,label))
        validate('restored')
        if fault=='crc':new[1].dense_far[-1].u[0,0]+=1
        for t in [*new,*ops]:t.verify_integrity('before paired publication')
        delta=ledger.bytes-first.ledger.bytes
        require(delta==sum(x.bytes-y.bytes for x,y in zip(new,ops)) and delta>=cost,'ledger mismatch')
        for pair in q:count(pair)
        event.update(total_entries=sum(v[1] for v in q),bytes=delta,payload=cost-sum(b.nbytes for b in blocks))
        # Construction has no readers. An interrupted construction never returns a pair.
        first.ledger.reserve(delta)
        for d,o in zip(new,ops):
            d.ledger=o.ledger
            o.__dict__=d.__dict__
    event['elapsed']=time.perf_counter()-start

class ProbeStop(BaseException):pass
def install(events,seed=SEED,fault='',observer=None):
    state={'attempted':False}
    arch=hm.BlockRow.__init__
    hm.secrets=SimpleNamespace(randbits=lambda n:seed)
    def build(oracle,targets):
        state.update(oracle=oracle,ops=targets)
        BUILD(oracle,targets)
    def sample(oracle,targets,count,*,validation=False):
        SAMPLE(oracle,targets,count,validation=validation)
        if not validation:state.update(cal=targets[0].sample_rows.copy(),count=count)
    def validate(t):
        try:return ORIG(t)
        except hm.HMatrixRejected:
            oracle,ops=state['oracle'],state['ops']
            if (state['attempted'] or len(ops)!=2 or t.validation_seed is None or
                    getattr(oracle,'partner_spool',None) is not None):raise
            state['attempted']=True
            ev=dict(trigger_channel=t.oracle.pol,failures={},initial={})
            events.append(ev)
            before=[copy.copy(o) for o in ops] if observer else None
            original=[(o.bytes,o.ledger.bytes,o._block_layout) for o in ops]
            try:
                recover(oracle,ops,state['cal'],state['count'],ev,fault)
            except (hm.HMatrixRejected,hm.OperatorIntegrityError,InterruptedError,MemoryError) as ex:
                if not fault:raise
                for o,b in zip(ops,original):
                    o.verify_integrity('abandoned paired transaction')
                    assert (o.bytes,o.ledger.bytes,o._block_layout)==b
                ev.update(stop=type(ex).__name__,intact=True)
                raise ProbeStop from ex
            if observer:observer(oracle,before,ops,ev)
    hm._assemble=build
    hm._sample=sample
    hm.HMatrixOperator._validate=validate
    return state

def full_size(destination,control,threads,observer=None):
    log=dict(events=[],threads=threads)
    install(log['events'],observer=observer)
    start=time.perf_counter()
    res=request(8,threads)
    elapsed=time.perf_counter()-start
    m=res['metadata']
    a=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in res['samples']]).reshape(361,2)
    digest=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
    log.update(seconds=elapsed,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
               backend=m['linear_backend'],gate=m['quality_gate']['passed'],condition=m['condition_est_max'],
               stages=m['runtime_profile']['stage_seconds'],fields=digest(a),n=m['dense_largest_system'],
               comparisons={},operators=[{k:t['compressed'].get(k) for k in ('max_rank','retained_bytes','geometry_coefficients','tolerance')} for t in m.get('compressed_factors',[])])
    for name in ('air-control','air-repair'):
        path=Path(control)/(name+'.npy')
        if path.exists():
            ref=np.load(path,allow_pickle=False)
            assert digest(ref)==json.loads(path.with_suffix('.json').read_text())['fields']
            log['comparisons'][name]=dict(hash=digest(ref),**compare(a,ref))
    Path(destination).write_text(json.dumps(log,indent=1,default=int,allow_nan=False)+'\n')
    print(elapsed,log['backend'],log['gate'],log['comparisons'],flush=True)
if __name__=='__main__':full_size(sys.argv[1],sys.argv[2],int(sys.argv[3]))
