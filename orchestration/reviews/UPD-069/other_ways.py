"""UPD-069: the second solve of a radome with metal inside, in every way that GHOST can compute it.

    other_ways.py CHECKOUT [ways,sweep,bistatic,survey,cancel,resume]

ways      one mesh of a foam-filled radome with metal inside that the usual potential refuses: dense with one and three threads, compressed
          and hierarchical, with worker threads and with tile processes. Each has to use the reversed potential in its workers too, and give the same field.
sweep     three frequencies in one run, of which only the middle one is refused: the outer two stay bit for bit what they are without a
          second solve, the middle one is what it is alone, and the run says at which frequency it solved twice.
bistatic  certified, against the backward look of the monostatic result, and reciprocal for exchanged directions.
survey    the quick look on one mesh gets its result too, and stays marked as not certified.
cancel    a stop during the second solve ends the run within a few seconds and gives no result.
resume    a run that was stopped after its first frequency, which was solved twice, goes on with the second and keeps the first.
Three minutes.
"""
import os
import sys
import tempfile
import threading
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = os.path.abspath(sys.argv[1])
parts = sys.argv[2].split(',') if len(sys.argv) > 2 else ['ways', 'sweep', 'bistatic', 'survey', 'cancel', 'resume']
sys.path[:0] = [os.path.join(root, 'tools', 'GHOST'), root]
import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.setup import DEFAULT_QUALITY
from ghost_backend.twod import solver

ANGLES, wrong = [0., 20., 45., 90., 200.], 0


def say(good, text):
    global wrong
    wrong += not good
    print('right' if good else 'WRONG', text, flush=True)


def ring(x, y):
    return [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)]


def drawing(x=.12, y=.05, wall=.003, eps='3.2 -0.02', panels=20):
    """A radome of glass fiber, air inside, a metal plate in it."""
    skins = [(3, ring(x, y)), (3, ring(x - wall, y - wall)[::-1]), (2, ring(.5 * x, .2 * y))]
    lines = ['Title: radome']
    for number, (kind, corners) in enumerate(skins):
        lines += [f'Segment: part{number}', f"properties: {kind} -{panels} 0 {'1 0' if kind == 3 else '0 0'}",
                  *(' '.join(f'{v:.14g}' for v in (*a, *b)) for a, b in zip(corners, corners[1:]))]
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', f'1 {eps} 1 0', ''])))


def field(result, frequency=None):
    rows = lambda pol: [r for r in result['co_solved_samples'][pol] if frequency is None or abs(r['frequency_ghz'] - frequency) < 1e-9]
    return np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows(pol)] for pol in ('VV', 'HH')])


def options(way='dense', threads=1, **more):
    return {**dict(factorization=way, assembly_threads=threads, blas_threads=1, rhs_compression='off', mesh_strategy='adaptive'), **more}


def limit(value):
    return dict(DEFAULT_QUALITY, condition_est_max=value)


def told(value):
    """Every place in the metadata that tells of a second solve."""
    if isinstance(value, dict):
        return bool(value.get('reversed_potential_retry')) + sum(told(v) for v in value.values())
    return sum(map(told, value)) if isinstance(value, (list, tuple)) else 0


