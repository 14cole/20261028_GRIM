"""Bodies of one solid: does a version find the same round body as another one, to the last digit?

usage: po_assembled_same.py x OUT.npz FIRST LAST     random rockets of one solid with separate or no fins, regular and irregular triangles
       po_assembled_same.py x compare OLD.npz NEW.npz
"""
from po_bodies import *
import time
if sys.argv[2] == 'compare':
    a, b = np.load(sys.argv[3]), np.load(sys.argv[4]); same = [k for k in a.files if k in b.files and np.array_equal(a[k], b[k])]
    print(len(a.files)//3, 'bodies,', len(a.files), 'arrays,', len(same), 'the same to the last digit;', [k for k in a.files if k not in same][:12])
else:
    from GRIM_Backend.po.calculation import round_body as rb
    out, begun = {}, time.time()
    for seed in range(int(sys.argv[3]), int(sys.argv[4])):
        rng = np.random.default_rng(seed); L, R = rng.uniform(1.2, 3), rng.uniform(.05, .15)
        T = rocket(sides=int(rng.integers(24, 73)), irregular_seed=None if seed % 3 else seed, fins=int(rng.choice([0, 3, 4])), L=L, R=R, nose=rng.uniform(2, 6)*R, n=int(rng.integers(8, 20)), turn=rng.uniform(0, 1), thick=rng.uniform(.003, .01), tail=str(rng.choice(['flat', 'flat', 'boat'])) if seed % 5 == 0 else 'flat')
        T = T[0] if isinstance(T, tuple) else T
        if seed % 2: T = T@rot((0, 1, 0), 90).T
        b = rb.find_round_body(T); k = f's{seed}'
        for name, value in (('outline', None if b is None else b.outline), ('skin', None if b is None else b.skin), ('foot', None if b is None else np.r_[b.foot, b.axis, b.shown, b.sides])): out[k+' '+name] = np.zeros(0) if value is None else np.asarray(value, float)
    np.savez(sys.argv[2], **out); print(len(out)//3, 'bodies,', sum(len(out[f's{s} outline']) > 0 for s in range(int(sys.argv[3]), int(sys.argv[4]))), f'found, {time.time()-begun:.0f} s')
