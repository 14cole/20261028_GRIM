"""one_surface.py CHECKOUT SEED COUNT [show]: rockets drawn as ONE closed surface with fairings, strakes, conduits, canards and wings of random width, height and number: the outline that "Solve the round body with GHOST" finds against the rocket without them.
The surface is a height over angle and length, so every side wall of a part leans by one cell (2.5 degrees). "Covered" is the largest share of the directions that parts cover at one height; from about half on it is no longer clear what the round body is."""
import sys, time, warnings
warnings.simplefilter('ignore'); sys.dont_write_bytecode = True; tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); show = sys.argv[4:] == ['show']; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
SIDES = 144
def surface(radius, z):
    """triangles of the closed surface with these radii (row, side), closed by flat faces at both ends"""
    turn = 2*np.pi*np.arange(SIDES)/SIDES; p = np.stack([radius*np.cos(turn), radius*np.sin(turn), np.repeat(z[:, None], SIDES, 1)], -1)
    a, b, c, d = p[:-1], np.roll(p, -1, 1)[:-1], p[1:], np.roll(p, -1, 1)[1:]; low, high = np.array([0, 0, z[0]]), np.array([0, 0, z[-1]])
    t = np.concatenate([np.stack([a, b, d], 2).reshape(-1, 3, 3), np.stack([a, d, c], 2).reshape(-1, 3, 3), np.stack([np.roll(p[0], -1, 0), p[0], np.broadcast_to(low, p[0].shape)], 1), np.stack([p[-1], np.roll(p[-1], -1, 0), np.broadcast_to(high, p[0].shape)], 1)])
    return t[np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1) > 1e-13]
def radius_at(r, level, heights):
    """largest radius of the outline at these heights"""
    low, high = np.minimum(level[:-1], level[1:]), np.maximum(level[:-1], level[1:]); part = np.clip((heights[:, None]-level[:-1])/np.where(level[1:] == level[:-1], 1, level[1:]-level[:-1]), 0, 1)
    return np.where((heights[:, None] >= low) & (heights[:, None] <= high), r[:-1]+part*(r[1:]-r[:-1]), 0).max(1)
rng = np.random.default_rng(seed); told = {}; longest = 0.
for number in range(count):
    length, radius = rng.uniform(1., 3.), rng.uniform(.05, .15); nose = rng.uniform(.15, .4)*length; tail = rng.uniform(0, .15)*length*(rng.random() < .4)
    breaks = [0., length]; parts = []
    for _ in range(int(rng.integers(1, 4))):
        kind = rng.choice(['fins', 'conduit', 'fairing', 'strakes']); n = int(dict(fins=rng.choice([2, 3, 4, 6, 8]), conduit=rng.integers(1, 3), fairing=rng.integers(1, 4), strakes=rng.choice([2, 4]))[kind])
        width = dict(fins=rng.uniform(2.5, 8), conduit=rng.uniform(5, 25), fairing=rng.uniform(20, 100), strakes=rng.uniform(2.5, 6))[kind]; high = dict(fins=rng.uniform(.5, 3)*radius, conduit=rng.uniform(.02, .3)*radius, fairing=rng.uniform(.02, .6)*radius, strakes=rng.uniform(.1, .5)*radius)[kind]
        long = dict(fins=rng.uniform(.05, .15), conduit=rng.uniform(.3, .75), fairing=rng.uniform(.1, .5), strakes=rng.uniform(.2, .6))[kind]*length; low = rng.uniform(.002, max(.003, length-nose*.6-long)) if kind != 'fins' or rng.random() < .5 else .002
        parts.append((low, min(low+long, length*.97), n, min(width, .9*360/n), high, rng.uniform(0, 360), kind)); breaks += [low, low+2e-3, parts[-1][1]-2e-3, parts[-1][1]]
    z = np.unique(np.round(np.concatenate([breaks, np.linspace(0, length, 60), length-nose*(1-np.cos(np.linspace(0, np.pi/2, 16)))]), 6)); z = z[(z >= 0) & (z <= length)]; z = z[np.r_[True, np.diff(z) > 5e-4]]; z[-1] = length
    plain = np.where(z > length-nose, radius*np.sqrt(np.clip(1-((z-length+nose)/nose)**2, 0, 1)), radius); plain = np.where(z < tail, radius*(.7+.3*z/max(tail, 1e-9)), plain); plain[-1] = 1e-6*radius
    r = np.repeat(plain[:, None], SIDES, 1); angle = 360*np.arange(SIDES)/SIDES; covered = np.zeros((len(z), SIDES), bool)
    for low, high_z, n, width, high, first, kind in parts:
        for k in range(n):
            here = abs((angle-first-360*k/n+180) % 360-180) <= width/2; rows = (z >= low+1.9e-3) & (z <= high_z-1.9e-3); r[np.ix_(rows, here)] = np.maximum(r[np.ix_(rows, here)], plain[rows, None]+high); covered[np.ix_(rows, here)] = True
    t = surface(r, z); begun = time.time(); body = rb.find_round_body(MeshShape(np.asarray(t, np.float32).astype(float)).triangles); longest = max(longest, time.time()-begun); share = covered.mean(1).max(); group = min(int(share*4), 3)
    if body is None: result = 'none'
    else:
        o = body.outline; at = np.linspace(.01, .99, 400)*length; rows = np.interp(at, z, plain); level = o[:, 1]-o[:, 1].min()
        mine, mirrored = radius_at(o[:, 0], level, at), radius_at(o[:, 0], level, length-at); worst = min(abs(mine-rows)[abs(np.gradient(rows, at)) < 1].max(), abs(mirrored-rows)[abs(np.gradient(rows, at)) < 1].max()); result = 'right' if worst < .01*radius+1e-4 and abs(np.ptp(o[:, 1])/length-1) < 5e-3 else 'OFF'
    told.setdefault(group, {}).setdefault(result, 0); told[group][result] += 1
    if show and result != 'right': print(f'   {number}: {result}, covered {share:.0%}, {len(t)} triangles, radius {1e3*radius:.0f} mm, parts {[(k, n, round(w), round(1e3*h)) for _, _, n, w, h, _, k in parts]}' + (f', off by up to {1e3*worst:.1f} mm' if body else ''), flush=True)
print(f'{tree.rsplit("/", 1)[-1]} seed {seed}, {count} rockets, longest search {longest:.1f} s:', '; '.join(f'{("under 25", "25 to 50", "50 to 75", "over 75")[g]}% covered: {told[g]}' for g in sorted(told)))
