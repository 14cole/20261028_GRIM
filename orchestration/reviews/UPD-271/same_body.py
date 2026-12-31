"""same_body.py CHECKOUT OUT.pkl SCRIPT [ARGS ...]: run one of the scripts of these reviews on a checkout and keep every round body that "Solve the round body with GHOST" finds in it (SCRIPT relative to orchestration/reviews).
same_body.py compare OLD.pkl NEW.pkl: how far the bodies of two such runs lie apart. Every body is told that is found in one of them only, or lies more than 0.001 of its length elsewhere."""
import os, pickle, runpy, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))


def body(f):
    return None if f is None else dict(axis=np.array(f.axis), foot=np.array(f.foot), outline=np.array(f.outline), skin=np.array(f.skin), shown=float(f.shown), sides=np.array(f.sides, float))


def line(b):
    """The outline as points in the mesh's own frame: along the axis, and out from it."""
    along = b['foot'] @ b['axis'] + b['outline'][:, 1]
    return np.column_stack([b['outline'][:, 0], along]), b['foot'] - (b['foot'] @ b['axis']) * b['axis']


def apart(a, b):
    """The largest distance between two found bodies over the longer one's length: outlines from each other, and the axes at both ends."""
    if a['axis'] @ b['axis'] < 0: return 1.
    (p, u), (q, v) = line(a), line(b); size = max(np.ptp(p[:, 1]), np.ptp(q[:, 1]))
    ends = max(np.linalg.norm((u + z * a['axis']) - (v + z * b['axis'])) for z in (p[:, 1].min(), p[:, 1].max()))
    def far(p, q):
        x = np.concatenate([s + np.linspace(0, 1, 40)[:, None] * (e - s) for s, e in zip(p, p[1:])]); d, s = q[1:] - q[:-1], q[:-1]
        t = np.clip(np.einsum('nsi,si->ns', x[:, None] - s, d) / np.maximum(np.einsum('si,si->s', d, d), 1e-30), 0, 1); return np.linalg.norm(x[:, None] - s - t[..., None] * d, axis=2).min(1).max()
    return max(ends, far(p, q), far(q, p)) / size


if sys.argv[1] == 'compare':
    old, new = (pickle.load(open(f, 'rb')) for f in sys.argv[2:4]); n = min(len(old), len(new)); longer = max(len(old), len(new)) - n; old, new = old[:n], new[:n]          # some scripts end after a fixed time
    assert [t for t, _ in old] == [t for t, _ in new], 'the two runs saw other meshes'
    if longer: print(f'one of the two runs saw {longer} more meshes; the first {n} count')
    both = [(i, apart(a, b)) for i, ((_, a), (_, b)) in enumerate(zip(old, new)) if isinstance(a, dict) and isinstance(b, dict)]; far = np.array([d for _, d in both])
    bits = sum(all(np.array_equal(a[k], b[k]) for k in a) for (_, a), (_, b) in zip(old, new) if isinstance(a, dict) and isinstance(b, dict))
    print(f'{len(old)} meshes; found in both {len(both)}, the same to the last bit {bits}, within 1e-6 of the length {np.sum(far < 1e-6)}, 1e-5 {np.sum(far < 1e-5)}, 1e-4 {np.sum(far < 1e-4)}, 1e-3 {np.sum(far < 1e-3)}, further {np.sum(far >= 1e-3)}, largest {far.max() if len(far) else 0:.1e}')
    print(f'   only in the old one {sum(isinstance(a, dict) and not isinstance(b, dict) for (_, a), (_, b) in zip(old, new))}, only in the new one {sum(isinstance(b, dict) and not isinstance(a, dict) for (_, a), (_, b) in zip(old, new))}, in neither {sum(not isinstance(b, dict) and not isinstance(a, dict) for (_, a), (_, b) in zip(old, new))}')
    for i, d in both:
        if d >= 1e-3: print(f'   mesh {i}: {d:.1e} of the length apart; shown {old[i][1]["shown"]:.3f} and {new[i][1]["shown"]:.3f}')
    for i, ((n, a), (_, b)) in enumerate(zip(old, new)):
        if isinstance(a, dict) and not isinstance(b, dict): print(f'   mesh {i}, {n} triangles: lost, now {b}')
    sys.exit()

tree, out, script = sys.argv[1:4]; sys.path[:0] = [tree, tree + '/tools/GHOST']; sys.dont_write_bytecode = True
from GRIM_Backend.po.calculation import round_body as rb
kept, inner = [], rb.find_round_body


def outer(triangles, *rest, **more):
    try: found = inner(triangles, *rest, **more)
    except Exception as error: kept.append((len(triangles), type(error).__name__)); raise
    kept.append((len(triangles), body(found))); return found


rb.find_round_body = outer; path = os.path.join(here, '..', script); sys.argv = [path, tree, *sys.argv[4:]]
try: runpy.run_path(path, run_name='__main__')
finally: pickle.dump(kept, open(out, 'wb')); print(f'{len(kept)} meshes kept')
