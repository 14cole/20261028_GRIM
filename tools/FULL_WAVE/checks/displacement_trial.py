"""Test both directions of geometry change on shallow features and the rocket."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import displacement, solver
from .baseline import fixture
from .current import PROFILES
from .metrics import report

CASES = ('bump', 'crease', 'beads', 'seam')
LEVELS = dict(light=dict(quality='survey', minimum=125),
              survey=dict(quality='survey'), standard={}, fine=dict(quality='fine'))
GHZ = 2.
FOLDER = Path('scratch/displacement')


def surface(name):
    """Sheet in the xy plane, 0.24 by 0.15 m. Construct in mm."""
    x = np.linspace(-120., 120., 81)
    y = np.linspace(-75., 75., 51)
    x, y = np.meshgrid(x, y)
    z = np.zeros_like(x)
    specs = {'sheet': dict(sheet=[65., 4.])}
    if name == 'bump':
        z += 3.8*np.exp(-.5*((x-23.5)**2+(y+17.)**2)/7.5**2)
    elif name == 'crease':
        z += 4.1*np.maximum(1.-abs(x-15.)/21., 0.)
    elif name == 'beads':
        for i, h in enumerate([-42., -7., 27.]):
            z += (1-2*(i%2))*4.*np.exp(-.5*((y-h-.13*x)**2)/6.**2)
    elif name == 'seam':
        x += 3.9*np.sin(y*.12)*np.cos(x*(np.pi/240.))
        specs['joint'] = dict(sheet=[210., -18.])
    else:
        raise ValueError('Unknown surface')
    v = np.stack([x, y, z], axis=-1)*1.e-3
    a, b, c, d = v[:-1, :-1], v[:-1, 1:], v[1:, 1:], v[1:, :-1]
    triangles = np.stack([a, b, c, a, c, d], axis=2).reshape(-1, 3, 3)
    block = np.zeros(a.shape[:2], int)
    if name == 'seam':
        block[:, 40:] = 1
    return (triangles, block.ravel().repeat(2), tuple(specs)), specs


def run(name, mode, ghz, threads, plan):
    if name == 'rocket':
        mesh, az, _, _ = fixture('rocket', ghz)
        blocks = None
        el = [0.]
        options = dict(PROFILES[mode])
        if not plan:
            raise ValueError('Use the archived fields from the current solver for the rocket')
    else:
        if ghz != GHZ:
            raise ValueError('Use the fixed sheet frequency')
        mesh, blocks = surface(name)
        az = .7+np.arange(120)*3
        el = [9., 31., 67.]
        options = dict(LEVELS[mode])
    options['threads'] = threads
    timed = []
    original = solver._preflight

    def measure(scene, *args, **kwargs):
        state = original(scene, *args, **kwargs)
        info = state.diagnostics['geometry_change']
        elapsed = info['seconds']
        if scene.kind=='region' or info['boundaries']==1:
            centers = state.diagnostics['max_centroid_error_m']
            np.testing.assert_allclose(centers, info['mesh_to_input']['center_m'], atol=1.e-13)
        else:
            # The old check did not respect nonregional block labels.
            from fullwave.native import project
            from fullwave.topology import norm
            points = state.mesh.triangles.mean(1)
            centers = float(norm(points-project(scene.mesh.triangles, points)[0]).max())
        alerts = []
        displacement.warnings(info, alerts)
        timed.append(dict(original_faces=len(scene.mesh.faces), mesh_faces=len(state.mesh.faces),
                          old=bool(state.k*centers > .08), center_rad=float(state.k*centers), extended=info,
                          audit_s=elapsed, geometry_alerts=alerts, k=state.k))
        return state

    FOLDER.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    with patch.object(solver, '_preflight', measure):
        result = solver.solve(mesh, [ghz], az, el, options=options, plan=plan,
                              progress=None, blocks=blocks)
    rec, = result if plan else result.diagnostics
    data, = timed
    if not plan:
        path = FOLDER/f'{name}-{mode}.npy'
        np.save(path, result.field.reshape(-1, 4))
        data['save'] = str(path)
        data['residual'] = rec['relative_residual']
    report('geometry plan' if plan else 'geometry', start, name=name, mode=mode, ghz=ghz,
           options=options, dof=rec['dof'], alerts=rec['alerts'], **data)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name', choices=CASES+('rocket',))
    p.add_argument('mode', choices=list(LEVELS)+list(PROFILES))
    p.add_argument('--plan', action='store_true')
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--ghz', type=float, default=GHZ)
    run(**vars(p.parse_args()))
