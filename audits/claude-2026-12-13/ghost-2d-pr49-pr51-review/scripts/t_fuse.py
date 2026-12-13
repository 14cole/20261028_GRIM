"""PR 51 (fused assembly, dense block reuse) vs PR 49 on varied scenes. usage: t_fuse.py P49 P51 MATDIR"""
import sys, numpy as np
from gh import run; from scene import ghost_text; import mkscene, ref
P49, P51, MAT = sys.argv[1:4]
ANG = [7., 46., 84., 171., 217.]; OBS = [0., 60., 135., 200., 290.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
def g(n=16, **c): return ghost_text(n=n, ys=0., **c)
A = dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)])
B2 = (-.03, .03, .06, .11, 6-1j, 1.5-.2j)
cases = [
 ('bridge P1', g(**A), {}), ('bridge P2', g(**A), dict(degree=2)), ('bridge P3', g(n=8, **A), dict(degree=3)),
 ('bridge bistatic', g(**A), dict(obs=OBS)), ('bridge n=48', g(n=48, **A), {}),
 ('bridge 3 freqs', g(**A), dict(freq=[.7, 1., 2.3])),
 ('bridge inches', g(**A), dict(units='inches', freq=1/39.37007874)),
 ('one end free', g(bodies=[B0, B1], sheets=[(-.045, .03, Z)]), {}), ('both free', g(bodies=[B0, B1], sheets=[(-.035, .045, Z)]), {}),
 ('corner contact', g(bodies=[(-.12, -.045, -.054, 0., 3.4-.08j, 1+0j), B1], sheets=[(-.045, .055, Z)]), {}),
 ('eps 12 / 9, mu 2 (flagged)', g(bodies=[mat(B0, 12+0j, 1+0j), mat(B1, 9+0j, 2+0j)], sheets=[(-.045, .055, 377+0j)]), {}),
 ('eps 40 (flagged)', g(bodies=[mat(B0, 40+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)]), {}),
 ('magnetic lossy', g(bodies=[mat(B0, 1+0j, 4-1j), mat(B1, 5-2j, 3-.5j)], sheets=[(-.045, .055, Z)]), {}),
 ('two cards', g(bodies=[B0, B1], sheets=[(-.045, -.005, 60+20j), (.01, .055, 400-90j)]), {}),
 ('gap 10 um', g(bodies=[B0, B1], sheets=[(-.04499, .055, Z)]), {}),
 ('taper card', g(bodies=[B0, B1], sheets=[(-.045, .055, (30-10j, 600+100j))]), {}),
 ('reactive lossless', g(bodies=[mat(B0, 3.4+0j, 1+0j), mat(B1, 2.2+0j, 1.1+0j)], sheets=[(-.045, .055, -200j)]), {}),
 ('three bodies', g(bodies=[B0, B1, B2], sheets=[(-.045, .055, Z)]), {}),
 ('same material flag', g(**A).replace('properties: 3 16 0 2 0', 'properties: 3 16 0 1 0'), {}),
 ('table materials', g(**A).replace('10 constant 120 -35 0 0', '10 surface_impedance.csv').replace('1 3.4 -0.08 1 0', '1 radome_material.csv'), dict(freq=[.9, 1.13], extra=dict(solve=dict(material_base_dir=MAT)))),
 ('blobs + bowed + tapered card 4 GHz', mkscene.text(350), dict(freq=4.)),
 ('blobs P2 2 GHz', mkscene.text(120), dict(freq=2., degree=2)),
 ('sheet ring round cylinder', ref.circles_text(96, 128, .05, .08, 2.5-.08j, 1.1-.01j, 120-35j), {}),
]
def d(a, b, p): return np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))
print('case | unknowns | dense: p51 vs p49 (VV, HH) | reuse count | compressed: p51 vs p49 | p51 compressed vs dense | p51 disk-backed vs in-memory residual')
for name, text, kw in cases:
    kw = dict(kw); freq = kw.pop('freq', 1.); extra = kw.pop('extra', {})
    def go(root, backend, storage=None):
        e = dict(extra, dump_meta=True)
        if storage: e['options'] = dict(dense_residual_storage=storage)
        return run(root, text, freq, ANG, backend=backend, extra=e, **kw)
    a, b = go(P49, 'dense'), go(P51, 'dense')
    if a.get('error') or b.get('error'): print(name, '| p49:', a.get('error'), '| p51:', b.get('error')); continue
    c49, c51 = go(P49, 'compressed'), go(P51, 'compressed')
    comp = 'p49: %s p51: %s' % (c49.get('error'), c51.get('error')) if c49.get('error') or c51.get('error') else '%.1e %.1e | %.1e %.1e' % (d(c51, c49, 'VV'), d(c51, c49, 'HH'), d(c51, b, 'VV'), d(c51, b, 'HH'))
    m, k = go(P51, 'dense', 'memory'), go(P51, 'dense', 'disk')
    st = '%s' % (m.get('error') or k.get('error')) if m.get('error') or k.get('error') else '%.1e %.1e (reuses %s/%s)' % (d(k, m, 'VV'), d(k, m, 'HH'), m['meta'].get('assembled_system_reuses'), k['meta'].get('assembled_system_reuses'))
    print('%-34s | %5s | %.1e %.1e | %s (p49 %s) | %s | %s' % (name, b['dense_largest_system'], d(b, a, 'VV'), d(b, a, 'HH'), b['meta'].get('assembled_system_reuses'), a['meta'].get('assembled_system_reuses'), comp, st), flush=True)
