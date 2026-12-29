"""An irregular rocket body with fins whose rear is coated, in two versions: blocks_coated.py OLD NEW

The rear 40% of a body of 36 sides, bare or with one of two coatings, its rear rim and fins included: average levels in dBsm (VV / HH) near the
nose, at the side and near the tail, at 1.5 GHz. The coating must act the same way in both versions; what may change is the return of the rear rim
near the nose. "regular" is the same body in strips, where both versions agree. About a minute.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()


def one(tree):
    base = HERE.with_name('irregular_rims.py')
    sys.argv = [str(base), tree]
    space = {'__file__': str(base), '__name__': 'base'}
    text = base.read_text(encoding='utf-8')
    exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'), space)
    import numpy as np
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    meshes = {kind: np.concatenate([space['rings'](space['BODIES']['rocket'], 36, shaken, 1), space['fins']()]) for kind, shaken in (('regular', 0.), ('irregular', .28))}
    angles = np.concatenate([np.linspace(0, 3, 13), np.linspace(4, 30, 27), np.linspace(75, 105, 31), np.linspace(150, 180, 31)])
    a = np.radians(angles)
    looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    parts = {'0-3': angles <= 3, '4-30': (angles > 3) & (angles <= 30), 'side': (angles > 70) & (angles < 110), 'tail': angles >= 150}
    for kind, name, ohm in [(kind, *coat) for coat in (('bare', None), ('rear 120+150j ohm', 120 + 150j), ('rear 300+80j ohm', 300 + 80j)) for kind in meshes]:
        mesh = meshes[kind]
        rear = mesh[..., 2].mean(1) < -.6 * 96 * .0254
        body = MeshBody(MeshShape(mesh) if ohm is None else MeshShape(mesh, skin=rear.astype(int)), bounces=1)
        options = {} if ohm is None else dict(impedance=np.array([[ohm / 376.730313668]]))
        field = body.fields(looks, [1.5], workers=1, **options)[:, 0, :2]
        level = 10 * np.log10(4 * np.pi * np.abs(field) ** 2 + 1e-12)
        mean = {key: 10 * np.log10(np.mean(10 ** (level[at] / 10), axis=0)) for key, at in parts.items()}
        print(f'{name:18s} {kind:9s} ' + ' | '.join(f'{key} {v[0]:6.1f} / {v[1]:6.1f}' for key, v in mean.items()), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2])
    else:
        for tree in sys.argv[1:]:
            env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
            done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE), '--one', tree], capture_output=True, text=True, env=env, cwd=tempfile.mkdtemp())
            print(Path(tree).name); print(done.stdout or done.stderr[-900:], flush=True)
