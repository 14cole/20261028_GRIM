"""Does the FMM study's version keep to GHOST's memory limit, and does it always end in a result or in a clear message?

    little_memory.py CHECKOUT [BODY,BODY [SCALE [GIB,GIB]]]

The bodies of speed.py in GHOST's Automatic mode with small memory limits, each solve in a fresh process: GHOST as it is, and with the study's
version among its choices. Printed: result or message, time, and how much the process grew above its size before the solve.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
from speed import F, bodies


def one(tree, name, method, scale, gib):
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST'), os.path.join(tree, 'tools', 'GHOST', 'studies', 'fmm_backend')]
    import contacts
    import backend
    import pipeline
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    snapshot = build_geometry_snapshot(*parse_geometry(contacts.text(*bodies(scale)[name])))
    import native
    native.library()
    run = lambda: solve_monostatic_rcs_2d_certified(snapshot, [F], [float(a) for a in range(361)], geometry_units='meters', material_base_dir='.')
    before, started, events, said = pipeline.peak_mib(), time.perf_counter(), (), ''
    try:
        with execution_scope(dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=4, blas_threads=4, ram_budget_gib=gib), limit_blas=True):
            if method == 'fmm':
                with backend.installed('direct') as events:
                    solved = run()
            else:
                solved = run()
        meta = solved['metadata']
        said = f"result with {meta['dense_largest_system']} unknowns, {meta['linear_backend']}"
    except Exception as error:
        said = f'{type(error).__name__}: {" ".join(str(error).split())[:230]}'
    handed = [str(e['reason'])[:120] for e in getattr(events, 'handed_over', [])]
    print('ONE ' + json.dumps(dict(said=said, seconds=time.perf_counter() - started, grew=pipeline.peak_mib() - before, handed=handed)), flush=True)


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    names = rest[0].split(',') if rest else ['teeth', 'dome']
    scale = float(rest[1]) if len(rest) > 1 else 1.
    limits = [float(v) for v in rest[2].split(',')] if len(rest) > 2 else [2., .8, .4, .2, .1]
    good = True
    for name in names:
        for gib in limits:
            for method in ('as it is', 'fmm'):
                done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', tree, name, method, str(scale), str(gib)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                line = next((l for l in done.stdout.splitlines() if l.startswith('ONE ')), None)
                if line is None:
                    good = False
                    print(f'LOOK {name} {gib} GiB {method}: the process ended with code {done.returncode}: {" ".join(done.stderr.split())[-300:]}', flush=True)
                    continue
                r = json.loads(line[4:])
                over = r['grew'] > 1024 * gib
                good &= not over
                print(f'{"LOOK" if over else "    "} {name:6s} limit {1024 * gib:5.0f} MiB, {method:8s}: grew by {r["grew"]:5.0f} MiB in {r["seconds"]:5.1f} s: {r["said"]}' + (f' | handed over: {r["handed"]}' if r['handed'] else ''), flush=True)
    print('ALL RIGHT' if good else 'LOOK')


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), float(sys.argv[6]))
    else:
        main()
