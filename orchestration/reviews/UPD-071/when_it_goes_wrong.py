"""UPD-071: the fast multipole method (FMM) when something is in its way, and in the ways of solving that its tests leave out.

    when_it_goes_wrong.py CHECKOUT [off,libraries,cancel,sweep,bistatic,angles] [OLD_CHECKOUT]

off        with GHOST_2D_FMM=0 every field is the same bit for bit as with a version without the FMM (OLD_CHECKOUT, left out without one)
libraries  a library that is missing, cut short, empty, of another version or of another system: the result comes from the older method, with a word
cancel     a stop at random moments of a large solve ends it, and nothing stays behind in memory; also with a gap of 1e-5 wavelengths
sweep      five frequencies in one run, in parallel processes too, give the same fields as each alone
bistatic   the FMM agrees with Dense, and the way back with the way there
angles     3,601 angles: time and memory with the FMM and with Dense
About five minutes with four cores.
"""
import gc
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import warnings

here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [here, os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
from in_the_app import resident
from speed import F, bodies

W = .299792458 / F
good = True


def say(right, text):
    global good
    good &= bool(right)
    print('right' if right else 'LOOK ', text, flush=True)


def start(tree):
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
    import contacts
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    return lambda name, scale: build_geometry_snapshot(*parse_geometry(contacts.text(*drawing(name, scale))))


def drawing(name, scale):
    if name == 'hairline':                       # two plates with 1e-5 wavelengths between them
        plate = lambda y: [(0, y), (0, y + .2 * W), (30 * scale * W, y + .2 * W), (30 * scale * W, y), (0, y)]
        return [('2 -20 0 0 0', plate(0)), ('2 -20 0 0 0', plate(.20001 * W))], ''
    return bodies(scale)[name]


def run(snapshot, frequencies=(F,), angles=range(0, 360, 5), order=1, method='compressed', threads=4, stop=None, progress=None, certified=False, observe=None, **more):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.twod import solver
    options = dict(factorization=method, mesh_strategy='adaptive' if certified else 'global', assembly_threads=threads, blas_threads=threads, **more)
    if not certified:
        options['basis_order'] = order
    arguments = dict(geometry_units='meters', material_base_dir='.', abort_event=stop, progress_callback=progress)
    with execution_scope(options, limit_blas=True):
        if observe is not None:
            return solver.solve_bistatic_rcs_2d(snapshot, list(frequencies), [float(a) for a in angles], [float(a) for a in observe], **arguments)
        solve = solver.solve_monostatic_rcs_2d_certified if certified else solver.solve_monostatic_rcs_2d
        return solve(snapshot, list(frequencies), [float(a) for a in angles], **arguments)


def field(result, frequency=None):
    return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][pol] if frequency is None or abs(s['frequency_ghz'] - frequency) < 1e-9] for pol in ('VV', 'HH')])


def apart(a, b):
    return float((np.abs(a - b).max(1) / np.abs(b).max(1)).max())


def child(part, tree, **settings):
    done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--' + part, tree], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=dict(os.environ, **settings))
    line = next((l for l in done.stdout.splitlines() if l.startswith('ONE ')), None)
    return json.loads(line[4:]) if line else dict(failed=f'code {done.returncode}: ' + ' '.join(done.stderr.split())[-250:])


def answer(tree):
    """Three bodies in this process, as numbers and with what the result says."""
    load, found = start(tree), {}
    for name, scale, order in (('teeth', .12, 1), ('dome', .05, 2), ('coated wing', .04, 3)):
        with warnings.catch_warnings(record=True) as told:
            warnings.simplefilter('always')
            result = run(load(name, scale), order=order)
        meta = result['metadata']
        found[name] = dict(field=[[repr(complex(z)) for z in row] for row in field(result)], n=meta['dense_largest_system'], backend=str(meta['linear_backend']),
                           told=[str(w.message)[:200] for w in told if 'FMM' in str(w.message)], notes=[str(t)[:200] for t in meta.get('information', []) if 'FMM' in str(t)])
    print('ONE ' + json.dumps(found), flush=True)


def off(tree, old):
    if not old:
        return say(True, 'off: left out, no older version was given')
    few = dict(GHOST_HMATRIX_MIN_UNKNOWNS='1')
    now, before = child('answer', tree, GHOST_2D_FMM='0', **few), child('answer', old, **few)
    for name in now:
        say(now[name]['field'] == before[name]['field'] and now[name]['backend'] == before[name]['backend'],
            f"off: {name}, {now[name]['n']} unknowns, the same bit for bit as before, {now[name]['backend']}")


