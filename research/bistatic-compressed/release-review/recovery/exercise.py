"""Controlled public-runner failures with real subprocesses, numerical factors and recovery IO.
Run with a path to a product checkout and a new output directory."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from itertools import product
import json
import os
import sys
import threading
from unittest.mock import patch

for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from faults import fail_one

def main(tree,out):
    sys.path.insert(0,str(tree.resolve()/'tools'/'GHOST'))
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.execution.fresh_sweep import run_fresh
    import ghost_backend.execution.frequency_sweep as pool
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey as survey
    import ghost_backend.compressed.factor as factor
    from ghost_backend.linalg.hierarchical import HierarchicalRejected
    from ghost_backend.io.grim import load_grim_npz
    out.mkdir(parents=True,exist_ok=True)
    f = [1.15, .95, 1.05, 1.19]
    inc = [33., -7., 45., 0.]
    obs = [-15., 109., 3.5, -66., -7.]
    source = tree.resolve()/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snap,base=load_geometry_snapshot(str(source), {})
    for seg in snap['segments']:
        seg['properties'][1]='12'
    opts = dict(automatic_run('bistatic')['execution_options'],basis_order=2,mesh_grading=False,
                assembly_threads=1,blas_threads=1,ram_budget_gib=4.,factorization='compressed')
    args = dict(frequencies_ghz=f,incidence_angles_deg=inc,observation_angles_deg=obs,
                geometry_snapshot=snap,geometry_units='meters',material_base_dir=base)
    with compact_samples(), cpu_allocation_scope(2):
        ref=run_fresh(survey,args,dict(opts,factorization='dense'),'double',False,frequency_workers=1)
    def grid(result,freqs):
        fields={}
        for p,rows in result['co_solved_samples'].items():
            expected=list(product(freqs,inc,obs))
            assert [(r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg']) for r in rows]==expected
            fields[p]=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows]).reshape(len(freqs),len(inc),len(obs))
        return fields
    dense = grid(ref,f)
    def verify(rec, freqs):
        got=grid(rec.result(),freqs)
        err={}
        for p in ['VV','HH']:
            expected=dense[p][[f.index(v) for v in freqs]]
            err[p]=float(np.max(abs(got[p]-expected))/np.max(abs(expected)))
            assert err[p]<1e-8
        seen=[]
        for path in sorted((rec.directory/'completed').glob('*.grim')):
            with load_grim_npz(path) as z:
                freq=float(z['frequencies'][0]); assert freq in freqs
                assert np.array_equal(z['azimuths'], sorted(obs))
                assert np.isfinite(z['rcs_amp_real']).all()
                seen.append(freq)
        assert all(seen.count(freq)==len(inc) for freq in freqs),(seen,freqs)
        return err
    results={}
    for case,workers in [('worker-deferral',2),('serial-cancel',1),('pooled-cancel',2),('mid-channel-cancel',1),('before-start-cancel',2),('iterative-failure',1)]:
        d=out/case
        d.mkdir(exist_ok=True)
        rec=RecoveryRun.create(d,args,opts,'double',False,source_path=str(source))
        events=[]
        stop=threading.Event()
        if case=='before-start-cancel':
            stop.set()
        def complete(freq,r):
            events.append(dict(freq=freq,worker=r is None))
            if case in ('serial-cancel','pooled-cancel'):
                stop.set()
        interrupts=[]
        def progress(done,total,message):
            if case=='mid-channel-cancel' and events and message.startswith('HH: Bistatic ') and not stop.is_set():
                interrupts.append(dict(done=done,total=total,message=message))
                stop.set()
        iterations=[]
        with ExitStack() as s:
            s.enter_context(cpu_allocation_scope(2));s.enter_context(compact_samples())
            if case=='worker-deferral':
                s.enter_context(patch.object(pool,'_compute', fail_one))
            if case=='iterative-failure':
                # The first frequency is intact. At later frequencies replace only the iterate,
                # and set the stock GMRES cap to zero to exercise its real rejection logic.
                original=factor.CompressedFactor._refine
                def fail_refine(self,b,trans):
                    if not events:
                        return original(self,b,trans)
                    iterations.append([str(self.label),int(b.shape[1]),int(trans)])
                    return self._gmres(b,np.zeros_like(b),trans),None
                s.enter_context(patch.object(factor.CompressedFactor,'_refine',fail_refine))
                s.enter_context(patch.object(factor,'GMRES_ITERATION_CAP',0))
            try:
                result=run_fresh(survey,dict(args,abort_event=stop,progress_callback=progress),opts,'double',False,frequency_workers=workers,
                                 recovery=rec,on_frequency_complete=complete)
                caught=None
            except (HierarchicalRejected, InterruptedError) as exc:
                caught=dict(error=type(exc).__name__,message=str(exc))
        reopened=RecoveryRun.open(rec.directory)
        done=reopened.completed()
        row=dict(events=events,completed=done,state=reopened.manifest['state'],exception=caught)
        if done:
            row['error_against_dense']=verify(reopened,done)
        if case=='worker-deferral':
            assert not caught and done==f and row['state']=='completed',row
            diag=result['metadata']['frequency_execution']
            assert diag['maximum_active_workers']==2 and diag['units_deferred_for_memory']==1,diag
            assert diag['units_lost_to_worker_failure']==0
            assert diag['memory_deferrals']==[dict(frequency_ghz=1.15,error='MemoryError',message='TEST: injected exhausted Compressed worker grant')]
            assert len(events)==len(f) and sorted([e['freq'] for e in events if not e['worker']])==[1.15]
            assert reopened.result()['metadata']['frequency_execution']==diag
            row['memory_deferrals']=diag['memory_deferrals']
        elif 'cancel' in case:
            assert row['state']=='interrupted' and caught['error']=='InterruptedError'
            if case=='mid-channel-cancel':
                assert len(interrupts)==1
                row['interruption_point']=interrupts[0]
            if case=='before-start-cancel':
                assert done==[] and events==[]
            else:
                assert 0<len(done)<len(f) and reopened.result()['metadata']['partial_result']
                if workers==1:
                    assert done==f[:1]
        else:
            assert done==f[:1] and caught['error']=='HierarchicalRejected' and 'GMRES did not converge' in caught['message'] and row['state']=='failed' and iterations,row
            assert 'Select Dense to retry this specified bistatic mesh.' in caught['message'] and 'Automatic' not in caught['message']
            row['gmres_injections']=iterations
            assert reopened.result()['metadata']['partial_result']
        results[case]=row
        (out/'summary.json').write_text(json.dumps(results,indent=2)+'\n')
        print(case,row,flush=True)
if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('tree',type=Path);parser.add_argument('output',type=Path)
    p=parser.parse_args(); main(p.tree,p.output)
