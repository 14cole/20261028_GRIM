"""How far flat triangles put a metal sphere off, up to the limit that the tab names: averages over azimuth for many elevations."""
import os, sys, tempfile, time
from pathlib import Path
sys.argv = [sys.argv[0]] + sys.argv[1:]
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'po_sphere.py')).read().split("d = Path(tempfile")[0])
d = Path(tempfile.mkdtemp()); kind = sys.argv[1]


def turned(t, seed):
    q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(3, 3))); q *= np.sign(np.linalg.det(q)); return t @ q.T


def globe(rings, sides):                         # as CAD programs often draw it
    th, ph = np.linspace(0, np.pi, rings+1), np.linspace(0, 2*np.pi, sides, endpoint=False)
    p = np.stack([np.outer(np.sin(th), np.cos(ph)), np.outer(np.sin(th), np.sin(ph)), np.outer(np.cos(th), np.ones(sides))], -1)
    t = []
    for i in range(rings):
        for j in range(sides):
            a, b, c, e = p[i, j], p[i+1, j], p[i+1, (j+1) % sides], p[i, (j+1) % sides]
            if i: t.append([a, b, e])
            if i < rings-1: t.append([b, c, e])
    return np.array(t)


meshes = {'octa': ball(4), 'octa_turned': turned(ball(4), 3), 'globe': globe(32, 64), 'globe_turned': turned(globe(32, 64), 3)}
t = meshes[kind]; f = str(d/'s.stl'); write_stl(f, t)
limit = m.MeshShape(t).coarse_above_ghz()
fr = tuple(np.round(limit*np.array([.05, .1, .15, .2, .3]), 3)); az = tuple(np.arange(0, 360, 1.)); el = tuple(np.arange(-80, 81, 10.))
start = time.time(); out = str(d/'o.grim')
m.estimate_body_from_mesh(mesh=f, units='meters', frequencies_ghz=fr, azimuths_deg=az, elevations_deg=el, output_grim=out, bounces=1)
g = RcsGrid.load(out); p = np.asarray(g.rcs_power)[..., 0]; w = np.cos(np.radians(el))
print(f'{kind}: {len(t)} triangles, limit {limit:.2f} GHz ({time.time()-start:.0f} s)')
for i, x in enumerate(fr):
    e = exact(1., x*1e9); cut = 10*np.log10(p[:, :, i].mean(0)) - e; level = 10*np.log10(np.maximum(p[:, :, i], 1e-9)) - e
    print(f'  {x/limit:.2f} of the limit ({x:.2f} GHz): averages over azimuth {cut.min():+.2f} to {cut.max():+.2f} dB (at elevation {el[int(np.argmax(abs(cut)))]:+.0f}), over all directions '
          f'{10*np.log10((p[:, :, i]*w).sum()/w.sum()/len(az)) - e:+.2f} dB, median {np.median(level):+.2f} dB, single looks 5-95 %: {np.percentile(level,5):+.1f} to {np.percentile(level,95):+.1f} dB')
