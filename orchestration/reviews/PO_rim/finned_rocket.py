"""A rocket with four fins, "Solve the round body with GHOST" on, for two versions: finned_rocket.py OLD NEW [ghz=N] [sides=N]

Two irregular meshes against the regular one, at elevation 0 and 10, every 0.5 degrees of azimuth up to 30 degrees from the nose. There is no exact
answer with fins. What counts is that the result doesn't depend on the mesh. Then the regular mesh against finer ones, PO alone: where fins hide
short pieces of the rim, a version may change single weak looks, but by less than a finer mesh does. One process for each version, about a minute.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ghz = next((float(a[4:]) for a in sys.argv if a.startswith('ghz=')), 1.5)
sides = next((int(a[6:]) for a in sys.argv if a.startswith('sides=')), 36)


def one(tree, out):
    base = HERE.with_name('irregular_rims.py')
    sys.argv = [str(base), tree]
    space = {'__file__': str(base), '__name__': 'base'}
    text = base.read_text(encoding='utf-8')
    exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'), space)
    import numpy as np
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh
    lying = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)              # the nose is +y
    from_nose = np.round(np.arange(-30, 30.01, .5), 2)
    azimuths, kept, inch = 90 + from_nose, {'from_nose': from_nose}, space['INCH']
    for seed in (0, 1, 2):
        faces = lying(np.concatenate([space['rings'](space['BODIES']['rocket'], sides, .28 if seed else 0., seed), space['fins']()])) / inch
        normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        data = np.zeros(len(faces), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        data['n'], data['v'] = normal / np.linalg.norm(normal, axis=1)[:, None], faces
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'rocket.stl'
            path.write_bytes(bytes(80) + np.uint32(len(faces)).tobytes() + data.tobytes())
            estimate_body_from_mesh(str(path), units='inches', output_grim=str(Path(folder) / 'r.grim'), frequencies_ghz=[ghz],
                                    azimuths_deg=azimuths.tolist(), elevations_deg=[0., 10.], round_body=True)
            kept[f'box {seed}'] = np.asarray(RcsGrid.load(str(Path(folder) / 'r.grim')).rcs)[:, :, 0, :2]
    a, e = np.radians(azimuths), np.radians(10)
    looks = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), 0 * a + np.sin(e)], 1)
    for n in (1, 2, 4):
        mesh = lying(np.concatenate([space['rings'](space['BODIES']['rocket'], n * sides, 0., 0), space['fins']()]))
        kept[f'alone {n}'] = MeshBody(MeshShape(mesh), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2] * np.sqrt(4 * np.pi)
    np.savez(out, **kept)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2], sys.argv[3])
        raise SystemExit
    import numpy as np
    trees = [a for a in sys.argv[1:] if '=' not in a]
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
    with tempfile.TemporaryDirectory() as folder:
        files = [Path(folder) / f'{k}.npz' for k in range(2)]
        runs = [subprocess.Popen([sys.executable, '-W', 'ignore', str(HERE), '--one', tree, str(file), f'ghz={ghz}', f'sides={sides}'], env=env, cwd=folder)
                for tree, file in zip(trees, files)]
        assert not any([run.wait() for run in runs])
        old, new = (dict(np.load(file)) for file in files)
    level = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9))
    size = lambda v: level(np.sqrt(np.mean(np.abs(v) ** 2)))
    away = np.abs(new['from_nose'])
    for e, elevation in enumerate((0, 10)):
        for p, pol in enumerate(('VV', 'HH')):
            true = level(new['box 0'][:, e, p])
            for low, high in ((0, 1), (1.5, 3), (3.5, 10), (10.5, 30)):
                part, told = (away >= low) & (away <= high), []
                for data in (old, new):
                    off = np.concatenate([level(data[f'box {m}'][part, e, p]) - true[part] for m in (1, 2)])
                    told.append(f'{off.min():6.1f} to {off.max():4.1f} dB, {100 * np.mean(np.abs(off) <= 3):3.0f}% within 3 dB')
                print(f'elevation {elevation:2d}, {pol}, {low:4} to {high:2} deg from the nose, irregular less regular: before {told[0]}   now {told[1]}')
    print(f'regular mesh, elevation 10, PO alone: pattern {size(new["alone 1"]):.1f} dBsm; old less new {size(old["alone 1"] - new["alone 1"]):.1f} dBsm, '
          f'single looks by {np.abs(level(old["alone 1"]) - level(new["alone 1"])).max():.2f} dB at most; {sides} less {4 * sides} sides {size(new["alone 1"] - new["alone 4"]):.1f} dBsm')
