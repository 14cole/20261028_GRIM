"""Polynomial near-integration battery for one tree: every moment recorded exactly (compare trees with t71cmp.py),
plus an independent arbitrary-precision reference (mpmath tanh-sinh, no GHOST code) for a subset when mp=1.
usage: t71.py GHOST_ROOT OUT.npz [mp=1]"""
import json, sys, time
from types import SimpleNamespace
import numpy as np
root, out = sys.argv[1:3]; kw = dict(a.split('=') for a in sys.argv[3:])
sys.path.insert(0, root)
from ghost_backend.twod import operators as op
from ghost_backend.twod import polynomial_quadrature as pq
def panel(index, start, end, degree=3):
    a, b = np.asarray(start, float), np.asarray(end, float); v = b-a; L = np.linalg.norm(v)
    return SimpleNamespace(panel_index=index, p0=a, p1=b, length=L, normal=np.array([-v[1], v[0]])/L, node_ids=tuple(4*index+i for i in range(degree+1)))
def weld(o, s, oe, se):          # share a mesh node between an end of o and an end of s
    ids = list(s.node_ids); ids[se] = o.node_ids[oe]; s.node_ids = tuple(ids); return s
rng = np.random.default_rng(7101)
def cases():
    """(name, obs, src, intervals)"""
    L = .004; base = np.array([.3, -.2])
    def seg(i, p, ang, length, deg=3): d = length*np.array([np.cos(ang), np.sin(ang)]); return panel(i, p, np.asarray(p)+d, deg)
    o = seg(0, base, .3, L)
    yield 'self', o, o, ((0., 1.), (0., 1.))
    yield 'self_sub', o, o, ((.25, .75), (.25, .75))
    yield 'self_sub_edge', o, o, ((0., .125), (0., .125))
    for name, ang in (('straight', .3), ('right', .3+np.pi/2), ('obtuse', .3+2.2), ('acute30', .3+np.pi-np.pi/6), ('acute5', .3+np.pi-np.pi/36), ('acute1', .3+np.pi-np.pi/180), ('reflex', .3-2.5)):
        for ratio in (1., .37, 3.1):
            s = weld(o, seg(1, o.p1, ang, L*ratio), 1, 0)
            yield 'touch_%s_r%g' % (name, ratio), o, s, ((0., 1.), (0., 1.))
            yield 'touch_%s_r%g_T' % (name, ratio), s, o, ((0., 1.), (0., 1.))
            yield 'touch_%s_r%g_sub' % (name, ratio), o, s, ((.5, 1.), (0., .5))
            yield 'touch_%s_r%g_far' % (name, ratio), o, s, ((0., .5), (.5, 1.))     # same pair, not touching sub-intervals: regular
    s = seg(2, o.p0 - L*np.array([np.cos(1.1), np.sin(1.1)]), 1.1, L); weld(o, s, 0, 1)
    yield 'touch_start', o, s, ((0., 1.), (0., 1.))
    for gap in (1e-1, 1e-2, 1e-3, 1e-5):                                             # parallel and skew near, never touching
        yield 'near_par_%g' % gap, o, seg(3, o.p0 + gap*L*o.normal, .3, L), ((0., 1.), (0., 1.))
        yield 'near_skew_%g' % gap, o, seg(4, o.p1 + gap*L*np.array([np.cos(.3), np.sin(.3)]), 1.4, .7*L), ((0., 1.), (0., 1.))
    for i in range(12):
        p = base + L*rng.uniform(-2, 2, 2); yield 'random_%d' % i, o, seg(10+i, p, rng.uniform(0, 6.28), L*rng.uniform(.3, 3)), ((0., 1.), (0., 1.))
record, digests, info = {}, {}, {}
t0 = time.perf_counter()
for kname, k in (('real', 45.), ('lossy', 31.-3j), ('strong', 140.-60j), ('low', .7)):
    for name, o, s, iv in cases():
        task = pq._Task(0, 0, 0, iv); pq._classify(task, o, s)
        for order in (20, 36, 72):
            for derivative in (True, False):
                table = pq._table_for_ends(k, o.p0[None], o.p1[None], s.p0[None], s.p1[None])
                key = '%s|%s|%d|%d' % (kname, name, order, derivative)
                try: m = pq._evaluate_chunk([task], [(o, s)], k, derivative, order, task.kind, task.shared, table=table)[0]
                except Exception as e: info[key] = '%s: %s' % (type(e).__name__, e); continue
                record[key] = m; info[key] = task.kind
# batches: the same tasks evaluated together and one at a time must agree exactly
batch = {}
for kname, k in (('real', 45.), ('lossy', 31.-3j)):
    for kind in ('same', 'regular', 'shared'):
        group = [(n, o, s, iv) for n, o, s, iv in cases()]
        tasks, pairs = [], []
        for n, o, s, iv in group:
            t = pq._Task(len(pairs), len(pairs), 0, iv); pq._classify(t, o, s)
            if t.kind == kind and (kind != 'shared' or t.shared == (True, False)): tasks.append(t); pairs.append((o, s)); t.pair = len(pairs)-1
        if not tasks: continue
        tasks = (tasks*40)[:150]
        for i, t in enumerate(tasks): pass
        together = pq._evaluate_chunk(tasks, pairs, k, True, 20, kind, tasks[0].shared)
        single = np.stack([pq._evaluate_chunk([t], pairs, k, True, 20, kind, t.shared)[0] for t in tasks])
        batch['%s|%s' % (kname, kind)] = dict(tasks=len(tasks), identical=bool(np.array_equal(together, single)), max_rel=float(np.max(abs(together-single))/np.max(abs(single))))
