"""finned_solids.py CHECKOUT SEED SECONDS [bounces] [flush|sunk] [other]: random rockets with fins, once as ONE solid and once assembled from solids: nose, tube (or two tubes) and every fin by itself. The shape is exactly the same, so PO alone should return the same.
The solids touch: flat, with a play up to 0.05% of the length, or the nose on a shoulder; the fins stand on the tube (flush) or go into it (sunk). other: the tube and the nose of the assembly have more corners than the one solid. Seen in planes through the axis at three roll angles, bare metal, 1.5 and 4 GHz.
Printed: looks within 1 and 3 dB of the one solid, and the difference of the averages near the nose (0 to 30 degrees), beside and near the tail."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']; bounces = None if 'bounces' in sys.argv else 1
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
GHZ = [1.5, 4.]
def closed(t):
    area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1); t = t[area > 1e-14]
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]
def ring(line, turn):
    """a line (radius, height) turned around the axis with corners at these angles: the four corners of each facet, (row, facet)"""
    line = np.asarray(line, float); at = np.stack([line[:, None, 0]*np.cos(turn), line[:, None, 0]*np.sin(turn), np.repeat(line[:, 1:], len(turn), 1)], -1); next_ = np.roll(at, -1, 1); return at[:-1], next_[:-1], at[1:], next_[1:]
def skin(a, b, c, d, keep=None):
    keep = np.ones(a.shape[:2], bool) if keep is None else keep; return np.concatenate([np.stack([a, c, d], 2)[keep], np.stack([a, d, b], 2)[keep]])
def plate(q, p, root=False):
    out = [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]+[f for i in range(4) for f in ([q[i], q[(i+1) % 4], p[(i+1) % 4]], [q[i], p[(i+1) % 4], p[i]])]
    return np.array(out+([[q[0], q[2], q[1]], [q[0], q[3], q[2]]] if root else []))
def design(r):
    L = r.uniform(1., 3.); R = r.uniform(.03, .06)*L; H = L-r.uniform(3, 6)*R; chord = r.uniform(.8, 3.5)*R; z1 = r.choice([0., r.uniform(.02, .3)*(H-chord)]); z2 = z1+chord; many = int(r.choice([3, 4, 4, 4, 6])); thick = r.uniform(.02, .12)*R; span = r.uniform(.6, 2.)*R
    top, low = -r.uniform(0, .7)*chord, min(r.uniform(-.4, .2)*chord, .2*chord); low = min(low, chord+top-.15*chord); n = int(r.choice([24, 36, 48])); a0 = r.uniform(0, 360); half = thick/2/R; centers = np.mod(np.radians(a0+360*np.arange(many)/many), 2*np.pi)
    base = 2*np.pi*np.arange(n)/n; base = base[(np.abs((base[:, None]-centers+np.pi) % (2*np.pi)-np.pi) > 1.6*half).all(1)]; turn = np.sort(np.r_[base, np.mod(centers-half, 2*np.pi), np.mod(centers+half, 2*np.pi)])
    middle = np.mod(turn+np.mod(np.roll(turn, -1)-turn, 2*np.pi)/2, 2*np.pi); isfin = np.flatnonzero((np.abs((middle[:, None]-centers+np.pi) % (2*np.pi)-np.pi) < .1*half).any(1))
    rho = (R*R+(L-H)**2)/(2*R); h = np.linspace(L, H, 13); nose = [(0. if i == 0 else np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R), z) for i, z in enumerate(h)]; nose[-1] = (R, H)
    tube = [(R, H)]+[(R, z2)]*int(z2 < H)+[(R, z1)]+[(R, 0.)]*int(z1 > 0)+[(0., 0.)]; row = [i for i in range(len(tube)-1) if tube[i] == (R, z2) and tube[i+1] == (R, z1)][0]
    line = nose+tube[1:]; a, b, c, d = ring(line, turn); keep = np.ones(a.shape[:2], bool); at = row+len(nose)-1; keep[at, isfin] = False; one = [skin(a, b, c, d, keep)]; fins = []
    sink, play = r.choice([0., .3])*R, r.choice([0., 0., 2e-4, 5e-4])*L; sink = 0. if 'flush' in sys.argv else .3*R if 'sunk' in sys.argv else sink; low = min(low, 0.) if z1 == 0 and sink else low            # nothing may come out of the rear face
    for k in isfin:
        q = np.array([a[at, k], c[at, k], d[at, k], b[at, k]]); w = np.array([np.cos(middle[k]), np.sin(middle[k]), 0.]); p = np.array([x+span*w+np.array([0, 0, s]) for x, s in zip(q, (top, low, low, top))]); one.append(plate(q, p)); root = np.array([x-sink*(w+np.array([0, 0, s])/span)+play*w*(sink == 0) for x, s in zip(q, (top, low, low, top))]); fins.append(closed(plate(root, p, True)))            # inside the tube the fin goes on as it is outside
    turn2 = turn if r.random() < .5 or 'other' not in sys.argv else np.sort(np.r_[turn, middle[np.setdiff1d(np.arange(len(turn)), isfin)][::2]])            # other corners on the flat facets
    def solid(l): 
        x, y = np.cos(turn2), np.sin(turn2); A, B, C, D = ring(l, turn); 
        if turn2 is turn: return closed(skin(A, B, C, D))
        edge = np.searchsorted(turn, turn2, side='right')-1; u0, u1 = turn[edge], turn[(edge+1) % len(turn)]; r_ = np.where(np.isclose(turn2, u0), 1., np.cos(np.mod(u1-u0, 2*np.pi)/2)/np.cos(turn2-u0-np.mod(u1-u0, 2*np.pi)/2))      # on the flat facet
        l = np.asarray(l, float); q = np.stack([l[:, None, 0]*r_*x, l[:, None, 0]*r_*y, np.repeat(l[:, 1:], len(turn2), 1)], -1); N = np.roll(q, -1, 1); return closed(skin(q[:-1], N[:-1], q[1:], N[1:]))
    way = str(r.choice(['flat', 'shoulder', 'gap'])); s, g = .6*R, r.choice([1e-4, 4e-4])*L
    if way == 'shoulder': front, rear = nose+[(.8*R, H), (.8*R, H-s), (0., H-s)], [(0., H-s-g), (.8*R+g, H-s-g), (.8*R+g, H)]+tube
    elif way == 'gap': front, rear = nose+[(0., H)], [(0., H-g), (R, H-g)]+tube[1:]
    else: front, rear = nose+[(0., H)], [(0., H)]+tube
    solids = [solid(front)]
    if r.random() < .4 and H-z2 > .2*L and way != 'shoulder': m = .5*(H+z2); solids += [solid(rear[:2]+[(R, m), (0., m)]), solid([(0., m), (R, m)]+tube[1:])]
    else: solids.append(solid(rear))
    text = f'L {L:.2f} m, R {R*1e3:.0f} mm, {many} fins {thick*1e3:.1f} mm thick, {n} sides, joint {way} {g*1e3 if way != "flat" else 0:.2f} mm, fins {"sunk" if sink else f"off by {play*1e3:.2f} mm"}, {len(solids)+many} solids, {"other corners" if turn2 is not turn else "same corners"}{", fins flush with the rear" if z1 == 0 else ""}'
    return closed(np.concatenate(one)), solids+fins, a0, many, text
end = time.time()+seconds; rows, k = [], 0
while time.time() < end:
    r = np.random.default_rng([seed, k]); one, solids, a0, many, text = design(r); a = np.radians(np.arange(.7, 180., 3.)); looks = []
    for roll in (0., .25, .5): w = np.radians(a0+roll*360/many); looks.append(np.stack([np.sin(a)*np.cos(w), np.sin(a)*np.sin(w), np.cos(a)], 1))
    looks = np.concatenate(looks); f = [MeshBody(MeshShape(t), bounces=bounces).fields(looks, GHZ, workers=1)[:, :, :2] for t in (one, np.concatenate(solids))]; p = [np.abs(x)**2 for x in f]; off = np.abs(10*np.log10(np.maximum(p[1], 1e-30)/np.maximum(p[0], 1e-30))); asp = np.tile(np.degrees(a), 3)
    mean = [10*np.log10(p[1][s].mean(0)/p[0][s].mean(0)) for s in (asp < 30, (asp >= 30) & (asp < 150), asp >= 150)]; rows.append(((off < 1).mean((0, 2)), (off < 3).mean((0, 2)), mean, text, k)); k += 1
print(f'{tree.rsplit("/", 1)[-1]}: {len(rows)} rockets')
one, three = np.array([x[0] for x in rows]), np.array([x[1] for x in rows]); mean = np.array([x[2] for x in rows])      # (rocket, sector, frequency, polarization)
for i, g in enumerate(GHZ): print(f'  {g:g} GHz: within 1 dB {one[:, i].mean():.1%}, within 3 dB {three[:, i].mean():.1%}, worst rocket {three[:, i].min():.0%}; averages off, median and most: ' + ', '.join(f'{n} {np.median(abs(mean[:, j, i])):.2f} {abs(mean[:, j, i]).max():.1f} dB' for j, n in enumerate(('nose', 'side', 'tail'))))
for x in sorted(rows, key=lambda x: x[1].min())[:5]: print(f'    {x[4]}: within 3 dB {x[1].round(2)}, nose {np.round(x[2][0], 1).tolist()}, {x[3]}')
