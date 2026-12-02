"""Run the production fixed-mesh survey. All wrappers return production values."""
import time
start=time.perf_counter()
import hashlib, json, os, sys, threading, resource, traceback
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

root, g, prefix = map(Path, sys.argv[1:4])
backend = sys.argv[4] if len(sys.argv)>4 else 'compressed'
root=root.resolve();sys.path.insert(0,str(root/'tools'/'GHOST'))
import numpy as np
import psutil
from ghost_backend.compressed import coefficients, tile_processes
from ghost_backend.execution.options import execution_scope, EFFICIENT_DEFAULTS, effective_assembly_threads
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from ghost_backend.twod.assembly import native
from ghost_backend.twod.assembly.native import far,near,table

counts=defaultdict(Counter); pre=coefficients.NativeOracle.prepare_columns; prim=coefficients.NativeOracle.primitive; tile=tile_processes.prepare
def count_primitive(self,*args,**kwargs):
    counts[self.pol]['primitive_requests']+=1
    return prim(self,*args,**kwargs)
def count_prepared(self,cols):
    state=counts[self.pol]
    state['requests']+=1
    before=state['primitive_requests']
    value=pre(self,cols)
    if state['primitive_requests']>before:state['builds']+=1
    else:state['hits']+=1
    return value
preps=[]
def count_prepare(oracle,operators):
    value=tile(oracle,operators)
    grp=len(operators[0].groups)
    preps.append(dict(pol=getattr(oracle,'pol',None),oracle=type(oracle).__name__,unknowns=oracle.n,
        groups=grp, eligible_if_process_capable=tile_processes.eligible_workers(effective_assembly_threads(),grp,True),
        process_capable=getattr(oracle,'process_tiles',False),processes=value[0]))
    return value

native_calls=Counter()
def count(f,tag):
    def call(*args,**kwargs):
        v=f(*args,**kwargs)
        if v is not None:native_calls[tag]+=1
        return v
    return call

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
libs={k:dict(loaded=(f() is not None),sha256=digest(Path(native.library_path(k)))) for k,f in [('near',near._dll),('far',far.library),('table',table.library)]}
stop=threading.Event();pids=set(); rss_samples=[]; proc=psutil.Process()
def observe():
    while not stop.is_set():
        kids=proc.children(recursive=True)
        for k in kids:pids.add(k.pid)
        rss_samples.append([round(time.perf_counter()-start,3),sum(p.memory_info().rss for p in [proc,*kids] if p.is_running())])
        stop.wait(.10)

monitor=threading.Thread(target=observe);monitor.start()
meta=dict(backend_requested=backend,platform=sys.platform,cpu_affinity=sorted(os.sched_getaffinity(0)),pid=os.getpid(),
    fixture=g.name,fixture_sha256=digest(g),backend_file_sha256=digest(root/'tools/GHOST/ghost_backend/compressed/coefficients.py'),
    tile_processes_env=os.environ.get('GHOST_TILE_PROCESSES'),libs=libs)
try:
    with ExitStack() as st:
        for owner,attr,f in [(coefficients.NativeOracle,'prepare_columns',count_prepared),(coefficients.NativeOracle,'primitive',count_primitive),
                    (tile_processes,'prepare',count_prepare),(far,'far_block',count(far.far_block,'far_block')),
                    (table,'evaluate',count(table.evaluate,'table_evaluate'))]:
            st.enter_context(patch.object(owner,attr,f))
        snap,base=load_geometry_snapshot(str(g.resolve()),{})
        opts=dict(EFFICIENT_DEFAULTS, factorization=backend,mesh_strategy='global',mesh_grading=False,basis_order=1,assembly_threads=2,blas_threads=2)
        with execution_scope(opts,limit_blas=True):
            solve_start=time.perf_counter()
            r=solve_monostatic_rcs_2d_survey(snap,[3.4], list(range(0,360,2)), geometry_units='meters',material_base_dir=base, solver_method='experimental_cpu' if backend=='compressed' else 'auto')
            meta['solve_s']=time.perf_counter()-solve_start
        m=r['metadata'];meta.update({k:m[k] for k in ['quality_gate','residual_norm_max','panel_count','dense_largest_system','linear_backend'] if k in m})
        fields={}
        for pol,ch in [('TE','VV'),('TM','HH')]:
            samples=r['co_solved_samples'][ch]
            fields[pol]=np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in samples])
            fields[pol+'_angle']=np.array([row['theta_inc_deg'] for row in samples])
            fields[pol+'_observation']=np.array([row['theta_scat_deg'] for row in samples])
            fields[pol+'_residual']=np.array([row['linear_residual'] for row in samples])
            assert len(samples)==180 and np.isfinite(fields[pol]).all()
        np.savez(str(prefix)+'.npz',**fields)
        meta.update(outcome='complete', sample_keys=list(r['co_solved_samples']['VV'][0]))
except Exception as exc:
    meta.update(outcome='error', detail=repr(exc),trace=traceback.format_exc());raise
finally:
    stop.set();monitor.join()
    meta.update(wall_s=time.perf_counter()-start,cpu_s=time.process_time(),peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        counts=dict(counts),tile_observations=preps,child_pids=sorted(pids),native_calls=native_calls,
        peak_tree_mib=max(x[1] for x in rss_samples)/1048576, samples=len(rss_samples))
    Path(str(prefix)+'.json').write_text(json.dumps(meta,indent=2,default=str))
    print(prefix,meta['outcome'],round(meta['wall_s'],3),dict(counts),preps,flush=True)