def ways():
    snapshot, first = drawing(panels=24), None
    with execution_scope(dict(options(), mesh_strategy='global', basis_order=1), limit_blas=True):
        plain = solver.solve_monostatic_rcs_2d(snapshot, [10.], ANGLES, geometry_units='meters', material_base_dir='.', compute_condition_number=True, quality_thresholds=limit(1e14))
    usual = plain['metadata']['condition_est_max']
    print(f'      the usual potential has a condition number of {usual:.1e}; the limit is set to half of it', flush=True)
    for name, way, threads, environment in (('dense, one thread', 'dense', 1, {}), ('dense, three threads', 'dense', 3, {}), ('hierarchical, three threads', 'hierarchical', 3, {'GHOST_TILE_PROCESSES': '0'}),
                                            ('compressed, three threads', 'compressed', 3, {'GHOST_TILE_PROCESSES': '0'}), ('compressed, three tile processes', 'compressed', 3, {'GHOST_TILE_PROCESSES': '3'})):
        os.environ.update(environment, GHOST_HMATRIX_MIN_UNKNOWNS='1')
        started = time.time()
        with execution_scope(dict(options(way, threads), mesh_strategy='global', basis_order=1), limit_blas=True):
            result = solver.solve_monostatic_rcs_2d(snapshot, [10.], ANGLES, geometry_units='meters', material_base_dir='.', compute_condition_number=True, quality_thresholds=limit(usual / 2))
        found, meta = field(result), result['metadata']
        first = found if first is None else first
        apart, old = np.abs(found - first).max() / np.abs(first).max(), np.abs(found - field(plain)).max() / np.abs(first).max()
        say(apart < 1e-6 and 'reversed_potential_retry' in meta and 0 < old < .02, f'ways, {name}: {time.time() - started:.1f} s, {meta["solver_method"][:32]}, second solve {"reversed_potential_retry" in meta}, '
            f'condition {meta["condition_est_max"]:.1e}, {apart:.0e} from the first, {old:.0e} from the usual potential')


def run(snapshot, frequencies, value=1e6, solve=None, progress=None, abort=None, **more):
    solve = solve or solver.solve_monostatic_rcs_2d_certified
    with execution_scope(options(**more), limit_blas=True):
        return solve(snapshot, frequencies, ANGLES, geometry_units='meters', material_base_dir='.', quality_thresholds=limit(value), progress_callback=progress, abort_event=abort)


def sweep():
    snapshot, frequencies = drawing(), [9., 10., 11.]
    alone = [run(snapshot, [f], 1e14) for f in frequencies]
    size = [one['metadata']['condition_est_max'] for one in alone]
    order = np.argsort(size)
    value = float(np.sqrt(size[order[-1]] * size[order[-2]]))                    # only the worst one is refused
    refused = frequencies[order[-1]]
    lines = []
    whole = run(snapshot, frequencies, value, progress=lambda done, total, text: lines.append(text))
    again = run(snapshot, [refused], value)
    for f, one in zip(frequencies, alone):
        if f != refused:
            say(np.array_equal(field(whole, f), field(one)), f'sweep: {f:g} GHz, condition {one["metadata"]["condition_est_max"]:.1e}, is what it is alone, bit for bit')
    apart = np.abs(field(whole, refused) - field(again)).max() / np.abs(field(again)).max()
    old = np.abs(field(whole, refused) - field(alone[order[-1]])).max() / np.abs(field(again)).max()
    say(apart == 0 and 0 < old < .01, f'sweep: {refused:g} GHz, condition {size[order[-1]]:.1e} above the limit of {value:.1e}, is what the second solve gives alone, {old:.0e} from the usual potential')
    say(told(whole['metadata']) >= 1, f"sweep: the metadata tell of the second solve in {told(whole['metadata'])} place(s); while it ran it said {sorted({t for t in lines if 'again' in t})}")


def bistatic():
    snapshot = drawing()
    usual = run(snapshot, [10.], 1e14, mesh_strategy='global')                      # the adaptive mesh is for the way back only
    value = usual['metadata']['condition_est_max'] / 2
    back = run(snapshot, [10.], value, mesh_strategy='global')
    with execution_scope(options(mesh_strategy='global'), limit_blas=True):
        result = solver.solve_bistatic_rcs_2d_certified(snapshot, [10.], ANGLES, ANGLES, geometry_units='meters', material_base_dir='.', quality_thresholds=limit(value))
    meta = result['metadata']
    tables = []
    for pol in ('VV', 'HH'):
        rows = result['co_solved_samples'][pol]
        inc = next(k for k in rows[0] if 'inc' in k and 'deg' in k)
        obs = next(k for k in rows[0] if ('obs' in k or 'scat' in k) and 'deg' in k)
        tables.append([[next(complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows if abs(r[inc] - i) < 1e-9 and abs(r[obs] - o) < 1e-9) for o in ANGLES] for i in ANGLES])
    table = np.array(tables)
    peak = np.abs(table).max()
    say('reversed_potential_retry' in meta, f"bistatic: solved a second time, condition {meta['condition_est_max']:.1e}")
    say(np.abs(np.einsum('pii->pi', table) - field(back)).max() / peak < .01, f"bistatic: the way back is the monostatic result to {np.abs(np.einsum('pii->pi', table) - field(back)).max() / peak:.0e} of the peak")
    say(np.abs(table - table.transpose(0, 2, 1)).max() / peak < .01, f'bistatic: the same with both directions exchanged to {np.abs(table - table.transpose(0, 2, 1)).max() / peak:.0e} of the peak')