def libraries(tree):
    few, folder = dict(GHOST_HMATRIX_MIN_UNKNOWNS='1'), tempfile.mkdtemp()
    whole = child('answer', tree, **few)
    say(all(r['backend'] == 'cpu_fmm' for r in whole.values()), 'libraries: all there, the FMM is used: ' + ', '.join(r['backend'] for r in whole.values()))
    copy = os.path.join(folder, 'tree')
    shutil.copytree(tree, copy, ignore=shutil.ignore_patterns('.git', 'studies', '*.pdf', '*.pptx'))
    native = os.path.join(copy, 'tools', 'GHOST', 'ghost_backend', 'twod', 'assembly', 'native')
    ending, other = ('.dll', '.so') if os.name == 'nt' else ('.so', '.dll')
    names = [n for n in sorted(os.listdir(native)) if 'ghost_fmm' in n and n.endswith(ending)]
    elsewhere = {n.replace('lib', '').rsplit('.', 1)[0]: os.path.join(native, n) for n in os.listdir(native) if 'ghost_fmm' in n and n.endswith(other)}
    # Linux ends the process with every library that was cut short, GHOST's older ones too. Windows refuses to load it.
    for kind in ('missing', *(['cut short'] if os.name == 'nt' else []), 'empty', 'of another kernel', 'of the other system'):
        for name in names if kind == 'missing' else names[:1]:
            path = os.path.join(native, name)
            original = open(path, 'rb').read()
            os.remove(path)
            if kind != 'missing':
                data = {'cut short': original[:len(original) // 2], 'empty': b'', 'of another kernel': open(path.replace('fmm_' + name.split('fmm_')[1].split('.')[0], 'far'), 'rb').read(),
                        'of the other system': open(elsewhere[name.replace('lib', '').rsplit('.', 1)[0]], 'rb').read()}[kind]
                open(path, 'wb').write(data)
            found = child('answer', copy, **few)
            if 'failed' in found:
                say(False, f'libraries: {name} {kind}: {found["failed"]}')
            else:
                number = lambda r: np.array([[complex(z) for z in row] for row in r['field']])
                away = max(apart(number(found[n]), number(whole[n])) for n in whole)
                words = sorted({t for r in found.values() for t in r['told'] + r['notes']})
                say(away < 1e-7 and all(r['backend'] != 'cpu_fmm' for r in found.values()), f'libraries: {name} {kind}: results from {found["teeth"]["backend"]}, {away:.0e} apart; it says: {words or "nothing"}')
            os.path.exists(path) and os.remove(path)
            open(path, 'wb').write(original)
    shutil.rmtree(folder, ignore_errors=True)


def cancel(tree):
    load, rng = start(tree), np.random.default_rng(7)
    for name, scale in (('teeth', 1.), ('coated wing', .7), ('hairline', 1.)):
        snapshot = load(name, scale)
        os.environ['GHOST_2D_FMM'] = '1'
        begun = time.perf_counter()
        steps = []
        whole = run(snapshot, progress=lambda done, total, text: steps.append((time.perf_counter() - begun, text)))
        seconds, meta = time.perf_counter() - begun, whole['metadata']
        waits, said = [], set()
        gc.collect(); base = resident()[0]
        for moment in sorted(rng.uniform(.03, .95, 6 if name != 'hairline' else 3)):
            stop = threading.Event()
            timer = threading.Timer(moment * seconds, stop.set)
            timer.start(); begun = time.perf_counter()
            try:
                run(snapshot, stop=stop)
                said.add('came to its end')
            except Exception as error:
                said.add(type(error).__name__)
            timer.cancel()
            waits.append((time.perf_counter() - begun - moment * seconds, moment))
        gc.collect(); left = resident()[0] - base
        worst = max(waits)
        say(worst[0] < 10 and said <= {'InterruptedError', 'came to its end'} and left < 150,
            f"cancel: {name}, {meta['dense_largest_system']} unknowns, {meta['linear_backend']}, {seconds:.0f} s in all: ends within {worst[0]:.1f} s at most (at {100 * worst[1]:.0f} percent), {sorted(said)}, {left:.0f} MiB stay in use")


def sweep(tree):
    load = start(tree)
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import execution_scope, validate_options
    from ghost_backend.twod import solver
    os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
    snapshot, frequencies = load('dome', .25), [9.2, 9.6, 10., 10.4, 10.8]
    options = dict(factorization='compressed', mesh_strategy='adaptive', assembly_threads=4, blas_threads=4)
    alone = {f: field(run(snapshot, [f], certified=True)) for f in frequencies}
    together = run(snapshot, frequencies, certified=True)
    say(max(np.abs(field(together, f) - alone[f]).max() for f in frequencies) == 0, f"sweep: five frequencies, each the same bit for bit as alone, {together['metadata']['linear_backend']}")
    for workers in ('auto', 2):
        arguments = dict(geometry_snapshot=snapshot, frequencies_ghz=frequencies, elevations_deg=[float(a) for a in range(0, 360, 5)], geometry_units='meters', material_base_dir='.')
        begun = time.perf_counter()
        with execution_scope(validate_options(options), limit_blas=True):
            result = run_fresh(solver.solve_monostatic_rcs_2d_certified, arguments, validate_options(options), 'double', True, frequency_workers=workers)
        away = max(apart(field(result, f), alone[f]) for f in frequencies)
        say(away < 1e-9, f"sweep: with frequency_workers={workers}: {away:.0e} apart from each alone, {result['metadata']['linear_backend']}, {time.perf_counter() - begun:.0f} s")


def bistatic(tree):
    load = start(tree)
    os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
    angles = [0., 40., 130., 250.]
    for name, scale, order in (('dome', .3, 2), ('teeth', .3, 1), ('coated wing', .25, 3)):
        snapshot, found = load(name, scale), {}
        for way in ('dense', 'compressed'):
            result = run(snapshot, angles=angles, observe=angles, order=order, method=way)
            found[way] = np.array([[[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][pol]]] for pol in ('VV', 'HH')]).reshape(2, 4, 4)
        a, b = found['compressed'], found['dense']
        say(np.abs(a - b).max() < 1e-9 * np.abs(b).max(), f"bistatic: {name}, {result['metadata']['dense_largest_system']} unknowns, {result['metadata']['linear_backend']}: {np.abs(a - b).max() / np.abs(b).max():.0e} from Dense, "
            f"the way back differs by {np.abs(a - a.transpose(0, 2, 1)).max() / np.abs(a).max():.0e} (Dense: {np.abs(b - b.transpose(0, 2, 1)).max() / np.abs(b).max():.0e})")


