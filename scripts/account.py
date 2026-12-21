"""Recreate reported ledger inputs with Linux mock telemetry, never allocate a large buffer."""
from contextlib import ExitStack
import json,os,gc,itertools,copy
from pathlib import Path
from unittest.mock import patch
from ghost_backend.twod import solver as ss
from ghost_backend.execution import memory as mem
from ownership import *
N=22794
class Descriptor:
    nbytes=16*N*N
    def __len__(self):return N
mat=Descriptor()
need=1234161664
old_allow=-1182799053
needed=need-old_allow
rss=round(7.9590*G)
free=round(8.3923*G)
initial=round(10*(free+.125*G-rss-old_allow))
base=dict(model=dm.MODEL,system_dofs=N,process_baseline_bytes=128*1024**2,
          angle_batch_size=256,residual_storage='disk',residual_spool_workspace_bytes=32*N*64,
          phase_bytes=dict(factorization=9791972928,solve=9791972928,assembly=9300000000))
def check(owner,avail):
    owner.plan=copy.deepcopy(base)
    assert dm.factor_workspace(N)==need
    try:
        with patch.object(dm,'_spool_headroom',lambda _:avail):dm.admit_spool(mat)
        return owner.plan['angle_batch_size']
    except MemoryError:return 0
def case(key,growth=mat.nbytes,live=free,cap=12.,physical=12.,initial_commit=initial,peer=False,
         private=True,registered=0,worker=False,prior=0,pending=0,entry=True):
    before=round(.2*G)
    row=[before,before if entry else None,initial_commit,22.]
    lim={'explicit_ram_budget':12.,'scheduler_reservation':cap}
    class Registered:
        resident_bytes=registered
    with ExitStack() as stack:
        wrap=lambda a,b,f:stack.enter_context(patch.object(a,b,f))
        wrap(mb,'reservation_caps',lambda:lim)
        wrap(mb,'process_memory',lambda:tuple(row[:2]))
        wrap(ss,'_process_rss_bytes',lambda:row[0])
        wrap(ss,'_detect_available_gb',lambda:row[3])
        wrap(mem,'windows_available_commit_bytes',lambda:row[2])
        wrap(mem,'windows_system_commit',lambda:None)
        led=stack.enter_context(mb.scope())
        led.plan=copy.deepcopy(base)
        if peer:led.shared_process=True
        if registered: obj=Registered();led.register(obj)
        led.pending_construction_bytes=pending
        row[:]=[rss,before+growth if private else None,live,physical]
        old=dm._spool_headroom(mat.nbytes)
        if worker:led.worker_ownership=(0.,.01)
        new=bounded(led,old,mat.nbytes,before+prior)
        out=dict(case=key,old=old,new=new,added=new-old,binding=led.last['binding_constraint'],
                 old_width=check(led,old),new_width=check(led,new),private_growth=growth,
                 reserve=led.cohort['commit_reserve']*G,commit_free=live)
        assert old<=new<=old+max(0,min(mat.nbytes,growth-prior))+1
        if new>old:
            assert not peer and private and entry and not registered and not pending and not worker
            assert new<=live-out['reserve']+1
            assert new+rss<=min(12,cap,initial_commit/G*.9)*G+1
            assert out['binding']=='live_commit_headroom'
            assert out['new_width']>=out['old_width']
            if out['new_width']:
                assert new>=need-(256-out['new_width'])*N*192
        return out
def test():
    a=np.empty((256,256),complex,order='F')
    with mb.scope() as one:
        t=mark(a,one,0)
        assert identity(t,a,one)
        assert not identity(None,a,one)
        assert not identity(t,a.copy(order='F'),one)
        assert not identity(t,a,mb.MemoryBudget())
        tests=[a.T,a[:,:],np.empty((2,2),complex),np.empty((2,2),float,order='F'),
               np.zeros((3,2),complex,order='F'),np.zeros((0,0),complex)]
        for wrong in tests:assert not identity(mark(wrong,one,0),wrong,one)
        a.flags.writeable=False
        assert not identity(t,a,one)
        a.flags.writeable=True
        one.shared_process=True
        assert not identity(t,a,one)
        del tests,wrong,a
        gc.collect()
        assert t[0]() is None
    controls=dict(no_growth=dict(growth=0),nongrowth=dict(growth=-1),no_private=dict(private=False),
        no_entry=dict(entry=False),other_live=dict(registered=800000),pending=dict(pending=2000),
        worker=dict(worker=True),shared=dict(peer=True),prior_only=dict(prior=mat.nbytes),
        absent_live=dict(live=None),absent_initial=dict(initial_commit=None),
        blocked=dict(live=round(1.2*G)),low_phys=dict(physical=2.20),cap=dict(cap=7.8),
        unknown_phys=dict(physical=None),ample=dict(live=round(15*G)))
    rows=[case(k,**kw) for k,kw in controls.items()]
    for r in rows:assert r['new_width']==r['old_width'] and (r['added']==0 or (r['case'] in ('low_phys','cap') and r['new']<=0)),r
    boundary=[case('reported_model'),case('insufficient',growth=G),case('narrow',growth=2*G),
        case('byte_short',growth=needed-1),case('full_boundary',growth=needed),
        case('one_boundary',growth=needed-255*N*192),case('one_short',growth=needed-255*N*192-1)]
    assert abs(boundary[0]['old']-old_allow)<1
    assert [r['new_width'] for r in boundary]==[256,0,194,255,256,1,0],boundary
    grid=[case(str(i),growth=x,live=round(live*G),cap=cap,physical=ram)
        for i,(x,live,cap,ram) in enumerate(itertools.product([0,G,2*G,mat.nbytes,10*G],[1,2,3,6,8.3923,14],[6,8,8.5,9.2,12],[1.5,2.5,6,15]))]
    for r in boundary:print(r['case'],r['old'],r['new'],r['old_width'],r['new_width'])
    summary=dict(initial_model=initial,assumed_rss=rss,needed=need,credit_for_full=needed,
                cases=rows+boundary,grid=len(grid),wider=sum(v['new_width']>v['old_width'] for v in grid),
                denied=sum(not v['new_width'] for v in grid),still_full=sum(v['old_width']==256 for v in grid))
    print(len(grid),summary['wider'],summary['denied'])
    Path(os.environ['V'],'account.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':test()
