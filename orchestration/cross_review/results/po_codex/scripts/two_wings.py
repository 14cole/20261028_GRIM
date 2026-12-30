"""two_wings.py CHECKOUT GHZ ELEVATION TWIST: the double reflection between two airfoil fins at a right angle (300 mm chord, 300 mm span, taper 0.6), with coarse to fine meshes, against a very fine mesh."""
import sys; sys.dont_write_bytecode = True
tree, ghz, el, tw = sys.argv[1], *map(float, sys.argv[2:5]); seed = 1; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
rng = np.random.default_rng(seed)
def revolved(line, n, jitter=0., flips=False):
    a = 2*np.pi*(np.arange(n)+jitter*rng.uniform(-.5, .5, n))/n; t = []
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        p, q = (np.stack([r*np.cos(a), r*np.sin(a), np.full(n, z)], 1) for r, z in ((r0, z0), (r1, z1))); k = np.roll(np.arange(n), -1); other = rng.random(n) < .5 if flips else np.zeros(n, bool)
        for i in range(n):
            j = k[i]; quad = [p[i], p[j], q[j], q[i]]; two = ((0, 1, 2), (0, 2, 3)) if other[i] else ((0, 1, 3), (1, 2, 3))
            for c in two:
                v = np.array([quad[m] for m in c])
                if np.linalg.norm(np.cross(v[1]-v[0], v[2]-v[0])) > 1e-12: t.append(v)
    return np.array(t)
def airfoil(n, spacing, thick):
    s = np.linspace(0, 1, n+1); x = {'cosine': (1-np.cos(np.pi*s))/2, 'even': s, 'random': np.sort(np.r_[0, rng.random(n-1), 1])}[spacing]
    y = 5*thick*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); return np.r_[np.stack([x, y], 1), np.stack([x, -y], 1)[-2:0:-1]]
def wing(section, stations, sweep, taper, twist):
    rows = [];
    for u in stations:
        c = 1-(1-taper)*u; a = np.radians(twist*u); p = (section-[.25, 0])*c; rows.append(np.stack([p[:, 0]*np.cos(a)+p[:, 1]*np.sin(a)+sweep*u, np.full(len(p), 2*u), -p[:, 0]*np.sin(a)+p[:, 1]*np.cos(a)], 1))
    t = []; n = len(section)
    for A, B in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n; t += [[A[i], A[j], B[j]], [A[i], B[j], B[i]]] if rng.random() < .5 else [[A[i], A[j], B[i]], [A[j], B[j], B[i]]]
    for A, way in ((rows[0], 1), (rows[-1], -1)): t += [[A[0], A[i], A[i+1]][::way] for i in range(1, n-1)]
    return np.array(t)

def fins(n, m, th, spacing='cosine'):
    global rng
    rng = np.random.default_rng(seed); w = wing(airfoil(n, spacing, th), np.linspace(0, 1, m), .3, .6, tw)  # x chord, y span 0..2, z thickness
    one = np.stack([.1+.15*w[..., 1], .3*w[..., 2], .3*w[..., 0]], -1); two = one[..., [1, 0, 2]][:, ::-1]; return np.concatenate([one, two])
az = np.arange(5., 85.1, 2.); a, b = np.radians(az), np.radians(el); looks = np.stack([np.cos(b)*np.cos(a), np.cos(b)*np.sin(a), np.full(len(a), np.sin(b))], 1)
db = lambda v: 20*np.log10(np.maximum(abs(v), 1e-12))+10*np.log10(4*np.pi)
def bounce(t):
    shape = MeshShape(t); return MeshBody(shape, bounces=2).fields(looks, [ghz], workers=2)[:, 0, :2]-MeshBody(shape, bounces=1).fields(looks, [ghz], workers=2)[:, 0, :2]
for th in (.06, .12):
    x = db(bounce(fins(70, 25, th))); near = x > x.max()-30; row = []
    for n, m in ((8, 3), (14, 5), (24, 5), (24, 9), (40, 9)):
        off = abs(db(bounce(fins(n, m, th)))-x)[near]; row.append(f'{n}x{m}: {np.median(off):.2f} dB, {100*(off > 3).mean():.0f}% over 3')
    print(f'{tree[-4:]} {ghz:g} GHz, elevation {el:g}, twist {tw:g}, {100*th:.0f}% thick, peak {x.max():.1f} dBsm, looks within 30 dB of it: '+'; '.join(row), flush=True)
