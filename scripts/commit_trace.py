"""Offline byte model. No real solver run, RAM override or desktop action."""
import sys,json,math,copy,itertools
from pathlib import Path
from unittest.mock import patch
from ghost_backend.execution import dense_memory as dm
GiB=1<<30
N=22794
def template():
    return dict(model=dm.MODEL,system_dofs=N,process_baseline_bytes=128<<20,
                angle_batch_size=256,residual_storage='disk',residual_spool_workspace_bytes=32*N*64,
                phase_bytes=dict(factorization=9791972928,solve=9791972928,assembly=9300000000))
class SizeOnly:
    nbytes=16*N*N
    def __len__(self):return N
operand=SizeOnly()
grant0=-1026377318.4
rss=8518688768
paid=128<<20
need=1234161664
first=math.ceil(need-grant0)
per_rhs=192*N
assert first==2260538983
pages=8313057280
assert 2029555*4096==pages==operand.nbytes-5696
assert abs((rss+grant0)/GiB-6.977759)<=.5e-6
def test_width(net):
    """Replay stock admit_spool with only a size descriptor and an isolated phase plan."""
    plan=template()
    with patch.object(dm,'current',lambda n:plan),patch.object(dm,'_spool_headroom',lambda _:net):
        assert dm.factor_workspace(N)==need
        try:dm.admit_spool(operand)
        except MemoryError:got=0
        else:got=plan['angle_batch_size']
    expected=max(0,min(256,(math.floor(net)-(need-256*per_rhs))//per_rhs))
    assert got==expected
    return got

def replay(name,*,coverage=pages,entry=256413696,live=8970264576,private_at_alloc=None,
           ram=12*GiB,physical=int(16.100194*GiB),scheduler=12*GiB,resident=rss,net=grant0,
           registered=0,peers=False,worker=False,pending=False,owned=True,complete=True,
           same=True,disk=True,private_counter=True,guard='conditional'):
    old=min(net,ram-resident,physical-resident,scheduler-resident)
    authorized=False
    eligible=(not registered and not peers and not worker and not pending and owned and complete
        and same and disk and private_counter and old==net
        and all(type(v) is int and v>0 for v in (entry,live,coverage))
        and coverage<=min(live,operand.nbytes) and entry>=paid)
    verified=0
    if eligible:
        # Conditional bound if the counters cover the SAME process, time interval
        # and committed bytes. Charge all entry private bytes against the page count.
        # An unknown pre-allocation counter blocks the strict research scenario.
        if private_at_alloc is not None and type(private_at_alloc) is int and private_at_alloc>0:
            authorized=True
            prior=max(private_at_alloc,entry)
        elif guard=='conditional':
            authorized=True
            prior=entry
        if authorized:
            verified=max(0,min(coverage-prior,live-prior,operand.nbytes))
    # Separate bound on free commit after reserves, excluding any paid interpreter allowance.
    free_net=max(0,net+resident-paid)
    new=max(old,min(net+verified,free_net,ram-resident,physical-resident,scheduler-resident))
    assert old<=new<=old+verified+.0001
    if new>old:
        assert authorized and new<=free_net and new+resident<=min(ram,scheduler,physical)
    out=dict(name=name,net=old,pre=test_width(old),overlap_bound=verified,added=new-old,
             revised_net=new,width=test_width(new),page_bytes=coverage)
    assert out['width']>=out['pre']
    return out

def main(path):
    examples=[replay('reported, strict missing allocation counter',guard='strict'),
              replay('conditional entry-only bound'),replay('one GiB at allocation',private_at_alloc=GiB,guard='strict'),
              replay('five GiB at allocation',private_at_alloc=5*GiB,guard='strict'),
              replay('six GiB at allocation',private_at_alloc=6*GiB,guard='strict'),
              replay('eight GiB at allocation',private_at_alloc=8*GiB,guard='strict'),
              replay('narrowed scheduler',scheduler=10*GiB),
              replay('independent physical ceiling',physical=rss+300000000)]
    for width in (1,2,64,128,255,256):
        minimum=math.ceil(need-(256-width)*per_rhs-grant0)
        for k in (-1,0):
            r=replay(f'{width} columns edge {k:+}',private_at_alloc=pages-minimum-k,guard='strict')
            assert r['width']==width+k
            examples.append(r)
    guards=dict(registered={'registered':1},peers={'peers':True},workers={'worker':True},
                pending={'pending':True},aliased={'owned':False},gaps={'complete':False},
                mismatch={'same':False},ram_only={'disk':False},private_probe={'private_counter':False},
                unknown_entry={'entry':None},unknown_live={'live':None},no_pages={'coverage':None},
                incomplete={'coverage':0},unphysical={'coverage':operand.nbytes+1},
                smaller_private={'live':pages-1},cap={'ram':6*GiB},scheduler={'scheduler':6*GiB},
                other_limit={'physical':6*GiB},baseline={'entry':paid-1})
    for name,kw in guards.items():
        r=replay(name,private_at_alloc=GiB,guard='strict',**kw)
        assert r['added']==0 and r['width']==r['pre']==0
        examples.append(r)
    tally={'cases':0,'same':0,'narrow':0,'full':0}
    for net,ram,scheduler,physical,prior in itertools.product(
            [grant0,-4000000000.,-50000000.,200000000.,need-1,need,2*GiB],
            [9*GiB,12*GiB],[6*GiB,8*GiB,9*GiB,10*GiB,12*GiB],
            [rss-1,rss+1,rss+need-1,rss+need,16*GiB],
            [None,GiB,5*GiB,6*GiB,8*GiB]):
        v=replay('grid',net=net,ram=ram,scheduler=scheduler,physical=physical,private_at_alloc=prior,guard='strict')
        tally['cases']+=1
        tally['same' if v['width']==v['pre'] else 'full' if v['width']==256 else 'narrow']+=1
    print(tally,examples[:2])
    Path(path).write_text(json.dumps(dict(workspace=need,full_shortfall=first,
        one_shortfall=math.ceil(need-255*per_rhs-grant0),largest_prior_for_full=pages-first,
        prior_original_shortfall=2416960717,grid=tally,guards=len(guards),cases=examples),indent=1)+'\n')
if __name__=='__main__':main(sys.argv[1])
