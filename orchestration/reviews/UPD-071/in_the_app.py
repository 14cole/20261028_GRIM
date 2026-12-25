"""UPD-071: large bodies as the GHOST tab solves them, with the fast multipole method (FMM) and without it.

    in_the_app.py CHECKOUT [BODY,BODY [THREADS [SCALE]]]

Certified runs with automatic choice of the method, adaptive meshes, 361 angles, both polarizations; every solve in a process of its own. "Without" is the
same version with GHOST_2D_FMM=0, which has to do what `main` does. The bodies are those of ../FMM_direct/speed.py: teeth, an open duct, a coated wing, a
radome with metal inside, and many cylinders. Printed: time, peak memory above the start, method, the largest difference of the complex fields.
"""
import json
import os
import subprocess
import sys
import threading
import time

here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
from speed import F, bodies


def resident():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak', 'now', 'a', 'b', 'c', 'd', 'page', 'pagepeak')]
        c = Counters(); c.cb = ctypes.sizeof(c)
        kernel = ctypes.WinDLL('kernel32'); kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.now / 2**20, c.peak / 2**20
    lines = dict(l.split(':', 1) for l in open('/proc/self/status') if ':' in l)
    return tuple(int(lines[n].split()[0]) / 1024 for n in ('VmRSS', 'VmHWM'))


def one(tree, name, threads, scale):
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
    import contacts
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    snapshot = build_geometry_snapshot(*parse_geometry(contacts.text(*bodies(scale)[name])))
    before, started, steps = resident()[0], time.perf_counter(), []
    with execution_scope(dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=threads, blas_threads=threads), limit_blas=True):
        solved = solve_monostatic_rcs_2d_certified(snapshot, [F], [float(a) for a in range(361)], geometry_units='meters', material_base_dir='.',
                                                   progress_callback=lambda done, total, text: steps.append((time.perf_counter() - started, text)))
    seconds, meta = time.perf_counter() - started, solved['metadata']
    quiet = max(b - a for a, b in zip([0] + [t for t, _ in steps], [t for t, _ in steps] + [seconds]))
    print('ONE ' + json.dumps(dict(seconds=seconds, grew=resident()[1] - before, n=meta['dense_largest_system'], condition=meta.get('condition_est_max'), backend=str(meta['linear_backend']), gate=meta['quality_gate']['passed'],
                                   certified=meta.get('mesh_convergence_certified'), quiet=quiet, notes=[str(t)[:150] for t in meta.get('information', []) if 'FMM' in str(t) or 'took over' in str(t)],
                                   field=[[[s['rcs_amp_real'], s['rcs_amp_imag']] for s in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])), flush=True)


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    names = rest[0].split(',') if rest and rest[0] else ['dome', 'teeth', 'duct', 'coated wing']
    threads, scale, good = int(rest[1]) if len(rest) > 1 else 4, float(rest[2]) if len(rest) > 2 else 1.5, True
    for name in names:
        found = {}
        for way, setting in (('with FMM', '1'), ('without', '0')):
            done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', tree, name, str(threads), str(scale)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  env=dict(os.environ, GHOST_2D_FMM=setting))
            line = next((l for l in done.stdout.splitlines() if l.startswith('ONE ')), None)
            if line is None:
                print(f'{name:12s} {way:9s} NO RESULT: {" ".join(done.stderr.split())[-300:]}', flush=True)
                good = False
                continue
            r = found[way] = json.loads(line[4:])
            print(f'{name:12s} {way:9s} {r["n"]:6d} unknowns {r["seconds"]:7.1f} s, {r["grew"]:6.0f} MiB, condition {r["condition"]:.1e}, accepted {r["gate"]}, certified {r["certified"]}, {r["backend"]}, '
                  f'longest time without a word {r["quiet"]:.0f} s {r["notes"] or ""}', flush=True)
        if len(found) == 2:
            a, b = (np.array(found[w]['field']) @ [1, 1j] for w in ('with FMM', 'without'))
            away = float((np.abs(a - b).max(1) / np.abs(b).max(1)).max())
            good &= away < 1e-4
            print(f'{name:12s} {found["without"]["seconds"] / found["with FMM"]["seconds"]:.1f} times as fast, {found["with FMM"]["grew"] / found["without"]["grew"]:.2f} of the memory, fields differ by {away:.1e} of the peak', flush=True)
    print('ALL RIGHT' if good else 'LOOK')
    sys.exit(not good)


if __name__ == '__main__':
    one(sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])) if sys.argv[1] == '--one' else main()
