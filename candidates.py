"""Process-local experiments for G2D-0054. No production settings are mutated."""
import numpy as np
from ghost_backend.compressed import hmatrix as h
from ghost_backend.compressed.coefficients import PairedNativeOracle
from ghost_backend.twod.assembly.compact import CompactOperator
from ghost_backend.twod import operators as op
from threading import Lock
_lock=Lock()
events=dict(chunks=0,shared=0,lists=0,initial=0,stock_initial=0)
def record(**stats):
    with _lock:
        for k,v in stats.items():events[k]=events.get(k,0)+int(v)
old_query=PairedNativeOracle.get_with_error
old_fit=h.cross_approximation

def share(self, rows, cols):
    a,b=self.oracles
    if (a.kind!='sheet' or b.kind!='sheet' or a.mesh is not b.mesh or
        a.pol!='TE' or b.pol!='TM' or a.combination is not None or b.combination is not None or
        a.k0!=b.k0 or not (a.obs_order==a.src_order==b.obs_order==b.src_order==8)
        or len(rows)==0 or len(cols)==0 or 24*len(rows)*len(cols)>16*1024**2 or
        op.mesh_degree(a.mesh)!=1):
        return old_query(self,rows,cols)
    rows=CompactOperator._ids(rows,a.n)
    cols=CompactOperator._ids(cols,a.n)
    empty=CompactOperator(a.n,[],[])
    s,w=[CompactOperator(a.n,rows,cols) for _ in range(2)]
    op._assemble_multi(a.mesh,a.k0,True,[None],obs_order=8,src_order=8,
        compute_single_layer=True,compute_double_layer=False,output_node_ids_many=[(rows,cols)],
        operator_outputs=[(s,empty)],additional_operator_outputs=[(empty,w)],prepared_geometry=a.geometry)
    # Let both original laws apply their own endpoints and impedance matrices.
    common=(complex(a.k0),rows.tobytes(),cols.tobytes(),None)
    a.query_cache={('W',)+common:w.values}
    b.query_cache={('S',)+common:s.values}
    try:
        results=[o.get_with_error(rows,cols) for o in (a,b)]
        if len(a.query_cache)!=1 or len(b.query_cache)!=1:raise AssertionError('cache mismatch')
    finally:
        a.query_cache=b.query_cache=None
    record(chunks=1,shared=len(rows)*len(cols))
    return results

def adjacent(m,count):
    """Adjacent columns in the geometric order, one pair per equally spaced stratum."""
    if count>=m or count<4:return h._spread(count,m)
    n=count//2
    first=np.rint(np.linspace(0,m-2-(count%2),n)).astype(np.int64)
    ids=np.column_stack((first,first+1)).ravel()
    if count%2:ids=np.append(ids,m-1)
    assert len(ids)==count and np.all(np.diff(ids)>0) and ids[-1]<m
    return ids

def install(variant):
    if variant in ('joint','dual','together'):activate_joint(variant)
    if variant in ('fuse','combo'):PairedNativeOracle.get_with_error=share
    if variant not in ('lean','adj'):return
    def fit(rows,cols,shape,tolerance,start_rank,rng,*args,**kw):
        m,n=shape
        if kw.get('initial_rows') is None:
            budget=h._initial_count(m,start_rank)
            take=min(budget,max(12,int(1.10*start_rank)+10)) if variant=='lean' else budget
            kw['initial_rows']=adjacent(m,take) if variant=='adj' else h._spread(take,m)
            record(lists=1,initial=take,stock_initial=budget)
        return old_fit(rows,cols,shape,tolerance,start_rank,rng,*args,**kw)
    h.cross_approximation=fit

def activate_joint(variant):
    """Research dispatch only for the paired hierarchical plan, never for independent or tiled plans."""
    from ghost_backend.twod import solver
    from ghost_backend.twod.assembly.session import current_session
    from ghost_backend.execution.memory_budget import current
    from ghost_backend.compressed import runtime
    orig_build=solver._build_linear_coupled_infos
    def prepare(mesh,mats,freq,channel,k0):
        info=orig_build(mesh,mats,freq,channel,k0)
        session=current_session()
        if (channel=='TE' and session is not None and session.copolarized and
            solver._is_all_sheet(info) and op.mesh_degree(mesh)==1 and session.compressed_partner is None):
            session.research_partner=(mesh,orig_build(mesh,mats,freq,'TM',k0))
        return info
    original=runtime.native
    def run(mesh,infos,pol,k0,kind,*args,**kwargs):
        session=current_session()
        partner=getattr(session,'research_partner',None)
        if pol=='TE' and kind=='sheet' and partner is not None and partner[0] is mesh:
            ledger=current()
            plan=ledger.plan if ledger else None
            if (plan and plan.get('model')=='compressed_hmatrix_v2' and plan.get('system_dofs')==len(mesh.nodes)
                and plan.get('paired_assembly') and runtime.hierarchical_selected(len(mesh.nodes))):
                session.compressed_partner=partner
                record(attempts=1)
            else:
                record(declined=1)
        return original(mesh,infos,pol,k0,kind,*args,**kwargs)
    solver._build_linear_coupled_infos=prepare
    runtime.native=run
    if variant!='joint':PairedNativeOracle.get_with_error=share
