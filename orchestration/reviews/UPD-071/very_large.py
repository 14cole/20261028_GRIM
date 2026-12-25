"""UPD-071: bodies too large for Dense, and too little memory.

    very_large.py CHECKOUT [turned,budget,starved] [UNKNOWNS]        (default: all, 20000)

turned   four bodies, each solved by the fast multipole method (FMM) as drawn and turned by 37 degrees. The mesh stays the same, but the clusters, the
         translations between them and the tables are others, so an error of the method would show. Also: the memory that GHOST forecast against the real one.
budget   a RAM budget that gets smaller and smaller: what GHOST then does, and whether it keeps to it
starved  the memory runs out in the middle of the solve, at many places: a result that comes must be right, anything else must be a plain error
Each solve has a process of its own and four threads. About ten minutes with four cores and 8 GB of free memory. Exact solutions for large bodies:
../large_radomes/round_radomes.py CHECKOUT 150 metal.
"""
import json
import os
import subprocess
import sys
import threading
import time

here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [here, os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
from in_the_app import resident
from when_it_goes_wrong import apart, drawing, field, run, start

ANGLES, TURN, good = np.arange(0., 360., 7.5), 37., True


def say(right, text):
    global good
    good &= bool(right)
    print('right' if right else 'LOOK ', text, flush=True)


def turned(segments, degrees):
    t = np.radians(degrees)
    turn = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    return [(kind, np.asarray(points, float) @ turn) for kind, points in segments]


def buffers_for_blas(threads=6):
    """OpenBLAS asks for a buffer of 32 MiB per thread and asks forever if there is none. That would stop any solver, so it gets them beforehand."""
    import ctypes as ct
    from concurrent.futures import ThreadPoolExecutor
    from ghost_backend.fmm import libraries
    n, one_, none, together = ct.c_int(900), np.ones(1, complex), np.zeros(1, complex), threading.Barrier(threads)
    i, z, a = ct.byref(n), one_.ctypes.data, np.ones((900, 900), complex)
    multiply = ct.CFUNCTYPE(None, *([ct.c_void_p] * 13))(getattr(libraries.blas('zgemm'), 'value', libraries.blas('zgemm')))

    def call(_):
        c = np.zeros((900, 900), complex)
        together.wait()
        multiply(b'N', b'N', i, i, i, z, a.ctypes.data, i, a.ctypes.data, i, none.ctypes.data, c.ctypes.data, i)       # through its pointer, so without Python's lock
        return a @ c
    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(call, range(threads)))


def one(tree, name, scale, degrees, order, more):
    """Solve one body in this process and print what came of it."""
    start(tree)
    import contacts
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    segments, tables = drawing(name, scale)
    snapshot = build_geometry_snapshot(*parse_geometry(contacts.text(turned(segments, degrees), tables)))
    settings, room = {k: v for k, v in more.items() if k != 'room'}, more.get('room')
    if room:
        import resource
        threading.stack_size(2**19)          # a new thread must not be what the memory is missing for
        run(build_geometry_snapshot(*parse_geometry(contacts.text(*drawing(name, .05)))), order=order, **settings)       # everything is loaded, all threads exist
        buffers_for_blas()
        pages = int(open('/proc/self/statm').read().split()[0]) * resource.getpagesize()
        resource.setrlimit(resource.RLIMIT_AS, (pages + int(room * 2**20), resource.RLIM_INFINITY))
    before, began = resident()[0], time.perf_counter()
    try:
        result = run(snapshot, angles=ANGLES + degrees, order=order, **settings)
    except Exception as error:
        room and resource.setrlimit(resource.RLIMIT_AS, (resource.RLIM_INFINITY, resource.RLIM_INFINITY))
        print('ONE ' + json.dumps(dict(error=type(error).__name__, text=' '.join(str(error).split())[:260], grew=resident()[1] - before, s=time.perf_counter() - began)), flush=True)
        os._exit(0)
    seconds, meta = time.perf_counter() - began, result['metadata']
    room and resource.setrlimit(resource.RLIMIT_AS, (resource.RLIM_INFINITY, resource.RLIM_INFINITY))
    plans = [e for e in (meta.get('experimental_cpu') or {}).get('memory_estimates', []) if e.get('peak_bytes')]
    print('ONE ' + json.dumps(dict(
        field=[[[z.real, z.imag] for z in row] for row in field(result)], n=meta['dense_largest_system'], s=seconds, grew=resident()[1] - before, peak=resident()[1],
        backend=str(meta['linear_backend']), forecast=max((e['peak_bytes'] for e in plans), default=0) / 2**20, error=None,
        kinds=sorted({str(f.get('compressed', {}).get('operator')) for f in meta.get('compressed_factors', [])}),
        ranks=[max((f['compressed'].get('inverse_rank', 0) for f in meta.get('compressed_factors', []) if f.get('compressed')), default=0), max((e.get('inverse_rank', 0) for e in plans), default=0)])), flush=True)
    os._exit(0)