def survey():
    snapshot = drawing()
    usual = run(snapshot, [10.], 1e14, solver.solve_monostatic_rcs_2d_survey)
    result = run(snapshot, [10.], usual['metadata']['condition_est_max'] / 2, solver.solve_monostatic_rcs_2d_survey)
    meta, apart = result['metadata'], np.abs(field(result) - field(usual)).max() / np.abs(field(usual)).max()
    say('reversed_potential_retry' in meta and not meta['mesh_convergence_certified'] and 0 < apart < .02, f"survey: solved a second time, {apart:.0e} from the usual potential, certified: {meta['mesh_convergence_certified']}")


def cancel():
    snapshot, stop, when = drawing(.3, .12), threading.Event(), []
    usual = run(snapshot, [10.], 1e14)

    def progress(done, total, text):
        if 'again' in text and not when:
            when.append(time.time()); threading.Timer(.3, stop.set).start()
    began = time.time()
    try:
        run(snapshot, [10.], usual['metadata']['condition_est_max'] / 2, progress=progress, abort=stop)
        say(False, 'cancel: the run went on to a result' + ('' if when else ', and no second solve began'))
    except Exception as error:
        say(bool(when) and time.time() - when[0] < 6, f'cancel: stopped {time.time() - when[0] if when else 0:.1f} s after the second solve began ({type(error).__name__}: {str(error)[:80]}); the first one took {(when or [began])[0] - began:.1f} s')


def resume():
    snapshot, stop, folder = drawing(.09, .04), threading.Event(), tempfile.mkdtemp()
    value = min(run(snapshot, [f], 1e14)['metadata']['condition_est_max'] for f in (9., 11.)) / 2       # both are refused at first
    saved = lambda: sum(name.endswith('.npz') and not name.startswith('frequency-') for _, _, names in os.walk(folder) for name in names)

    def sweep_with_file(progress=None, abort=None):
        from ghost_backend.twod.checkpoints import run_checkpointed
        arguments = dict(geometry_snapshot=snapshot, frequencies_ghz=[9., 11.], elevations_deg=ANGLES, geometry_units='meters', material_base_dir='.', quality_thresholds=limit(value),
                         progress_callback=progress, abort_event=abort)
        with execution_scope(options(), limit_blas=True):
            return run_checkpointed(solver.solve_monostatic_rcs_2d_certified, arguments, folder, options(), 'double', True)
    try:
        sweep_with_file(lambda *a: stop.set() if saved() else None, stop)
        say(False, 'resume: the run was not stopped')
        return
    except Exception as error:
        say(saved() == 1, f'resume: stopped after {saved()} saved frequency ({type(error).__name__})')
    whole = sweep_with_file()
    record = whole['metadata'].get('frequency_checkpoints', {})
    apart = max(np.abs(field(whole, f) - field(run(snapshot, [f], value))).max() for f in (9., 11.))
    say(record.get('reused') == 1 and apart == 0 and told(whole['metadata']) >= 2, f"resume: {record.get('reused')} frequency taken from the first run, both as they are alone, second solves told of in {told(whole['metadata'])} places")


for part in parts:
    globals()[part]()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG', flush=True)
os._exit(bool(wrong))
