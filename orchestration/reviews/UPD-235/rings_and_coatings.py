"""rings_and_coatings.py CHECKOUT SEED SECONDS [coated] [bounces] [edges] [trial]: random rockets of sections, thin rings and plugs, once as ONE solid and once assembled from solids that touch. The outer shape is exactly the same, so PO alone should return the same.
Sections of equal or different radius (joints flat, with a gap up to 0.04% of the length, or on a shoulder in a bore), rings 0.02 to 1.5% of the length thick (their hole as wide as the tube, wider by a play, or narrower), a plug in a bore at the rear (flush, or it stands out).
coated: every solid carries metal, 100 + 50j ohm or 377 ohm, and the one solid the same skin at the same place. Looks from nose to tail at two roll angles, 1.5 and 4 GHz.
edges: the skin's part is taken from the one solid, so that only the edges differ (pieces of skin that a ring covers in part move the levels too, as before). trial: with the change of ties_trial.py.
Printed: looks within 1 and 3 dB of the one solid, the difference of the averages, and the rockets that are most off; THIN are those with a wall of a ring below 0.03% of the length."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']; bounces = None if 'bounces' in sys.argv else 1; coated = 'coated' in sys.argv
from GRIM_Backend.po.calculation import mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
if 'trial' in sys.argv: import ties_trial; from GRIM_Backend.po.calculation import joints; ties_trial.use(joints)
GHZ = [1.5, 4.]; Z = np.array([[(100+50j)/376.730313668]*2, [1.]*2])            # of the coatings 1 and 2; 0 is metal
def revolve(line, turn, step):
    """solid of revolution of a line (radius, height) from axis to axis or closed, with the number of the segment of each triangle"""
    out, no, cs = [], [], np.stack([np.cos(turn), np.sin(turn)], -1)
    for i, (p, q) in enumerate(zip(line[:-1], line[1:])):
        p, q = np.asarray(p, float), np.asarray(q, float); parts = max(1, int(np.ceil(abs(q[1]-p[1])/step)))
        for a, b in zip(np.linspace(0, 1, parts+1)[:-1], np.linspace(0, 1, parts+1)[1:]):
            u, v = p+(q-p)*a, p+(q-p)*b; A, D = (np.c_[x[0]*cs, np.full(len(turn), x[1])] for x in (u, v)); B, C = np.roll(A, -1, 0), np.roll(D, -1, 0)
            t = np.concatenate([np.stack([A, D, C], 1), np.stack([A, C, B], 1)]); area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1); t = t[area > 1e-15]; out.append(t); no += [i]*len(t)
    t, no = np.concatenate(out), np.array(no); return (t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]), no
def rocket(r):
    """[(line, coating)] of the solids, and the line of the one solid with the coating of each segment"""
    L = r.uniform(1., 3.); many = int(r.integers(1, 4)); R = [r.uniform(.03, .06)*L]
    for _ in range(many-1): R.append(R[-1]*(1. if r.random() < .5 else r.choice([.75, .9, 1.1, 1.3])))
    H = L-r.uniform(3, 6)*R[0]; cut = np.sort(np.r_[0., r.uniform(.15, .85, many-1)*H, H])[::-1]
    while np.min(-np.diff(cut)) < .12*H: cut = np.sort(np.r_[0., r.uniform(.1, .9, many-1)*H, H])[::-1]
    paint = lambda: int(r.integers(0, 3)) if coated else 0
    rho = (R[0]**2+(L-H)**2)/(2*R[0]); h = np.linspace(L, H, 13); nose = [(0. if i == 0 else float(np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R[0])), z) for i, z in enumerate(h)]; nose[-1] = (R[0], H)
    solids, one, skins, said = [], list(nose), [], []; alone = r.random() < .5; first = paint(); skins += [first]*(len(nose)-1); sections = []          # the nose a solid of its own, or one with the first section
    for k in range(many): sections.append((R[k], cut[k], cut[k+1], first if k == 0 and not alone else paint()))
    # outline of the whole, from top to bottom, with rings
    rings = []; 
    for (rad, top, low, c) in sections:
        if r.random() < .6:
            thick, high = L*r.choice([2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1.5e-2]), r.uniform(.02, .4)*(top-low); at = r.choice([low, r.uniform(low, top-high)]); rings.append((rad, thick, at, at+high, paint()))
    def go(p, c):
        if abs(one[-1][0]-p[0])+abs(one[-1][1]-p[1]) > 1e-12: one.append(p); skins.append(c)
    for k, (rad, top, low, c) in enumerate(sections):
        before = one[-1][0]; ring = [x for x in rings if low-1e-12 <= x[2] < top and x[0] == rad]; ring = [x for x in ring if x[3] <= top+1e-12]
        if k: go((rad, top), c if rad > before else skins[-1] if one[-1][1] != top else sections[k-1][3] if not (rings and abs(one[-1][0]-sections[k-1][0]) > 1e-12) else skins[-1])
        for x in ring[:1]: go((rad, x[3]), c); go((rad+x[1], x[3]), x[4]); go((rad+x[1], x[2]), x[4]); go((rad, x[2]), x[4]) if x[2] > low+1e-12 else None
        go((rad, low), c) if not ring or ring[0][2] > low+1e-12 else None
    return L, R, nose, sections, rings, first, alone, one, skins
def design(r):
    L, R, nose, sections, rings, first, alone, _, _ = rocket(r); solids, said = [], []; n = int(r.choice([24, 36, 48])); used = []
    pieces = ([(nose, sections[0][1], sections[0][1], first)] if alone else [])+[(None if k or alone else nose, s[1], s[2], s[3], s[0]) for k, s in enumerate(sections)]
    # outer line of each solid of the body, then the joints between them
    bodies = []
    for p in pieces:
        if len(p) == 4: bodies.append(dict(outer=list(nose), c=p[3], r=R[0]))
        else: bodies.append(dict(outer=(list(nose) if p[0] is not None else [(p[4], p[1])])+[(p[4], p[2])], c=p[3], r=p[4]))
    top_end = [(0., nose[0][1])]
    fronts = [[] for _ in bodies]; rears = [[] for _ in bodies]
    for k in range(len(bodies)-1):
        a, b = bodies[k], bodies[k+1]; z = a['outer'][-1][1]; way = str(r.choice(['flat', 'gap', 'shoulder'])); g = r.choice([1e-4, 4e-4])*L; q, d = .7*min(a['r'], b['r']), .5*min(a['r'], .4*abs(b['outer'][0][1]-b['outer'][-1][1])); said.append(way)
        if way == 'flat': rears[k], fronts[k+1] = [(0., z)], [(0., z)]
        elif way == 'gap': rears[k], fronts[k+1] = [(0., z)], [(0., z-g)]; b['outer'][0] = (b['r'], z-g)
        else: rears[k], fronts[k+1] = [(q, z), (q, z-d), (0., z-d)], [(0., z-d-g), (q+g, z-d-g), (q+g, z)]
    last = bodies[-1]; low = last['outer'][-1][1]; plug = None
    if r.random() < .4: q, d, out = .6*last['r'], .5*last['r'], r.choice([0., 0., .3])*last['r']; g = r.choice([0., 1e-4, 4e-4])*L; rears[-1] = [(q+g, low), (q+g, low+d+g), (0., low+d+g)]; plug = ([(0., low+d), (q, low+d), (q, low-out), (0., low-out)], int(r.integers(0, 3)) if coated else 0, q, out)
    else: rears[-1] = [(0., low)]
    for a, f, e in zip(bodies, fronts, rears): solids.append((([] if a['outer'][0][0] == 0. else f)+a['outer']+e, a['c']))
    if plug: solids.append(plug[:2])
    for rad, t, z0, z1, c in rings:
        play = str(r.choice(['touches', 'play', 'sunk'])); hole = rad+{'touches': 0., 'play': 3e-4*L, 'sunk': -.05*rad}[play]
        if hole < rad+t-1e-6: solids.append(([(hole, z1), (rad+t, z1), (rad+t, z0), (hole, z0), (hole, z1)], c)); used.append((rad, t, z0, z1, c)); said.append(f'ring {t*1e3:.2f} mm {play}{" at the joint" if any(abs(z0-s[2]) < 1e-9 for s in sections) else ""}')
    # the one solid: from the outer line of all, rings that are there only
    line, skin = list(nose), [first]*(len(nose)-1)
    def go(p, c):
        if abs(line[-1][0]-p[0])+abs(line[-1][1]-p[1]) > 1e-12: line.append(p); skin.append(c)
    for k, (rad, top, bottom, c) in enumerate(sections):
        x = [u for u in used if u[0] == rad and bottom-1e-9 <= u[2] < top-1e-9][:1]; prev = line[-1][0]; prev_c = skin[-1]
        go((rad, top), c if rad > prev else prev_c)
        if x:
            _, t, z0, z1, cr = x[0]; go((rad, z1), c); go((rad+t, z1), cr); go((rad+t, z0), cr)
            if z0 > bottom+1e-9: go((rad, z0), cr); go((rad, bottom), c)
            elif k == len(sections)-1 or sections[k+1][0] <= rad+1e-9: go((rad, z0), cr)            # else it stands on the wider section behind it
        else: go((rad, bottom), c)
    c = sections[-1][3]
    if plug: go((plug[2], low), c); go((plug[2], low-plug[3]), plug[1]); go((0., low-plug[3]), plug[1])
    else: go((0., low), c)
    if plug: said.append(f'plug {"flush" if not plug[3] else "stands out"}')
    turn = 2*np.pi*(np.arange(n)+.25)/n; one, no = revolve(line, turn, .08*L); T = [revolve(l, turn, .08*L)[0] for l, _ in solids]
    design.solids, design.one = solids, line; walls = [max(x for x, _ in l)-min(x for x, _ in l) for l, _ in solids if min(x for x, _ in l) > .01]; thin = min(walls, default=1.) < 3e-4*L
    text = f'L {L:.2f} m, R {"/".join(f"{x*1e3:.0f}" for x in R)} mm, {n} sides, {len(solids)} solids: '+', '.join(said)+(f'; coatings {[c for _, c in solids]}' if coated else '')
    text = ('THIN ' if thin else '')+text; return (one, np.array(skin)[no]), (np.concatenate(T), np.concatenate([np.full(len(t), c) for t, (_, c) in zip(T, solids)])), text
if __name__ == '__main__':
    end = time.time()+seconds; rows, k = [], 0
    while time.time() < end:
        one, many, text = design(np.random.default_rng([seed, k])); a = np.radians(np.arange(.7, 180., 2.)); looks = np.concatenate([np.stack([np.sin(a)*np.cos(w), np.sin(a)*np.sin(w), np.cos(a)], 1) for w in (.1, 1.)]); asp = np.tile(np.degrees(a), 2)
        bodies = [MeshBody(MeshShape(t, skin=c) if coated else MeshShape(t), bounces=bounces) for t, c in (one, many)]; field = lambda b: b.fields(looks, GHZ, workers=1, **(dict(impedance=Z) if coated else {}))[:, :, :2]; f = [field(b) for b in bodies]
        if 'edges' in sys.argv:
            real = mesh_estimate._fringe; mesh_estimate._fringe = lambda *x: tuple(0*o for o in out) if isinstance(out := real(*x), tuple) else 0*out
            try: skins = [field(b) for b in bodies]
            finally: mesh_estimate._fringe = real
            f[1] = f[1]-skins[1]+skins[0]
        p = [np.abs(x)**2 for x in f]; off = np.abs(10*np.log10(np.maximum(p[1], 1e-30)/np.maximum(p[0], 1e-30))); mean = [10*np.log10(p[1][s].mean(0)/p[0][s].mean(0)) for s in (asp < 30, (asp >= 30) & (asp < 150), asp >= 150)]
        rows.append(((off < 1).mean((0, 2)), (off < 3).mean((0, 2)), mean, text, k)); k += 1
    print(f'{tree.rsplit("/", 1)[-1]}: {len(rows)} rockets')
    one, three = np.array([x[0] for x in rows]), np.array([x[1] for x in rows]); mean = np.array([x[2] for x in rows])
    for i, g in enumerate(GHZ): print(f'  {g:g} GHz: within 1 dB {one[:, i].mean():.1%}, within 3 dB {three[:, i].mean():.1%}, worst rocket {three[:, i].min():.0%}, rockets with less than 95% within 3 dB: {(three[:, i] < .95).sum()}; averages off, median and most: ' + ', '.join(f'{n} {np.median(abs(mean[:, j, i])):.2f} {abs(mean[:, j, i]).max():.1f} dB' for j, n in enumerate(('nose', 'side', 'tail'))))
    fine = np.array(['THIN' not in x[3] for x in rows]); print(f'  without the thin ones: {fine.sum()} rockets, within 3 dB {three[fine].mean(0).round(3)}, worst {three[fine].min(0).round(2) if fine.any() else None}, averages near the nose off by {abs(mean[fine, 0]).max():.1f} dB at most')
    for x in sorted(rows, key=lambda x: x[1].min())[:8]: print(f'    {x[4]}: within 3 dB {x[1].round(2)}, nose {np.round(x[2][0], 1).tolist()}, tail {np.round(x[2][2], 1).tolist()}, {x[3]}')
