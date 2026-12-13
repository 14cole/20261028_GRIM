"""Dense TE->TM matrix reuse (PR 51) under non-default linear-algebra settings, vs PR 49 (no reuse). usage: t_reuse.py P49 P51"""
import sys, numpy as np
from gh import run; from scene import ghost_text; import mkscene
P49, P51 = sys.argv[1:3]; ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j)
texts = {'bridge n=24': (ghost_text([B0, B1], [(-.045, .055, 120-35j)], 0., n=24), 1.), 'blobs 2 GHz': (mkscene.text(200), 2.)}
def d(a, b, p): return np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))
for name, (text, f) in texts.items():
    base = run(P49, text, f, ANG, extra=dict(dump_meta=True))
    for label, env, opts in (('mirror LU on', {'GHOST_2D_MIRROR_LU': '1'}, {}), ('mixed precision', {}, dict(linear_precision='mixed')), ('disk residual + mirror', {'GHOST_2D_MIRROR_LU': '1'}, dict(dense_residual_storage='disk')),
                             ('4 threads', {}, dict(assembly_threads=4, blas_threads=4)), ('auto backend', {}, dict(factorization='auto')), ('angle batch 2', {}, dict(angle_batch_size=2))):
        r = run(P51, text, f, ANG, env=env, extra=dict(dump_meta=True, options=opts))
        if r.get('error'): print(name, label, r['error'][:200]); continue
        print('%-12s %-24s reuses %s  p51 vs p49 default: VV %.1e HH %.1e  resid %.1e' % (name, label, r['meta'].get('assembled_system_reuses'), d(r, base, 'VV'), d(r, base, 'HH'), r['residual_norm_max']), flush=True)
