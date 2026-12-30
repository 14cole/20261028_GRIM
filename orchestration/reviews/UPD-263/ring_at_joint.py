"""ring_at_joint.py CHECKOUT [GHZ=1.5,4] [T=2.14,0.8] [few]

A rocket body of 2 m, its tube of two solids with different coatings, and on it a thin ring of 0.1 m, a solid of its own, that ends right
at the joint of the two. The session says of UPD-263 that this one case gets slightly worse. Metal, 100 + 50j and 377 ohm in every mix with
two different tubes, the ring above and below the joint. PO alone, against GHOST's exact solution of the same outline: looks within 3 dB,
VV and HH together, drawn as several solids and as one.
"""
import os, sys, pathlib, warnings
warnings.simplefilter('ignore')
import numpy as np
tree = os.path.abspath(sys.argv[1]); opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
sys.path[:0] = [tree, tree + '/tools/GHOST']
L, R, H, JOINT, LONG = 2., .1, 1.6, .7, .1
Z = np.array([[(100 + 50j) / 376.730313668], [1.]])
NAMES = 'metal', '100+50j', '377'
DEG = np.r_[np.arange(.5, 30., .5), np.arange(30., 179.6, 1.)]


def revolve(line, turn, step):
    """The solid of a closed outline (radius, height), and the number of the piece of outline that each triangle comes from."""
    ring, out, number = np.stack([np.cos(turn), np.sin(turn)], -1), [], []
    for i, (p, q) in enumerate(zip(line[:-1], line[1:])):
        p, q = np.array(p, float), np.array(q, float)
        for a, b in (lambda s: zip(s[:-1], s[1:]))(np.linspace(0, 1, max(1, int(np.ceil(abs(q[1] - p[1]) / step))) + 1)):
            A, D = (np.c_[x[0] * ring, np.full(len(turn), x[1])] for x in (p + (q - p) * a, p + (q - p) * b))
            B, C = np.roll(A, -1, 0), np.roll(D, -1, 0)
            t = np.concatenate([np.stack([A, D, C], 1), np.stack([A, C, B], 1)])
            t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-15]
            out.append(t); number += [i] * len(t)
    t = np.concatenate(out)
    return (t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]), np.array(number)


def case(job):
    """Levels off the exact solution, (several or one, look, VV HH)."""
    from GRIM_Backend.po.calculation import round_body as rb
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    ghz, thick, upper, lower, skin, above = job
    turn = 2 * np.pi * (np.arange(48) + .25) / 48
    rho = (R * R + (L - H) ** 2) / (2 * R)
    nose = [(0. if i == 0 else float(np.sqrt(max(rho * rho - (z - H) ** 2, 0)) - (rho - R)), z) for i, z in enumerate(np.linspace(L, H, 13))]
    nose[-1] = (R, H)
    top, low = (JOINT + LONG, JOINT) if above else (JOINT, JOINT - LONG)
    line = nose + [(R, top), (R + thick, top), (R + thick, low), (R, low), (R, 0.), (0., 0.)]
    paint = [upper] * (len(nose) - 1) + [upper, skin, skin, skin, lower, lower]
    one, number = revolve(line, turn, .15)
    solids = [(revolve(nose + [(R, JOINT), (0., JOINT)], turn, .15)[0], upper), (revolve([(0., JOINT), (R, JOINT), (R, 0.), (0., 0.)], turn, .15)[0], lower),
              (revolve([(R, top), (R + thick, top), (R + thick, low), (R, low), (R, top)], turn, .15)[0], skin)]
    a = np.radians(DEG); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    part = lambda t, c: MeshBody(MeshShape(t, skin=c), bounces=1).fields(looks, [ghz], workers=1, impedance=Z)[:, 0, :2]
    several = part(np.concatenate([t for t, _ in solids]), np.concatenate([np.full(len(t), c) for t, c in solids]))
    whole = part(one, np.array(paint)[number])
    right = rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), np.array(line, float), np.array(paint), 1., 0., 48), looks, [ghz],
                             impedance=np.r_[np.zeros((1, 1)), Z].astype(complex))[:, 0, :2]
    return job, np.array([20 * np.log10(np.abs(f) / np.abs(right)) for f in (several, whole)])


def main():
    from concurrent.futures import ProcessPoolExecutor
    mixes = [(a, b, c, above) for a in range(3) for b in range(3) if a != b for c in range(3) for above in (0, 1)]
    if 'few' in sys.argv: mixes = mixes[::9]
    jobs = [(ghz, t * 1e-3, *mix) for t in map(float, opt.get('T', '2.14,0.8').split(',')) for ghz in map(float, opt.get('GHZ', '1.5,4').split(',')) for mix in mixes]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool: done = list(pool.map(case, jobs))
    name = os.path.basename(tree)
    share = lambda off, s: 100. * (np.abs(off[:, s]) < 3.).mean(axis=(1, 2))
    for thick in sorted({job[1] for job in jobs}, reverse=True):
        mine = [(job, off) for job, off in done if job[1] == thick]
        for title, s in (('all looks', DEG < 180.), ('0 to 60 degrees', DEG < 60.)):
            print(f'{name}: ring {1e3 * thick:g} mm, {title}: within 3 dB of the exact solution, several solids {np.mean([share(off, s)[0] for _, off in mine]):.1f}%, one solid {np.mean([share(off, s)[1] for _, off in mine]):.1f}%')
    for job, off in done:
        print('   %g GHz, %.2f mm, upper tube %-7s lower %-7s ring %-7s %s the joint: several %5.1f%%, one %5.1f%%; 0 to 60 degrees %5.1f%%, %5.1f%%' % (
            job[0], 1e3 * job[1], *(NAMES[k] for k in job[2:5]), 'above' if job[5] else 'below', *share(off, DEG < 180.), *share(off, DEG < 60.)))


if __name__ == '__main__':
    main()
