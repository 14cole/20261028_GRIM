"""How long the PO Solver tab looks at a tiny mesh (its blocks, whether it is closed, how fast its looks are), alone and beside busy programs.

    slow_look.py CHECKOUT [BUSY_PROGRAMS,BUSY_PROGRAMS] [ROUNDS]

The tests of the tab wait 30 seconds for this. One of them ran out of that time once, on a Windows machine that ran four test files side by side.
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
from GRIM_Backend.po.workspace import MeshSurvey
from tests.test_assembly_features import box, write_stl

BUSY = {'python': 'while True: pass', 'matrices': 'import numpy as np\na = np.random.rand(900, 900)\nwhile True: a @ a'}
work, rounds, longest = Path(tempfile.mkdtemp()), int(sys.argv[3]) if len(sys.argv) > 3 else 25, 0.
mesh = work / 'box.stl'
write_stl(mesh, box((.1, .2, .05)))
print(f'{os.cpu_count()} processors')
for count in map(int, (sys.argv[2] if len(sys.argv) > 2 else '0,4,8,16').split(',')):
    for kind in BUSY if count else ('python',):
        others, times = [subprocess.Popen([sys.executable, '-c', BUSY[kind]]) for _ in range(count)], []
        try:
            for k in range(rounds):
                os.utime(mesh, (1e9 + k, 1e9 + k))
                began, survey = time.perf_counter(), MeshSurvey(str(mesh))
                while survey.running():
                    time.sleep(.005)
                times.append(time.perf_counter() - began)
                assert survey.blocks is not None, survey.problem
        finally:
            for other in others:
                other.kill()
        longest = max(longest, *times)
        print(f'beside {count:2d} busy programs ({kind if count else "none"}): {statistics.median(times):6.2f} s at the median, {max(times):6.2f} s at most', flush=True)
print(f'every survey ended, the longest after {longest:.1f} s')
