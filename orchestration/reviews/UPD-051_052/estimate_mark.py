"""Does every operation on datasets keep the mark of an estimated body, and give it to nothing else?

    estimate_mark.py CHECKOUT

Nothing is called by hand here: the decorator that records operations is wrapped before the suite is imported, and then the suite's own tests
and an area check run. Before each operation some of its inputs, chosen at random, get a mark with a name of their own; afterwards the result
must carry the mark of the first marked input whose samples it holds, and the inputs must be as before. That covers every operation with the
inputs that the tests use. Operations that nothing has called are listed. Exits 1 on any fault.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from functools import wraps
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); os.environ.setdefault('MPLBACKEND', 'Agg')
sys.dont_write_bytecode = True
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST'), str(tree / 'GRIM_Backend/tests')]
os.chdir(tempfile.mkdtemp())
import numpy as np
from GRIM_Backend.datasets import operations

KEY, rng = 'component_provenance_json', np.random.default_rng(1)
names, calls, marked, faults = [], Counter(), Counter(), defaultdict(list)
original = operations.dataset_operation


def mesh_of(grid):
    try:
        return json.loads(str(np.asarray(grid.extra[KEY]).item())).get('mesh')
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def dataset_operation(name):
    names.append(name)
    recorded = original(name)

    def decorate(function):
        inside = recorded(function)

        @wraps(function)
        def call(*args, **kwargs):
            if operations._ACTIVE_OPERATION.get():
                return inside(*args, **kwargs)
            sources = [grid for value in (*args, *kwargs.values()) for grid in operations._grids(value)]
            different = list({id(grid): grid for grid in sources}.values())
            before = [grid.extra for grid in different]
            for number, grid in enumerate(different):
                if rng.random() < .5:
                    grid.extra = dict(grid.extra or {}) | {
                        KEY: np.asarray(json.dumps({'schema': 'ghost.assembly.mesh-estimate.v1', 'mesh': f'body {number}'}))}
            given, objects = [mesh_of(grid) for grid in sources], [grid.extra for grid in different]
            copies = [dict(extra or {}) for extra in objects]
            try:
                result = inside(*args, **kwargs)
                unchanged = all(grid.extra is extra and set(extra or {}) == set(copy) for grid, extra, copy in zip(different, objects, copies))
            finally:
                for grid, extra in zip(different, before):
                    grid.extra = extra
            outputs = operations._grids(result)
            for number, output in enumerate(outputs):
                if any(output is grid for grid in different):
                    continue
                if name == 'overlap_many':
                    expected = given[number]
                elif name == 'align_to':
                    expected = given[0]
                else:
                    expected = next((mesh for mesh in given if mesh), None)
                calls[name] += 1; marked[name] += expected is not None
                if mesh_of(output) != expected:
                    faults[name].append(f'expected {expected}, found {mesh_of(output)}, inputs {given}')
                if not unchanged:
                    faults[name].append('an input was changed')
                output.extra = {key: value for key, value in output.extra.items() if key != KEY}
            return result
        return call
    return decorate


def run_tests():
    folder, suite, loader = tree / 'GRIM_Backend/tests', unittest.TestSuite(), unittest.TestLoader()
    for file in ('test_channel_order', 'test_cross_pol_signs', 'test_measure', 'test_periodic_azimuth', 'test_ppt_statistics', 'test_script_plots',
                 'test_large_selections'):
        if (folder / f'{file}.py').exists():
            suite.addTests(loader.loadTestsFromName(file))
    with open(os.devnull, 'w') as quiet:
        done = unittest.TextTestRunner(stream=quiet).run(suite)
    from GRIM_Backend.datasets.grid import RcsGrid
    for _ in range(4):                  # no test or area check calls these two
        grid = RcsGrid([0., 1., 2.], [0., 5.], [9., 10.], ['VV'], rcs=np.ones((3, 2, 2, 1), complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
        grid.shift_azimuth(10.); grid.shift_elevation(1.)
    return f"{done.testsRun} of the suite's tests, {len(done.failures) + len(done.errors)} of them failed"


def run_probe():
    probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_datasets.py'
    sys.path.insert(0, str(probe.parents[1]))
    import probe_kit

    def stay(code):
        raise SystemExit(code)
    probe_kit.leave = stay
    sys.argv = [str(probe), str(tree), tempfile.mkdtemp()]
    try:
        exec(compile(probe.read_text(encoding='utf-8'), str(probe), 'exec'), {'__name__': '__main__', '__file__': str(probe)})
    except SystemExit as end:
        return f'the area check for datasets, which ended with {end.code}'


def main():
    if len(sys.argv) > 2:               # one half, in a process of its own
        part, target = sys.argv[2:4]
        operations.dataset_operation = dataset_operation
        said = run_tests() if part == 'tests' else run_probe()
        Path(target).write_text(json.dumps([said, sorted(set(names)), calls, marked, faults]), encoding='utf-8')
        sys.stdout.flush()
        os._exit(0)
    for part in ('tests', 'probe'):
        target = Path(tempfile.mkdtemp()) / 'counts.json'
        subprocess.run([sys.executable, '-W', 'ignore', __file__, str(tree), part, str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        said, found, called, estimates, wrong = json.loads(target.read_text(encoding='utf-8'))
        print('ran around it:', said)
        names.extend(found); calls.update(called); marked.update(estimates)
        for name, texts in wrong.items():
            faults[name] += texts
    for name in sorted(set(names)):
        print(f'{"WRONG" if faults[name] else "right" if marked[name] else "-----"}  {name}: {calls[name]} results, {marked[name]} of them from an estimate'
              + (f'; {len(faults[name])} wrong, for example: {faults[name][0]}' if faults[name] else ''))
    print('not called with an estimate:', ', '.join(name for name in sorted(set(names)) if not marked[name]) or 'none')
    wrong = sum(map(len, faults.values()))
    print('ALL RIGHT' if not wrong else f'WRONG: {wrong}')
    sys.stdout.flush()
    os._exit(1 if wrong else 0)


if __name__ == '__main__':          # helper processes load this file again
    main()
