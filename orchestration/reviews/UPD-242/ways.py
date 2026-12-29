"""GHOST 2-D, UPD-242: the same small bodies by every way of running them.
ways.py CHECKOUT [sweeps] [others]     sweeps over the 512-panel limit in one run, alone and in several processes, and the mesh sized by one reference frequency (several minutes); others: a panel count for each side, a stopped run, what is said if both pairs fail
Each line says what was found; compare the version before with the one after."""
import os, sys, threading, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
sys.path[:0] = [sys.argv[1]+'/tools/GHOST', os.path.dirname(os.path.abspath(__file__))]
from small_bodies import body, field
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.options import automatic_options, execution_scope, validate_options
from ghost_backend.twod import solver
LOOKS = [float(v) for v in range(0, 360, 20)]; OPTIONS = validate_options(dict(automatic_options(), assembly_threads=1, blas_threads=1))
def one(snap, freqs, **more): return solver.solve_monostatic_rcs_2d_certified(snap, list(freqs), LOOKS, geometry_units='meters', execution_options=OPTIONS, **more)
def at(result, f):
    return np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][p] if abs(r['frequency_ghz']-f) < 1e-9] for p in ('VV', 'HH')])
def main():
    if 'sweeps' in sys.argv or len(sys.argv) < 3: sweeps()
    if 'sweeps' not in sys.argv or 'others' in sys.argv: others()
def sweeps():
    for name, number in (('metal', 0), ('coated metal', 9), ('filled gap', 11), ('magnetic block', 8), ('card', 4)):
        kind, ghz, n, size, snap, *_ = body(1, number); freqs = [round(f*ghz, 6) for f in (.25, 1., 3., 5.)]; t = time.time(); alone = {f: one(snap, [f]) for f in freqs}; t = time.time()-t
        begun = time.time(); together = one(snap, freqs); t1 = time.time()-begun; args = dict(geometry_snapshot=snap, frequencies_ghz=freqs, elevations_deg=LOOKS, geometry_units='meters', material_base_dir='.'); begun = time.time()
        with execution_scope(OPTIONS, limit_blas=True): several = run_fresh(solver.solve_monostatic_rcs_2d_certified, args, OPTIONS, 'double', True, frequency_workers=3)
        t3 = time.time()-begun; top = {f: np.abs(field(alone[f])).max() for f in freqs}; how = [f"{alone[f]['metadata'].get('polynomial_degree', 1)}:{alone[f]['metadata']['panel_count']}" for f in freqs]
        print(f"{name}: {freqs} GHz, degree:panels {' '.join(how)}; one run against each alone {max(np.abs(at(together, f)-field(alone[f])).max()/top[f] for f in freqs):.1e}, three processes {max(np.abs(at(several, f)-field(alone[f])).max()/top[f] for f in freqs):.1e} of the peak; {t:.1f}, {t1:.1f}, {t3:.1f} s", flush=True)
        try: ref = one(snap, freqs[:2], mesh_reference_ghz=freqs[2]); print(f"    mesh sized at {freqs[2]:g} GHz: {max(np.abs(at(ref, f)-field(alone[f])).max()/top[f] for f in freqs[:2]):.1e} of the peak from the usual one, degree {ref['metadata'].get('polynomial_degree', 1)}, {ref['metadata']['panel_count']} panels", flush=True)
        except Exception as exc: print('    mesh sized at a reference frequency:', type(exc).__name__, str(exc)[:200])
def others():
    import copy
    snap = body(1, 0)[4]; plain = field(one(snap, [1.]))
    for count in (2, 6, 12, 40):
        fixed = copy.deepcopy(snap)
        for segment in fixed['segments']: segment['properties'][1] = str(count)
        try: r = one(fixed, [1.]); print(f"{count} panels for each side: {np.abs(field(r)-plain).max()/np.abs(plain).max():.1e} of the peak from the automatic count, degree {r['metadata'].get('polynomial_degree', 1)}, {r['metadata']['panel_count']} panels")
        except Exception as exc: print(f'{count} panels for each side:', type(exc).__name__, str(exc)[:260])
    stop = threading.Event(); snap = body(1, 8)[4]; threading.Timer(1., stop.set).start(); t = time.time()
    try: one(snap, [.3, .4], abort_event=stop); print('a stop after 1 s: NOT STOPPED')
    except InterruptedError as exc: print(f'a stop after 1 s: ended after {time.time()-t:.1f} s: {exc}')
    for number in (14, 29):
        kind, ghz, n, size, snap, *_ = body(1, number)
        try: one(snap, [ghz]); print(kind, 'solved')
        except Exception as exc: print(f'{kind}: {type(exc).__name__}: {str(exc)[:900]}')
if __name__ == '__main__': main()
