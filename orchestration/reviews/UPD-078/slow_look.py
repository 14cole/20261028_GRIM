"""How long the PO Solver tab looks at two tiny meshes of its tests (its blocks, whether it is closed, how fast its looks are), alone and beside busy programs.

    slow_look.py CHECKOUT [BUSY_PROGRAMS,BUSY_PROGRAMS] [ROUNDS]

The tests of the tab wait 30 seconds for this. On Windows machines that ran four test files side by side they sometimes ran out of that time, always at the
corner: rays bounce between its two parts, so each of the looks that the tab tries takes longer. The busy programs multiply matrices, as other tests do.
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST')]
import numpy as np
from GRIM_Backend.po.workspace import MeshSurvey
from tests.test_assembly_features import box, write_stl

work, rounds = Path(tempfile.mkdtemp()), int(sys.argv[3]) if len(sys.argv) > 3 else 3
bodies = {'box': box((.1, .2, .05)), 'corner': np.concatenate([box((1., 1., .05)), box((.05, 1., .6)) + [0., 0., .325]])}
print(f'{os.cpu_count()} processors')
for count in map(int, (sys.argv[2] if len(sys.argv) > 2 else '0,4').split(',')):
    others = [subprocess.Popen([sys.executable, '-c', 'import numpy as np\na = np.random.rand(900, 900)\nwhile True: a @ a']) for _ in range(count)]
    try:
        for name, body in bodies.items():
            write_stl(mesh := work / f'{name}.stl', body)
            times = []
            for k in range(rounds):
                os.utime(mesh, (1e9 + k, 1e9 + k))
                began, survey = time.perf_counter(), MeshSurvey(str(mesh))
                while survey.running():
                    time.sleep(.005)
                times.append(time.perf_counter() - began)
                assert survey.blocks is not None, survey.problem
            print(f'{name:6s} beside {count} busy programs: {statistics.median(times):6.2f} s at the median, {max(times):6.2f} s at most', flush=True)
    finally:
        for other in others:
            other.kill()
