"""Low-cost allocation witness for baseline attribution, no solver or sampled RSS mocks."""
import argparse, json, sys
from pathlib import Path
from contextlib import ExitStack
p=argparse.ArgumentParser()
p.add_argument('tree',type=Path)
args=p.parse_args()
sys.path.insert(0,str(args.tree/'tools/GHOST'))
import numpy as np
from ghost_backend.execution import dense_memory as dm, memory_budget as mb, options
from ghost_backend.twod import solver
from ghost_backend.linalg.residual_spool import ResidualSpool

MIB=2**20
n=2048
mat=16*n*n
spool=32*n*min(n,max(ResidualSpool.min_block_rows,ResidualSpool.block_bytes//(16*n)))
prior=np.ones(max(0,300*MIB-solver._process_rss_bytes()),dtype=np.uint8)
base=solver._process_rss_bytes()
grant=base+100*MIB+mat-16*MIB
with ExitStack() as s:
    s.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS,ram_budget_gib=grant/2**30)))
    s.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS,factorization='dense')))
    s.enter_context(options.memory_allocation_scope(grant/2**30,serial_result_allowance=True))
    ledger=s.enter_context(mb.scope())
    ledger.stable()
    mb.record_plan(dict(model=dm.MODEL,system_dofs=n,residual_storage='disk',angle_batch_size=1,
                        process_baseline_bytes=128*MIB,process_geometry_bytes=128*MIB,
                        residual_spool_workspace_bytes=spool))
    runtime=np.ones(100*MIB,dtype=np.uint8)
    info=dict(baseline_mib=ledger.baseline_rss/MIB,grant_mib=grant/MIB,live_before_mib=solver._process_rss_bytes()/MIB,
              matrix_mib=mat/MIB,min_workspace_mib=(64*MIB+n*dm.RHS_BYTES_PER_DOF+spool)/MIB)
    try:
        dm.admit_regional_matrices(n)
        info['preflight']='admitted'
    except MemoryError as e:
        info['preflight']=str(e)
    if info['preflight']=='admitted':
        matrix=np.ones((n,n),dtype=np.complex128,order='F')
        info['rss_after_matrix_mib']=solver._process_rss_bytes()/MIB
        try:
            dm.admit_spool(matrix)
            info['final_spool']='admitted'
        except MemoryError as e:
            info['final_spool']=str(e)
    print(json.dumps(info,indent=2))
