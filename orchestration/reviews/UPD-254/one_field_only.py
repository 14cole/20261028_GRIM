"""The new box corrects TE only: with it, the return is that of the version before without the box for TM alone, plus that with the box for TE alone.

one_field_only.py OLD NEW SEED COUNT

Random 2-D responses over angle and frequency, random polylines with random skins, random looks and phases; the exact identity, to rounding.
"""
import json
import subprocess
import sys

import numpy as np

if sys.argv[1] != 'run':
    old, new, seed, count = sys.argv[1:5]
    fields = {}
    for name, tree in (('old', old), ('new', new)):
        done = subprocess.run([sys.executable, '-W', 'ignore', __file__, 'run', tree, seed, count], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr[-2000:]
        fields[name] = {key: np.array(value[0]) + 1j * np.array(value[1]) for key, value in json.loads(done.stdout).items()}
    a, b = fields['old'], fields['new']
    size = lambda f: np.abs(f).max(axis=-1, keepdims=True)
    same = np.abs(b['both, box'] - a['TM alone'] - a['TE alone, box']) / size(b['both, box'])
    plain = np.abs(b['both'] - a['both']) / size(a['both'])
    moved = np.abs(b['both, box'] - a['both, box']) / size(a['both, box'])
    print(f'{count} random lines, seed {seed}: new with the box less (old without it for TM, and with it for TE): at most {same.max():.1e} of the largest field; '
          f'without the box new less old: at most {plain.max():.1e}; the box now less the box before: up to {moved.max():.2f} of the largest field')
    sys.exit(not (same.max() < 1e-12 and plain.max() == 0))

tree, seed, count = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
sys.path[:0] = [tree + '/tools/GHOST']
import inspect                                                                          # noqa: E402
from ghost_backend.assembly.line_expansion import SeamCoefficients, expand_perimeter    # noqa: E402

BEFORE = 'slant_tm' in inspect.signature(SeamCoefficients).parameters
rng = np.random.default_rng(seed)
out = {key: [] for key in ('both', 'both, box', 'TM alone', 'TE alone, box')}
for _ in range(count):
    angles = np.arange(0., 181., float(rng.choice([2., 5., 10.])))
    stored = np.sort(rng.uniform(1., 12., int(rng.integers(3, 20))))
    ghz = stored[-1]
    smooth = lambda: sum((rng.normal() + 1j * rng.normal()) * np.cos(n * np.radians(angles)) * (stored[:, None] / ghz) ** rng.uniform(0, 3) for n in range(4))
    tm, te = smooth(), smooth()
    points = np.cumsum(np.vstack([np.zeros(3), rng.normal(size=(int(rng.integers(1, 6)), 3)) * .04]), axis=0)
    lines = np.stack([points[:-1], points[1:]], axis=1)
    along = lines[:, 1] - lines[:, 0]
    up = np.cross(along, rng.normal(size=along.shape))
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    normals = np.repeat(up[:, None], 2, axis=1)
    looks = rng.normal(size=(40, 3))
    looks /= np.linalg.norm(looks, axis=1, keepdims=True)
    for key, one, two in (('both', tm, te), ('TM alone', tm, 0 * te)):
        got = expand_perimeter(lines, SeamCoefficients(ghz, angles, one[-1], two[-1]), None, looks, segment_normals=normals)
        out[key].append(np.concatenate([np.ravel(got[name]) for name in ('F_vv', 'F_hh')]))
    for key, one, two in (('both, box', tm, te), ('TE alone, box', 0 * tm, te)):
        more = dict(slant_tm=one) if BEFORE else {}
        got = expand_perimeter(lines, SeamCoefficients(ghz, angles, one[-1], two[-1], slant_frequencies_ghz=stored, slant_te=two, **more), None, looks, segment_normals=normals)
        out[key].append(np.concatenate([np.ravel(got[name]) for name in ('F_vv', 'F_hh')]))
print(json.dumps({key: [np.real(value).tolist(), np.imag(value).tolist()] for key, value in out.items()}))
