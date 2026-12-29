"""Smallest and most ordinary stack whose resonance is missed without a message."""
import sys, time, random, math, collections
import numpy as np
from freddy_rows_kit import *
from ibc.compute import compute_stack_impedance_many as solve
def rows_of(fs, st):
    L = layers_of(st); return ir.refine_stack_rows(fs, L) if hasattr(ir, 'refine_stack_rows') else ir.refine_impedance_rows(fs, lambda x: solve(x, L, 'pec'))
if __name__ == '__main__':
    rng = random.Random(int(sys.argv[3])); t0 = time.time(); tab = collections.defaultdict(lambda: [0, 0, 0, 0.]); ex = {}
    while time.time()-t0 < float(sys.argv[4]):
        lo, hi, step = rng.choice([(2, 18, .1), (2, 18, .5), (8, 12, .05), (8, 12, .5)]); a, b = rng.choice([2.2, 4.4, 9.8, 16]), rng.choice([1.05, 2.2]); tan = rng.choice([0, 1e-5, 1e-4, 1e-3]); pairs = rng.choice([1, 2, 3, 4])
        if rng.random() < .5: f0 = rng.uniform(lo, hi); q = C0/(f0*1e9)/4; da, db = q/math.sqrt(a), q/math.sqrt(b)
        else: da, db = rng.choice([1.27e-3, 1.524e-3, 3.175e-3, 6.35e-3]), rng.choice([3e-3, 5e-3, 6.35e-3, 10e-3])      # stock sheets and spacers
        st = [(complex(a, -a*tan), 1+0j, da), (complex(b, -b*tan), 1+0j, db)]*pairs; st = list(st)
        if rng.random() < .5: st += [(complex(a, -a*tan), 1+0j, da)]
        fs = np.linspace(lo, hi, round((hi-lo)/step)+1).tolist(); r = rows_of(fs, st); e, at = worst_error(r, st, lo, hi, 100001); k = (len(st), tan); tab[k][0] += 1; tab[k][1] += r.unresolved > 0; miss = r.unresolved == 0 and e > .02; tab[k][2] += miss
        if miss and e > tab[k][3]: tab[k][3] = float(e); ex[k] = (round(float(e), 3), round(float(at), 6), (lo, hi, step), r.added, [(x[0], round(x[2]*1e3, 4)) for x in st])
    print('(layers, tan): stacks, reported, missed without a message, largest error'); [print('  ', k, v) for k, v in sorted(tab.items()) if v[2]]; print('all', sum(v[0] for v in tab.values()), 'missed', sum(v[2] for v in tab.values()))
    for k in sorted(ex)[:6]: print('  ', k, ex[k])
