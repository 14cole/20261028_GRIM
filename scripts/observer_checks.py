"""Deterministic simulation, no changes to any product files or policy functions."""
from spool_trace import *
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
import json,sys
from pathlib import Path

records=[]
events=[]
class MockOwner(NS):pass
owner=MockOwner(shared_process=False,baseline_private=100,last_process_sample=(60000,45000),
         last=dict(binding_constraint='live_commit_headroom',limits_gib={'live_commit_headroom':.00001},
                   available_commit_gib=.1,available_gib=9,owned_numeric_gib=0),
         worker_snapshot_complete=True,worker_ownership=(0.,0.),pending_construction_bytes=0)
plan=dict(residual_storage='disk',angle_batch_size=32,residual_spool_workspace_bytes=65536)
calls=[]
def build(*args,**kw):
    return np.empty((50,50),complex,order='F'),{}
def room(n):
    calls.append(n)
    return -782.
def reject(a):
    assert dm._spool_headroom(a.nbytes)==-782.
    if fault:raise fault
    return 41
def restore(f):
    if fault:raise fault
    return 42
def check(name,a,expected):
    before=len(calls)
    assert dm.admit_spool(a)==41
    ev=events[-1]
    assert len(calls)==before+1 and ev['net']==-782. and ev['overlap_bytes']==expected,(name,ev)
    records.append(name)
def construct(**kw):
    with patch.object(mb,'process_memory',side_effect=[(1100,1000),(49000,38000)]):
        return scatter.assemble_multi(**kw)[0]
def reinstate(a):
    return DenseFactor.restore_original(NS(_residual_spool=object(),_spooled_buffer=a))
fault=None
with patch.object(scatter,'assemble_multi',build),patch.object(dm,'admit_spool',reject),patch.object(dm,'_spool_headroom',room),patch.object(dm,'current',lambda n:plan),patch.object(mb,'current',lambda:owner),patch.object(dm,'factor_workspace',lambda n:150000),patch.object(DenseFactor,'restore_original',restore):
    with observe(events):
        a=construct()
        check('copy',a.copy(order='F'),None)
        check('view',a[:],None)
        check('destination',construct(destination=object()),None)
        check('owned',a,37000)
        assert reinstate(a)==42
        check('restored',a,37000)
        check('spent',a,None)
        a=construct()
        a.flags.writeable=False
        check('readonly',a,None)
        for key,val in [('shared_process',True),('worker_snapshot_complete',False),('worker_ownership',(1.,2.)),('pending_construction_bytes',1),('baseline_private',None),('last_process_sample',(15000,None))]:
            a=construct()
            with patch.object(owner,key,val):check(key,a,None)
        for key,val in [('available_commit_gib',None),('available_gib',None),('owned_numeric_gib',.02)]:
            with patch.dict(owner.last,{key:val}):check(key,construct(),None)
        with patch.object(mb,'process_memory',side_effect=OSError()):
            check('missing instrumentation',scatter.assemble_multi()[0],None)
        with patch.dict(owner.last,{},clear=True):
            assert dm.admit_spool(construct())==41 and events[-1]['incomplete']
            records.append('incomplete ledger')
        a=construct()
        with patch.object(mb,'current',return_value=MockOwner(**vars(owner))):check('wrong owner',a,None)
        for failure in [KeyboardInterrupt,MemoryError,InterruptedError]:
            for call in ['restore','admit']:
                a=construct()
                if call=='restore':check('prepare '+failure.__name__,a,37000)
                fault=failure('synthetic')
                try:
                    (reinstate if call=='restore' else dm.admit_spool)(a)
                except BaseException as e:
                    assert e is fault
                else:raise AssertionError()
                fault=None
                check('after failed '+call+' '+failure.__name__,a,None)
        try:
            with observe([]):raise AssertionError()
        except RuntimeError:records.append('nested observer blocked')
        before=len(events)
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert pool.submit(dm.admit_spool,construct()).result()==41
        assert len(events)==before
        records.append('foreign thread ignored')
    assert dm._spool_headroom is room and dm.admit_spool is reject and scatter.assemble_multi is build and DenseFactor.restore_original is restore
    try:
        with observe([]):raise KeyboardInterrupt()
    except KeyboardInterrupt:pass
    with observe(events):check('fresh after interrupt',construct(),37000)
print(len(records),'controls')
Path(sys.argv[1]).write_text(json.dumps(records,indent=1)+'\n')
