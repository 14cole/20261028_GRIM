"""Deterministically enroll a second request between the exclusive gate's ownership check and OS sample."""
import sys
from pathlib import Path
from contextlib import ExitStack
from contextvars import Context
from unittest.mock import patch
sys.path.insert(0,str(Path(sys.argv[1])/'tools/GHOST'))
from ghost_backend.execution import dense_memory as dm, memory, memory_budget as mb, options
from ghost_backend.twod import solver
MiB=2**20
cap=445*MiB
rss=280*MiB
other=Context()
other_stack=None
n=2048
reads=0
def enrol():
    st=ExitStack()
    st.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS,ram_budget_gib=0.3)))
    ledger=st.enter_context(mb.scope(wanted_gib=.3));ledger.stable()
    return st
def spool_read():
    global reads, rss, other_stack
    reads+=1
    if reads==2:
        other_stack=other.run(enrol)
        rss+=100*MiB
    return rss
with ExitStack() as st:
    st.enter_context(patch.object(mb,'process_memory',side_effect=lambda:(rss,None)))
    st.enter_context(patch.object(solver,'_process_rss_bytes',side_effect=spool_read))
    st.enter_context(patch.object(solver,'_detect_available_gb',return_value=8.))
    st.enter_context(patch.object(memory,'windows_system_commit',return_value=None))
    st.enter_context(patch.object(memory,'windows_available_commit_bytes',return_value=None))
    st.enter_context(patch.object(memory,'release_free_heap'))
    st.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS,ram_budget_gib=cap/2**30)))
    st.enter_context(options.memory_allocation_scope(cap/2**30,serial_result_allowance=True))
    ledger=st.enter_context(mb.scope());ledger.stable()
    mb.record_plan(dict(model=dm.MODEL,system_dofs=n,residual_storage='disk',angle_batch_size=1,process_baseline_bytes=128*MiB,process_geometry_bytes=128*MiB,residual_spool_workspace_bytes=8*MiB))
    rss=355*MiB
    try: dm.admit_regional_matrices(n); print('admitted')
    except MemoryError as e: print(str(e))
    print('peer joined during raw RSS sample:',ledger.shared_process,'raw RSS reads:',reads,'request-owned preflight checks:',[e['admitted'] for e in ledger.events])
    if other_stack:other.run(other_stack.close)
