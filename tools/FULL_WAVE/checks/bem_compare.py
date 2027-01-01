"""FULL_WAVE on the Bempp fixtures, with aligned meshes and with normal remeshing."""
import argparse
from time import perf_counter, process_time

import numpy as np

from fullwave import solve
from fullwave.assembly import waves
from fullwave.boundary import surface_system
from fullwave.direct import Stats, assemble, factor_and_solve, contract
from fullwave.regions import transmission_system
from fullwave.symmetry import Symmetry
from fullwave.topology import index

from .bem_shapes import (K, GHZ, ETA, EPS, MU, WALL, RESISTANCE, KINDS, AZ, EL,
                         STORE, shape, directions, channels, requests)
from .metrics import report


def fixed(kind, level, high, threads, *, triangles=None):
    mesh = index(shape(kind, level) if triangles is None else triangles)
    sym = Symmetry(np.zeros(3))
    if kind == 'bulk':
        data = transmission_system(mesh, sym, K, [('solid', 'air')],
                                   {'air': (1., 1.), 'solid': (EPS, MU)}, high, None)
    else:
        z = {'film': RESISTANCE, 'wall': WALL}.get(kind, 0.) / ETA
        boundary = 'sheet' if kind in ('fold', 'film') else 'skin'
        data = surface_system(mesh, sym, K, boundary, np.array([z], complex), 0., high)
    operator, j, m, blocks = data
    assert len(blocks) == 1
    r, p = directions()
    b, w = waves(mesh, j, K, r, p, magnetic=m, threads=threads)
    stats = Stats()
    Z, = assemble(operator, blocks, threads, None, stats)
    assert np.array_equal(blocks[0].rows, np.arange(len(b)))
    current = factor_and_solve(Z, b, stats)
    result = np.stack([channels(contract(w, current)),
                       channels(contract(w, current[:, :2], mono=False))])*(-1j*K/(4*np.pi))
    info = dict(faces=len(mesh.faces), unknowns=len(Z), residual=stats.residual,
                reciprocity=float(abs(result[0, :, 2]-result[0, :, 3]).max()/abs(result[0]).max()),
                symmetry=float(abs(Z-Z.T).max()/abs(Z).max()), alerts=stats.alerts)
    return result, info


def public(kind, mode, threads):
    a = shape(kind)
    controls = dict(threads=threads, quality=mode)
    args = requests(kind)
    results = [solve(a, [GHZ], AZ, EL, **args, transmitter=tx, options=controls, progress=None)
               for tx in (None, (AZ[0], EL[0]))]
    mono, bi = [r.diagnostics[0] for r in results]
    assert mono['dof'] == bi['dof']
    values = np.stack([r.field.reshape(-1, 4) for r in results])
    return values, dict(unknowns=mono['dof'], residual=max(r['relative_residual'] for r in (mono, bi)),
                        reciprocity=mono['reciprocity_relative_peak'],
                        alerts=sorted(set(mono['alerts']+bi['alerts'])))


def trial(kind, mode, level=None, threads=4):
    start, cpu = perf_counter(), process_time()
    if level is None:
        values, info = public(kind, mode, threads)
    else:
        values, info = fixed(kind, level, mode == 'high', threads)
    assert values.shape == (2, len(AZ)*len(EL), 4)
    assert np.isfinite(values).all()
    check = float(abs(values[0, 0]-values[1, 0]).max()/abs(values).max())
    assert check < .00005
    path = STORE / f'fw-{kind}-{level}-{mode}.npy'
    np.save(path, values)
    report('bem-fullwave', start, kind=kind, level=level, mode=mode, ghz=GHZ, workers=threads,
           cpu_s=process_time()-cpu, path=str(path), fixed_tx_check=check, **info)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kinds', choices=KINDS, nargs='+', default=KINDS)
    p.add_argument('--levels', type=int, choices=range(1, 4), nargs='*', default=(2, 3))
    p.add_argument('--public', choices=('survey', 'standard', 'fine'), nargs='*',
                   default=('standard', 'fine'))
    p.add_argument('--threads', type=int, default=4)
    a = p.parse_args()
    STORE.mkdir(exist_ok=True, parents=True)
    for kind in a.kinds:
        for level in a.levels:
            for mode in ('normal', 'high'):
                trial(kind, mode, level, a.threads)
        for mode in a.public:
            trial(kind, mode, threads=a.threads)


if __name__ == '__main__':
    main()