def child(tree, name, scale, degrees=0., order=2, **more):
    environment = {k[4:]: str(more.pop(k)) for k in list(more) if k.startswith('env_')}
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', tree, name, str(scale), str(degrees), str(order), json.dumps(more)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=dict(os.environ, **environment), timeout=900)
    except subprocess.TimeoutExpired:
        return dict(error='code: no end after 15 minutes', text='', grew=0., s=900.)
    line = next((l for l in done.stdout.splitlines() if l.startswith('ONE ')), None)
    return json.loads(line[4:]) if line else dict(error=f'code {done.returncode}', text=' '.join(done.stderr.split())[-260:], grew=0., s=0.)


def sized(tree, name, unknowns, order=2):
    """The scale at which a body has about so many unknowns."""
    small = child(tree, name, .1, order=order, method='dense')
    return .1 * unknowns / small['n']


number = lambda r: np.array(r['field']) @ [1, 1j]


def part_turned(tree, unknowns):
    for name in ('teeth', 'duct', 'coated wing', 'dome'):
        scale = sized(tree, name, unknowns)
        a, b = child(tree, name, scale), child(tree, name, scale, TURN)
        if a['error'] or b['error']:
            say(False, f'turned: {name}: {a["error"] or b["error"]}: {a.get("text") or b.get("text")}')
            continue
        away = apart(number(a), number(b))
        say(away < 1e-6 and a['kinds'] == b['kinds'] == ['fmm'],
            f"turned: {name}, {a['n']} unknowns, {a['backend']}: as drawn and turned {away:.0e} apart, {a['s']:.0f} and {b['s']:.0f} s")
        say(max(a['peak'], b['peak']) < 1.05 * a['forecast'],
            f"        memory: {a['peak']:.0f} and {b['peak']:.0f} MiB at the peak, {a['forecast']:.0f} forecast; largest rank {a['ranks'][0]}, {a['ranks'][1]} forecast")


def part_budget(tree, unknowns):
    scale = sized(tree, 'dome', 9000)
    whole = child(tree, 'dome', scale)
    print(f"      budget: radome of {whole['n']} unknowns, {whole['backend']}: {whole['peak']:.0f} MiB at the peak, {whole['forecast']:.0f} forecast, {whole['s']:.0f} s", flush=True)
    for gib in (3., 1.5, 1., .7, .5, .3):
        r = child(tree, 'dome', scale, ram_budget_gib=gib)
        if r['error']:
            say(r['error'] in ('MemoryError', 'ValueError', 'RuntimeError'), f"budget: {gib} GiB: refused after {r['s']:.0f} s with {r['error']}: {r['text'][:230]}")
        else:
            away = apart(number(r), number(whole))
            say(away < 1e-6 and r['peak'] < 1.1 * 1024 * gib, f"budget: {gib} GiB: {'/'.join(r['kinds'])}, {away:.0e} apart, {r['peak']:.0f} MiB at the peak, {r['s']:.0f} s")


def part_starved(tree, unknowns):
    if os.name == 'nt':
        return print('      starved: only on Linux', flush=True)
    few = dict(env_GHOST_HMATRIX_MIN_UNKNOWNS=1, env_MALLOC_ARENA_MAX=1)
    for name, scale, order in (('teeth', .5, 2), ('coated wing', .12, 3)):
        free = child(tree, name, scale, order=order, room=200000, **few)
        if free['error']:
            say(False, f'starved: {name}: {free["error"]} {free["text"]}')
            continue
        found = {}
        for room in np.geomspace(8, 1.3 * max(free['grew'], 60), 16):
            r = child(tree, name, scale, order=order, room=float(room), **few)
            if r['error']:
                key = r['error'] + (': ' + r['text'][:90] if r['error'] not in ('MemoryError',) else '')
                fine = not r['error'].startswith('code')
            else:
                away = apart(number(r), number(free))
                key, fine = f"result by {'/'.join(r['kinds'])}", away < 1e-6
            found.setdefault((fine, key), []).append(round(float(room)))
        for (fine, key), rooms in found.items():
            say(fine, f"starved: {name}, {free['n']} unknowns, needs {free['grew']:.0f} MiB; with {rooms} MiB: {key}")


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    parts = rest[0].split(',') if rest and not rest[0].isdigit() else ['turned', 'budget', 'starved']
    unknowns = next((int(v) for v in rest if v.isdigit()), 20000)
    for part in parts:
        globals()['part_' + part](tree, unknowns)
    print('ALL RIGHT' if good else 'LOOK')
    sys.exit(not good)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), json.loads(sys.argv[7]))
    else:
        main()
