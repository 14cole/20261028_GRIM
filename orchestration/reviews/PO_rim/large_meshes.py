"""Time and memory of the PO solver for large meshes, for several versions: large_meshes.py CHECKOUT [CHECKOUT …]

A rocket body of irregular triangles (120 and 200 sides), and a plate covered with small pyramids, where every side of every triangle is an edge:
the time to prepare the body, the time for 60 looks near the nose at one frequency without bounces, and the largest memory. One worker process,
each case in a process of its own, versions in turn. About two minutes.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()


def one(tree, case):
    import resource
    base = HERE.with_name('irregular_rims.py')
    sys.argv = [str(base), tree]
    space = {'__file__': str(base), '__name__': 'base'}
    text = base.read_text(encoding='utf-8')
    exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'), space)
    import numpy as np
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    if case.startswith('rocket'):
        mesh = space['rings'](space['BODIES']['rocket'], int(case.split()[1]), .28, 1)
    else:                                       # pyramids of irregular height side by side: nothing is smooth
        n = int(case.split()[1])
        draw = np.random.default_rng(3)
        x, y = np.meshgrid(np.arange(n + 1.), np.arange(n + 1.), indexing='ij')
        top = draw.uniform(.3, .9, (n, n))
        p = lambda i, j: np.stack([x[i, j], y[i, j], np.zeros(len(i))], 1)
        i, j = (k.ravel() for k in np.meshgrid(np.arange(n), np.arange(n), indexing='ij'))
        tip = np.stack([i + .5, j + .5, top[i, j]], 1)
        ring = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)]
        mesh = np.concatenate([np.stack([ring[k], ring[(k + 1) % 4], tip], 1) for k in range(4)]) * .01
    a = np.radians(np.linspace(0, 6, 60))
    looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    start = time.perf_counter()
    shape = MeshShape(mesh)
    body = MeshBody(shape, bounces=1)
    ready = time.perf_counter()
    field = body.fields(looks, [3.], workers=1)
    done = time.perf_counter()
    level = 10 * np.log10(4 * np.pi * np.mean(np.abs(field[:, 0, :2]) ** 2, axis=0))
    print(f'{case:14s} {len(mesh):7d} triangles: ready after {ready - start:6.1f} s, 60 looks {done - ready:6.1f} s, '
          f'{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:6.0f} MB, level {level[0]:.2f} / {level[1]:.2f}', flush=True)


if len(sys.argv) == 4 and sys.argv[1] == '--one':
    one(sys.argv[2], sys.argv[3])
else:
    for case in ('rocket 120', 'rocket 200', 'pyramids 150'):
        for tree in sys.argv[1:]:
            env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
            done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE), '--one', tree, case], capture_output=True, text=True, env=env, cwd=os.environ.get('TMPDIR', '/tmp'))
            print(f'{Path(tree).name:6s} {done.stdout.strip() or done.stderr[-600:]}', flush=True)
