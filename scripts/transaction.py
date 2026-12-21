"""Paired research overlay. Run in a disposable interpreter, never in the product."""
import copy, json, sys, time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from cases import driver,cases
from screen36 import positions,rank,SAMPLE,hm
from probe import errors
from stripes import screen
from paired import recover, ORIG, require, LIMIT, ProbeStop
from census import inspect

# Read only the target list names for intentional injection experiments.
# The detector and the repair never receive this map.
def injected_map(path,kind):
    data=json.loads(path.read_text())
    a,b=data['ranges'][data['leaf']]
    lists=data['channels']['TM']['blocks']
    src=next(int(k) for k,v in lists.items() if v[0]<=a and b<=v[1])
    other=next(int(k) for k,v in lists.items() if v[1]<=a or v[0]>=b)
    base=hm.BlockRow.__init__
    cal=set(data['cal'])
    val=set(data['hold'])
    spare=set(data['extra'])
    tally=[]
    def make(block,row,start,stop,ranges,u,v,mode=0,**kw):
        label=kw.get('kind',mode)
        nodes=([src,other] if kind in ('conflict','hidden') else [other] if kind=='away' else [src])
        if label==0 and kind=='needle' and not tally:
            # Single unobserved near coefficient before establishing its hash.
            cols=np.concatenate([np.arange(i,j) for i,j in ranges])
            gen=np.random.default_rng(36091)
            watched=set(int(gen.choice(s)) for s in np.array_split(np.arange(data['n']),8))
            rr=next(i for i in range(start,stop) if i not in cal|val|spare)
            j=next(j for j,col in enumerate(cols) if col not in watched and col!=rr)
            u=u.copy()
            u[rr-start,j]+=1e-5*np.max(abs(u))
            tally.append([int(row),int(rr),int(cols[j])])
        if label==1 and v is not None and row in nodes and kind!='needle':
            all_rows=np.arange(start,stop)
            skip=cal.copy()
            if kind not in ('stockhit','conflict'):skip.update(val)
            if kind=='gap':skip.update(spare)
            mask=~np.isin(all_rows,list(skip))
            if kind=='tiny':
                one=np.flatnonzero(mask)[0]
                mask[:]=False
                mask[one]=True
            u=u.copy()
            u[mask]*=1+2.e-6
            tally.append([int(row),int(mask.sum())])
        base(block,row,start,stop,ranges,u,v,label)
    hm.BlockRow.__init__=make
    return tally

def transaction(oracle,ops,count,cal,extra,ev,fault,audit):
    a,b=ops
    require(a.ledger is b.ledger and len(ops)==2,'shared ledger needed')
    require(getattr(oracle,'partner_spool',None) is None,'spooling not supported')
    require(all(t.validation_seed==a.validation_seed for t in ops),'draw mismatch')
    original=[(t._block_layout,t.ledger.bytes,t.bytes) for t in ops]
    draft=[copy.copy(t) for t in ops]
    private=copy.copy(a.ledger)
    for t in draft:t.ledger=private
    if extra:
        ids,ref,tails=extra
        for t,x,tail in zip(draft,ref,tails):
            t.sample_rows=np.r_[t.sample_rows,ids]
            t.sample_values=np.vstack((t.sample_values,x))
            t.sample_tail=np.r_[t.sample_tail,tail]
            t.sample_norm=hm._sample_row_norm(t.sample_values,t.checkpoint)+t.sample_tail
    ev['failures']={}
    ev['initial']={}
    try:
        recover(oracle,draft,cal,count,ev,fault)
        # The extra rows are diagnostics. Restore original downstream sample
        # dimensions and explicitly re-validate. Preserve the holdout draw.
        for new,old in zip(draft,ops):
            for k in ('sample_rows','sample_values','sample_tail','sample_norm'):
                setattr(new,k,getattr(old,k))
            ORIG(new)
            new.verify_integrity('final handoff')
        if audit:inspect(oracle,ops,draft,ev)
        require(private.bytes-a.ledger.bytes==ev['bytes'],'inconsistent transaction')
    finally:
        for t,prior in zip(ops,original):
            t.verify_integrity('original still alive')
            assert prior==(t._block_layout,t.ledger.bytes,t.bytes)
        ev['original_intact']=True
    a.ledger.reserve(ev['bytes'])
    for new,old in zip(draft,ops):
        new.ledger=old.ledger
        old.__dict__=new.__dict__
    ev['committed']=True

def install(seed,policy,injection,case,root,fail,audit):
    hm.secrets=SimpleNamespace(randbits=lambda n:seed)
    events=[]
    if injection!='none':
        hits=injected_map(root/(case+'-list.json'),injection)
    else:hits=[]
    if policy=='stock':return events
    def sample(oracle,ops,count,*,validation=False):
        if not validation:return SAMPLE(oracle,ops,count)
        started=time.perf_counter()
        require(len(ops)==2 and not events,'one paired attempt')
        ev=dict(injected=hits)
        events.append(ev)
        n=ops[0].n
        with hm._cross_allocation(16*min(64*n,hm.VALIDATION_CHUNK_BYTES//16)*6+256*n):
            state=rank(ops) if policy!='columns' else dict(cal=ops[0].sample_rows.tolist())
        ev['rank_seconds']=time.perf_counter()-started
        SAMPLE(oracle,ops,count,validation=True)
        triggered=False
        for t in ops:
            try:ORIG(t)
            except hm.HMatrixRejected:triggered=True
        extra=None
        ev['initial_rejected']=triggered
        start=time.perf_counter()
        with hm._cross_allocation(16*8*n*10+512*n+4*ops[0].sample_values.nbytes):
            if not triggered:
                if policy=='columns':
                    idx=screen(oracle,ops,count,state,ev)
                    if not len(idx):
                        ev.update(triggered=False,probe_seconds=time.perf_counter()-start,rows=[])
                        return
                else:idx=positions(state,ops[0].sample_rows)
                fetch=hm._Fetcher(oracle,ops[0].order,ops[0].checkpoint,tail_rows=idx)
                values=fetch(idx,np.arange(n))
                count((fetch.calls,fetch.entries))
                scores=[float(errors(t,idx,x,y).max()) for t,x,y in zip(ops,values,fetch.tails)]
                ev.update(rows=idx.tolist(),scores=scores,leaf=state.get('leaf'))
                triggered=max(scores)>LIMIT
                extra=(idx,values,fetch.tails)
            ev['probe_seconds']=time.perf_counter()-start
            ev['triggered']=triggered
            if not triggered:return
            if policy=='fallback':raise hm.HMatrixRejected('supplemental holdout rejected')
            assert policy in ('repair','columns')
            try:transaction(oracle,ops,count,np.array(state['cal']),extra,ev,fail,audit)
            except (hm.HMatrixRejected,MemoryError,hm.OperatorIntegrityError,InterruptedError) as err:
                if not fail:raise
                ev['denied']=type(err).__name__
                ev['message']=str(err)[:135]
                raise ProbeStop from err
    hm._sample=sample
    return events

if __name__=='__main__':
    case,policy,inject,fault,mode,ref,root=sys.argv[1:]
    captured=[]
    def hook(lib,rule,seed):
        result=install(seed,policy,inject,case,Path(root),fault if fault!='ok' else '',mode=='audit')
        captured.append(result)
        return result
    if policy!='dense':driver.install=hook
    try:
        driver.run(cases[case],'dense' if policy=='dense' else 'stock',mode,
                   '-'.join([case,policy,inject,fault]),ref,'36')
    except ProbeStop:
        print(json.dumps(captured[0],default=int,allow_nan=False))
