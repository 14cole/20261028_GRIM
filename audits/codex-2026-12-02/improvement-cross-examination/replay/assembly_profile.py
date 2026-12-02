"""Independent fixed-mesh, single-CPU probe. Measures direct calls to selected C symbols inside H assembly."""
import collections, functools, json, os, platform, subprocess, sys, time
from pathlib import Path
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from ghost_backend.twod.assembly.native import far, near, table
from ghost_backend.compressed import hmatrix
from ghost_backend.twod import operators

active = False
records = collections.defaultdict(lambda: [0, 0., 0.])
def timed(label, function):
    @functools.wraps(function)
    def wrapper(*args, **kw):
        if not active:
            return function(*args, **kw)
        t, c = time.perf_counter(), time.thread_time()
        try:
            return function(*args, **kw)
        finally:
            r = records[label]
            r[1] += time.perf_counter()-t
            r[2] += time.thread_time()-c
            r[0] += 1
    return wrapper

original_build = hmatrix._assemble
def build(*args, **kw):
    global active
    active = True
    try:
        return timed('hmatrix_wall', original_build)(*args, **kw)
    finally:
        active = False
hmatrix._assemble = build
def replace_references(orig, wrapper):
    for mod in list(sys.modules.values()):
        if mod is not None and getattr(mod,'__name__','').startswith('ghost_backend'):
            for k,val in list(vars(mod).items()):
                if val is orig:
                    setattr(mod,k,wrapper)
replace_references(operators._assemble_linear_operator_matrices_multi,timed('assembler',operators._assemble_linear_operator_matrices_multi))
replace_references(far.far_block,timed('far_block_inclusive',far.far_block))
cfunc=far.library()
far.library=lambda f=timed('c_far',cfunc): f
cfunc, fused = far.tile_library()
far.tile_library=lambda f=timed('c_scatter_tile',cfunc),flag=fused:(f,flag)
cfunc=far.scatter_library()
far.scatter_library=lambda f=timed('c_scatter_columns',cfunc):f
cfunc=table.library()
table.library=lambda f=timed('c_table_eval',cfunc):f
dll=near._dll()
for name in ['ghost_near_box_arguments','ghost_near_box_blocks','ghost_thin_analytic','ghost_thin_squares','ghost_thin_remainder','ghost_thin_contract']:
    setattr(dll,name,timed('c_'+name,getattr(dll, name)))

root = Path(os.environ['GRIM_ROOT'])
options_in = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization='compressed', mesh_strategy='global',basis_order=1,mesh_grading=False))
snapshot = build_geometry_snapshot(*parse_geometry(Path('dense10000.geo').read_text()))
wall, cpu = time.perf_counter(), time.process_time()
with options.cpu_allocation_scope(1), options.execution_scope(options_in, limit_blas=True), linear_precision('double'), compact_samples():
    result = solve_monostatic_rcs_2d_survey(geometry_snapshot=snapshot, frequencies_ghz=[2.], elevations_deg=np.arange(0.,360.,2.).tolist(),geometry_units='meters')
report = dict(wall=time.perf_counter()-wall,cpu=time.process_time()-cpu,affinity=sorted(os.sched_getaffinity(0)),
             main=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),python=sys.version,
             host=platform.platform(),input='Claude dense10000.geo 2 GHz 180 angles both polarizations; fixed P1',
             stages=result['metadata']['runtime_profile']['stage_seconds'], times={k:dict(calls=v[0],wall=v[1],thread_cpu=v[2]) for k,v in records.items()})
report['raw_far_share_of_h_wall']=records['c_far'][1]/records['hmatrix_wall'][1]
report['timed_c_symbols_share_of_h_wall']=sum(v[1] for k,v in records.items() if k.startswith('c_'))/records['hmatrix_wall'][1]
report['native_call_semantics']='ctypes call inclusive boundary; c_* times mutually exclusive and only in hmatrix._assemble, other labels nested; BLAS/NumPy/SciPy are not instrumented here.'
Path('profile6.json').write_text(json.dumps(report,indent=2))
