"""Twisted and bent wings in long panels against a fine mesh of the same wing: twisted_wings.py OLD_CHECKOUT CHECKOUT [CHECKOUT ...] [ghz=N] [workers=N]

The rear edge of such a wing bends a little from panel to panel. That is no rounding, and each panel has to keep its own direction. Wings 48 in wide and
16 in deep with a round front edge and a sharp rear edge, twisted by 1.3 to 40 degrees from tip to tip or bent up at two places, straight or swept, in 3, 5
and 8 panels. Looks within 20 degrees of the nose (+x) at elevations 0, 4 and 8, without bounces. Said is how far the level of the panels is from that of 96
panels in the first checkout, where that is within 40 dB of its strongest look: root mean square in dB, and the share within 3 dB.
"""
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

INCH, CHORD, SPAN = .0254, 16., 48.
given = dict(part.split('=') for part in sys.argv[1:] if '=' in part)
roots = [part for part in sys.argv[1:] if '=' not in part]


def outline(thick, count=16):
    s = (1 - np.cos(np.linspace(0, np.pi, count))) / 2
    half = 5 * thick * CHORD * (.2969 * np.sqrt(s) - .126 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1036 * s ** 4)
    x = CHORD * (.5 - s)
    return np.concatenate([np.stack([x, half], 1), np.stack([x, -half], 1)[-2:0:-1]])


def wing(panels, thick=.08, sweep=0., twist=0., bend=0.):
    """Triangles in meters: x ahead, y along the span, z up."""
    section = outline(thick)
    at = np.linspace(-SPAN / 2, SPAN / 2, panels + 1)
    if sweep:                       # both halves are swept back, so a joint has to be in the middle
        at = np.unique(np.concatenate([at, [0.]]))
    if bend:                        # bent up a third of the way from either tip, where a joint has to be
        at = np.unique(np.concatenate([at, [-SPAN / 6, SPAN / 6]]))
    rings = []
    for y in at:
        turn = math.radians(twist) * (y / SPAN)
        x, z = section[:, 0] * math.cos(turn) - section[:, 1] * math.sin(turn), section[:, 0] * math.sin(turn) + section[:, 1] * math.cos(turn)
        rings.append(np.stack([x - math.tan(math.radians(sweep)) * abs(y), np.full_like(x, y), z + math.tan(math.radians(bend)) * max(abs(y) - SPAN / 6, 0)], 1))
    out = []
    for a, b in zip(rings, rings[1:]):
        c, d = np.roll(a, -1, 0), np.roll(b, -1, 0)
        out += [np.stack([a, b, d], 1), np.stack([a, d, c], 1)]
    for ring, first in ((rings[0], True), (rings[-1], False)):
        ahead, middle = np.roll(ring, -1, 0), np.broadcast_to(ring.mean(0), ring.shape)
        out.append(np.stack([middle, ring, ahead], 1) if first else np.stack([middle, ahead, ring], 1))
    mesh = np.concatenate(out)
    return mesh * INCH


WINGS = {f'{"swept by 35, " if sweep else ""}{what} {size:g}': {what_key: size, 'sweep': sweep}
         for sweep in (0., 35.) for what, what_key, sizes in (('twisted by', 'twist', (1.3, 3., 5., 10., 20., 40.)), ('bent by', 'bend', (2., 4., 7.))) for size in sizes}
PANELS = (3, 5, 8)
az = np.radians(np.arange(-20, 20.01, .5))
LOOKS = np.concatenate([np.stack([math.cos(el) * np.cos(az), math.cos(el) * np.sin(az), math.sin(el) * np.ones_like(az)], 1) for el in np.radians([0., 4., 8.])])


def one(job):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    name, panels = job
    mesh = wing(panels, **WINGS[name])
    volume = np.einsum('ij,ij->', mesh[:, 0], np.cross(mesh[:, 1], mesh[:, 2]))
    assert volume > 0, (name, 'is inside out')
    return np.abs(MeshBody(MeshShape(mesh), bounces=1).fields(LOOKS, [float(given.get('ghz', 3))], workers=1)[:, 0, :2])


if __name__ == '__main__':
    jobs = [(name, panels) for name in WINGS for panels in (*PANELS, 96)]
    if 'run' in given:
        sys.path[:0] = [str(Path(roots[0]) / 'tools/GHOST'), roots[0]]
        wanted = [job for job in jobs if job[1] != 96 or given['fine'] == 'yes']
        with ProcessPoolExecutor(int(given.get('workers', 2))) as pool:
            np.savez(given['run'], **{f'{name}|{panels}': field for (name, panels), field in zip(wanted, pool.map(one, wanted))})
        raise SystemExit
    with tempfile.TemporaryDirectory() as folder:
        running = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, str(Path(root).resolve()), f'run={folder}/{number}.npz', f'fine={"no" if number else "yes"}',
                                     *(f'{key}={value}' for key, value in given.items())]) for number, root in enumerate(roots)]
        if any([job.wait() for job in running]):
            raise SystemExit('failed')
        found = [dict(np.load(f'{folder}/{number}.npz')) for number in range(len(roots))]
    level = lambda field: 20 * np.log10(np.maximum(field, 1e-12))
    print('off the fine mesh, root mean square in dB and share of looks within 3 dB, for', ' | '.join(Path(root).name for root in roots), flush=True)
    total, worse = [[] for _ in roots], 0
    for name in WINGS:
        fine = level(found[0][f'{name}|96'])
        strong = fine > fine.max() - 40
        for panels in PANELS:
            off = [(level(one_of[f'{name}|{panels}']) - fine)[strong] for one_of in found]
            for number, some in enumerate(off):
                total[number].append(some)
            rms = [float(np.sqrt(np.mean(some ** 2))) for some in off]
            bad = max(rms[1:]) > rms[0] + .3
            worse += bad
            print(f'{"WORSE" if bad else "      "[:5]} {name + ",":32s} {panels} panels: ' + ' | '.join(f'{value:5.2f} dB, {np.mean(np.abs(some) <= 3) * 100:4.0f}%' for value, some in zip(rms, off)))
    print('all together: ' + ' | '.join(f'{np.sqrt(np.mean(np.concatenate(some) ** 2)):5.2f} dB, {np.mean(np.abs(np.concatenate(some)) <= 3) * 100:4.0f}%' for some in total), '|', worse, 'worse than the first by more than 0.3 dB')
