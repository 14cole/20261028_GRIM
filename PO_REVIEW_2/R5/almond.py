"""Austin IIIA. SI units, azimuth from +x, PEC, elevation 0 deg."""
from pathlib import Path
import tempfile
import time
import sys

import numpy as np


L = 9.936 * 0.0254
AZ = np.arange(361) / 2
FREQ = (3.5, 5.125, 7., 10.25)
MESHES = ((32, 20), (48, 28), (64, 36))


def almond(nx, nphi):
    """Appendix C of arXiv:1704.07128 with joins and apex enforced exactly."""
    # Use the exact aspect ratios implied by the two arcs and the 3:1 section.
    u = np.linspace(-np.pi / 2, 0., nx // 2 + 1)
    v = np.linspace(0., 7/12, nx // 2 + 1)[1:]
    t = np.r_[5/12 * np.sin(u), v]
    r = (29/150)*np.r_[np.cos(u), 25*np.sqrt(1-(v * 12/25)**2)-24]
    r[[0, -1]] = 0
    phi = 2*np.pi*np.arange(nphi)/nphi
    x = np.broadcast_to(t[:, None], (len(t), nphi))
    g = L*np.stack([x, np.outer(r, np.cos(phi)), np.outer(r/3, np.sin(phi))], -1)
    h = np.roll(g, -1, axis=1)
    a = np.stack([g[:-1], h[:-1], h[1:]], axis=2)[1:]
    b = np.stack([g[:-1], h[1:], g[1:]], axis=2)[:-1]
    triangles = np.concatenate([a,b]).reshape(-1,3,3)
    assert np.allclose(np.ptp(g.reshape(-1,3),axis=0), L*np.array([1,29/75,29/225]))
    assert (np.linalg.det(triangles) > 0).all()
    return triangles


def efie(mesh, f):
    import independent
    t = almond(*mesh)
    values = independent.solve(t, AZ, [0.], f)[:, 0, :2]
    return independent.level(values)


def po(mesh, f):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from ghost_backend.execution import options
    options.fresh_cpu_budget = lambda **kw: 1
    t = almond(*mesh)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'almond.stl'
        out = Path(tmp) / 'field.grim'
        with p.open('w') as o:
            print('solid almond', file=o)
            for tri in t:
                print('facet normal 0 0 0\nouter loop',file=o)
                for v in tri:
                    print('vertex %.17g %.17g %.17g' % tuple(v), file=o)
                print('endloop\nendfacet',file=o)
            print('endsolid almond',file=o)
        kwargs = dict(units='meters', output_grim=out, frequencies_ghz=[f],
                      azimuths_deg=AZ, elevations_deg=[0.])
        try:
            m.estimate_body_from_mesh(p, **kwargs, round_body=True)
        except ValueError as exc:
            if 'GHOST solves a round body, and this mesh has none' not in str(exc):
                raise
            print(exc)
        else:
            raise RuntimeError('round-body detection changed')
        info = m.estimate_body_from_mesh(p, **kwargs)
        assert info['triangle_count'] == len(t)
        print('PO', mesh, info['sharp_edge_count'], info['warnings'])
        with np.load(info['output']) as z:
            x = z['rcs_complex']
            print(x.shape)
        return 10*np.log10(4*np.pi*np.abs(x.reshape(len(AZ), -1)[:, :2])**2)


if __name__ == '__main__':
    for mesh in MESHES:
        for f in FREQ:
            for method in sys.argv[1:]:
                start = time.perf_counter()
                z = {'efie':efie,'po':po}[method](mesh, f)
                assert z.shape == (len(AZ), 2) and np.isfinite(z).all()
                print(method, mesh, f, z[::180], time.perf_counter()-start, flush=True)
                np.save(f'{method}_{mesh[0]}_{f}.npy', z)