# custom nodes: the unshortened self rule must reproduce the default exactly; node arrays must be untouched
custom = {}
o = panel(0, (10., -10.), (10.003, -10.009))
for order in (20, 36, 72):
    nodes = pq._nodes(order, True); snap = [q.copy() for q in nodes]; h = len(nodes[0])//2
    custom['mirror_%d' % order] = bool(np.array_equal(nodes[0][h:], nodes[1][:h]) and np.array_equal(nodes[1][h:], nodes[0][:h]) and np.array_equal(nodes[2][h:], nodes[2][:h]))
    for k in (45., 31.-3j):
        t = pq._Task(0, 0, 0, ((0., 1.), (0., 1.))); pq._classify(t, o, o)
        a = pq._evaluate_chunk([t], [(o, o)], k, True, order, 'same', None)[0]
        try: b = pq._evaluate_chunk([t], [(o, o)], k, True, order, 'same', None, nodes=nodes)[0]; custom['custom_equals_default_%d_%s' % (order, k)] = bool(np.array_equal(a, b))
        except TypeError as e: custom['custom_equals_default_%d_%s' % (order, k)] = 'nodes argument: %s' % e
    custom['nodes_untouched_%d' % order] = all(np.array_equal(x, y) for x, y in zip(nodes, snap))
# box moments (the P1 route's quadrature also changed in this PR)
box = {}
for k in (17., 13.-.42j):
    for order in (8, 16):
        obs = [panel(i, rng.uniform(-.1, .1, 2), rng.uniform(-.1, .1, 2)) for i in range(40)]; src = [panel(100+i, rng.uniform(.15, .3, 2), rng.uniform(.15, .3, 2)) for i in range(40)]
        for d in (True, False):
            for ws, wk in ((True, True), (False, True), (True, False)):
                record['box|%s|%d|%d|%d%d' % (k, order, d, ws, wk)] = np.asarray(op._box_monomial_moments(obs, src, k, d, order, ws, wk))
seconds = time.perf_counter()-t0
ref = {}
if kw.get('mp') == '1':
    import mpmath as mp
    mp.mp.dps = 30
    def reference(o, s, k, derivative, i, j, kind):
        """L_o L_s int int x^i y^j K, tanh-sinh with breaks at the singular line or corner."""
        k = mp.mpc(k.real, k.imag) if isinstance(k, complex) else mp.mpf(k)
        p0o, so, p0s, ss = [[mp.mpf(float(v)) for v in a] for a in (o.p0, o.p1-o.p0, s.p0, s.p1-s.p0)]
        n = [mp.mpf(float(v)) for v in (o.normal if derivative else s.normal)]
        def f(x, y):
            dx = p0o[0]+x*so[0]-p0s[0]-y*ss[0]; dy = p0o[1]+x*so[1]-p0s[1]-y*ss[1]; r = mp.sqrt(dx*dx+dy*dy)
            if kind == 'S': v = mp.mpc(0, .25)*mp.hankel2(0, k*r)
            else:
                v = mp.mpc(0, .25)*k*mp.hankel2(1, k*r)*(dx*n[0]+dy*n[1])/r
                if derivative: v = -v
            return x**i * y**j * v
        if o is s: inner = lambda x: mp.quad(lambda y: f(x, y), [0, x, 1])
        else: inner = lambda x: mp.quad(lambda y: f(x, y), [0, mp.mpf(1)/2, 1])
        return complex(mp.quad(inner, [0, mp.mpf(1)/2, 1])*mp.mpf(float(o.length))*mp.mpf(float(s.length)))
    want = ('self', 'touch_right_r1', 'touch_obtuse_r0.37', 'touch_acute30_r1', 'near_par_0.1', 'near_skew_0.01', 'random_3')
    for kname, k in (('real', 45.), ('lossy', 31.-3j)):
        for name, o, s, iv in cases():
            if name not in want: continue
            for (i, j) in ((0, 0), (1, 2), (3, 3)):
                for kind in ('S', 'K'):
                    if kind == 'K' and o is s: continue
                    v = reference(o, s, k, True, i, j, kind); ref['%s|%s|%d%d|%s' % (kname, name, i, j, kind)] = [v.real, v.imag]
                    print(kname, name, i, j, kind, v, flush=True)
np.savez_compressed(out, **{k.replace('|', '__'): v for k, v in record.items()})
json.dump(dict(info=info, batch=batch, custom=custom, seconds=seconds, reference=ref), open(out.replace('.npz', '.json'), 'w'), indent=1)
print(len(record), 'records', round(seconds, 1), 's', batch, custom)
