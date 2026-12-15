"""M61-1 check: direct flux enabled with an empty selection must equal the disabled setting exactly.
usage: m611.py GHOST_ROOT GEO FREQ OUT [ppw=..] [threads=1]
Compares, in one process: every dense matrix handed to the LU, assembly tile sizes, graded far quadrature
orders (arguments and results of every call), and the raw fields. In-memory hooks only."""
import hashlib, json, os, sys, warnings
import numpy as np
root, geo, freq, out = sys.argv[1:5]; kw = dict(a.split('=', 1) for a in sys.argv[5:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
import ghost_backend.twod.operators as ops
import ghost_backend.twod.assembly.direct_flux as df
import ghost_backend.linalg.dense as dn
rec = None
_init = dn.DenseFactor.__init__
def init(self, matrix, *x, **k):
    if 'trace' not in kw: rec['matrices'].append(np.array(matrix, copy=True))
    return _init(self, matrix, *x, **k)
dn.DenseFactor.__init__ = init
_ts = ops._assembly_tile_size
def ts(*a, **k):
    r = _ts(*a, **k); rec['tiles'].append((tuple(int(x) for x in a[:2]), int(r))); return r
ops._assembly_tile_size = ts
_go = ops._graded_w_far_order
def go(*a, **k):
    r = _go(*a, **k); h = hashlib.sha256()
    for x in list(a) + [r]:
        h.update(np.ascontiguousarray(x).tobytes() if isinstance(x, np.ndarray) else repr(x).encode())
    rec['orders'].append(h.hexdigest()); return r
ops._graded_w_far_order = go
_am = ops._assemble_multi
def am(*a, **k):
    import tracemalloc
    if not tracemalloc.is_tracing(): return _am(*a, **k)
    base = tracemalloc.get_traced_memory()[0]; tracemalloc.reset_peak()
    try: return _am(*a, **k)
    finally: rec.setdefault('assembly_extra', []).append((tracemalloc.get_traced_memory()[1]-base)/2**20)
ops._assemble_multi = am
_sel, _plan = df.selection, df.plan
state = dict(plans=0, eligible=0, sel=0)
def plan(*a, **k):
    r = _plan(*a, **k); state['plans'] += 1; state['eligible'] += r is not None; return r
df.plan = plan
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
th = int(kw.get('threads', 1))
options = dict(basis_order=1, mesh_strategy='global', factorization='dense', assembly_threads=th, blas_threads=th, angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
def run(flag, empty):
    global rec
    rec = dict(matrices=[], tiles=[], orders=[]); state.update(plans=0, eligible=0, sel=0)
    os.environ['GHOST_2D_DIRECT_FLUX'] = flag
    def never(*a, **k):
        state['sel'] += 1; return False
    def count(*a, **k):
        state['sel'] += 1; return _sel(*a, **k)
    df.selection = never if empty else count
    import tracemalloc
    if 'trace' in kw: tracemalloc.start()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        with execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 5.).tolist(), material_base_dir=directory, geometry_units='meters', compute_condition_number=False, strict_quality_gate=False)
    if 'trace' in kw: rec['traced_peak_mib'] = tracemalloc.get_traced_memory()[1]/2**20; tracemalloc.stop()
    rec['fields'] = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in r['samples']]); rec['dofs'] = r['metadata'].get('dense_largest_system'); rec['state'] = dict(state)
    return rec
def cmp(a, b):
    d = dict(matrices=len(a['matrices']), matrices_equal=len(a['matrices']) == len(b['matrices']) and all(np.array_equal(x, y) for x, y in zip(a['matrices'], b['matrices'])),
             entries_different=int(sum(np.count_nonzero(x != y) for x, y in zip(a['matrices'], b['matrices']) if x.shape == y.shape)),
             max_relative_entry_difference=float(max([np.max(abs(x-y)/np.maximum(abs(x), 1e-300)) for x, y in zip(a['matrices'], b['matrices']) if x.shape == y.shape] or [0.])),
             tile_calls=len(a['tiles']), tiles_equal=a['tiles'] == b['tiles'], distinct_tiles=[sorted(set(a['tiles']))[:6], sorted(set(b['tiles']))[:6]],
             order_calls=[len(a['orders']), len(b['orders'])], orders_equal=a['orders'] == b['orders'], orders_equal_as_multiset=sorted(a['orders']) == sorted(b['orders']),
             fields_bitwise_equal=bool(np.array_equal(a['fields'], b['fields'])), max_relative_field_difference=float(np.max(abs(a['fields']-b['fields']))/np.max(abs(a['fields']))))
    return d
off = run('0', False); empty = run('1', True); on = run('1', False)
rep = dict(assembly_traced_extra_mib=dict(off=off.get('assembly_extra'), empty=empty.get('assembly_extra'), on=on.get('assembly_extra')), traced_peak_mib=dict(off=off.get('traced_peak_mib'), empty=empty.get('traced_peak_mib'), on=on.get('traced_peak_mib')), geo=os.path.basename(geo), freq=freq, kw=kw, dofs=off['dofs'], matrix_dtype=str(off['matrices'][0].dtype) if off['matrices'] else None, state_off=off['state'], state_empty=empty['state'], state_on=on['state'],
           enabled_with_empty_selection_vs_disabled=cmp(off, empty), enabled_vs_disabled=cmp(off, on))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep, indent=1))