def many(tree):
    load = start(tree)
    before, begun = resident()[0], time.perf_counter()
    result = run(load('teeth', 1.2), angles=np.arange(0, 360.05, .1), certified=True, method=os.environ['METHOD'])
    meta = result['metadata']
    print('ONE ' + json.dumps(dict(s=time.perf_counter() - begun, grew=resident()[1] - before, n=meta['dense_largest_system'], backend=str(meta['linear_backend']), field=[[[z.real, z.imag] for z in row] for row in field(result)])), flush=True)


def angles(tree):
    found = {way: child('many', tree, METHOD='automatic', GHOST_2D_FMM=way) for way in ('1', '0')}
    for way, r in found.items():
        if 'failed' in r:
            return say(False, f'angles: {r["failed"]}')
    a, b = (np.array(found[w]['field']) @ [1, 1j] for w in '10')
    say(apart(a, b) < 1e-4, f"angles: 3,601 angles, {found['1']['n']} unknowns: {found['1']['s']:.0f} s and {found['1']['grew']:.0f} MiB with {found['1']['backend']}, {found['0']['s']:.0f} s and {found['0']['grew']:.0f} MiB with {found['0']['backend']}, {apart(a, b):.0e} apart")


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    old = next((os.path.abspath(v) for v in rest if os.path.isdir(v)), None)
    parts = next((v.split(',') for v in rest if not os.path.isdir(v)), ['off', 'libraries', 'cancel', 'sweep', 'bistatic', 'angles'])
    for part in parts:
        if part == 'off':
            off(tree, old)
        else:
            done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--part', part, tree])
            say(not done.returncode, f'{part}: done')
    print('ALL RIGHT' if good else 'LOOK')
    sys.exit(not good)


if __name__ == '__main__':
    if sys.argv[1] == '--answer':
        answer(sys.argv[2])
    elif sys.argv[1] == '--many':
        many(sys.argv[2])
    elif sys.argv[1] == '--part':
        globals()[sys.argv[2]](os.path.abspath(sys.argv[3]))
        sys.exit(not good)
    else:
        main()
