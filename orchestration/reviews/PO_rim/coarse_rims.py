"""Coarse irregular meshes near the nose, for two versions: coarse_rims.py OLD NEW [sides=N] [ghz=N]

The rocket body and the cone with tube in triangles of about an eighth of a wavelength (24 sides at 1.5 GHz), five meshes each: average level less
the exact one from 0 to 3 degrees from the nose on both sides, the share of single looks within 3 dB, the lowest look, and the largest step
between looks 0.05 degrees apart. PO alone, and with "Solve the round body with GHOST". One process for each version, about a minute.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
sides = next((int(a[6:]) for a in sys.argv if a.startswith('sides=')), 24)
ghz = next((float(a[4:]) for a in sys.argv if a.startswith('ghz=')), 1.5)


def one(tree):
    base = HERE.with_name('irregular_rims.py')
    sys.argv = [str(base), tree]
    space = {'__file__': str(base), '__name__': 'base'}
    text = base.read_text(encoding='utf-8')
    exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'), space)
    import numpy as np
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    angle = np.round(np.arange(-3, 3.001, .05), 3)
    a = np.radians(angle)
    looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    level = lambda field: 20 * np.log10(np.maximum(np.abs(field), 1e-9)) + 10 * np.log10(4 * np.pi)
    for name in ('rocket', 'cone and tube'):
        space['ASPECTS'] = np.unique(np.abs(angle))
        true = level(space['exact'](space['BODIES'][name], ghz, None))[:, np.searchsorted(space['ASPECTS'], np.abs(angle))].T
        every = []
        for seed in range(1, 6):
            mesh = space['rings'](space['BODIES'][name], sides, .28, seed)
            alone = level(MeshBody(MeshShape(mesh), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2])
            off = alone - true
            mean = 10 * np.log10(np.mean(10 ** (alone / 10), axis=0)) - 10 * np.log10(np.mean(10 ** (true / 10), axis=0))
            every.append(off)
            print(f'{name:14s} mesh {seed}: average {mean[0]:+6.1f} / {mean[1]:+6.1f}, within 3 dB {100 * np.mean(np.abs(off) <= 3):3.0f}%, '
                  f'lowest {off[:, 0].min():+6.1f} / {off[:, 1].min():+6.1f}, largest step {np.abs(np.diff(alone, axis=0)).max():5.2f}', flush=True)
        every = np.array(every)
        print(f'{name:14s} all    : within 3 dB {100 * np.mean(np.abs(every) <= 3):3.0f}%, within 6 dB {100 * np.mean(np.abs(every) <= 6):3.0f}%, '
              f'root mean square {np.sqrt(np.mean(every ** 2)):.1f} dB', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2])
    else:
        trees = [a for a in sys.argv[1:] if '=' not in a]
        env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
        runs = [subprocess.Popen([sys.executable, '-W', 'ignore', str(HERE), '--one', tree, f'sides={sides}', f'ghz={ghz}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env,
                                 cwd=tempfile.mkdtemp()) for tree in trees]
        for tree, run in zip(trees, runs):
            print(Path(tree).name); print(run.communicate()[0], flush=True)
