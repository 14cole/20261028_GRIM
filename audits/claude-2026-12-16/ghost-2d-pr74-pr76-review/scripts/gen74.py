"""Run lists for the PR #74 review.  usage: gen74.py SCRATCH   (writes l74s.txt l74t.txt l74x.txt; run with trun.sh LIST N OUT c74.py)
The loss of each case is chosen from a target value t of the PR criterion  t = -Im(k) L / (2 pi)  (L = core polygon perimeter), eps' = 4, mu = 1."""
import sys, numpy as np
sys.argv += ['x', 'gen', 'x']                                  # reuse the curve generator of c74.py without running a solve
R = sys.argv[1]; T = R + '/t/p74/tools/GHOST'; K0 = 2*np.pi*1e9/299792458.
src = open('c74.py').read(); ns = {'np': np}; exec(src[src.index('def gcurve'):src.index('def text_of')], ns); gcurve = ns['gcurve']
def perimeter(spec, n): p = gcurve(spec, n, 1.); return float(np.sum(np.hypot(*(np.roll(p, -1, axis=0)-p).T)))
def loss_for(t, L, f=1., er=4.):
    lo, hi = 0., 400.
    for _ in range(200):
        mid = .5*(lo+hi); v = -(K0*f*np.sqrt(complex(er, -mid))).imag*L/(2*np.pi); lo, hi = (mid, hi) if v < t else (lo, mid)
    return .5*(lo+hi)
N = 256
SH = dict(ecc=('ell:0.14:0.14', 'ell:0.098:0.098:0.03:0.01'), ell5=('ell:0.2:0.08', 'ell:0.15:0.03:0.01:0.005:8'), ell10=('ell:0.19:0.05', 'ell:0.15:0.015:0.01:0.004:3'),
          kite=('ell:0.14:0.14', 'kite:0.06:0.03:0.005:20'), thin=('ell:0.14:0.14', 'ell:0.13:0.13:0.003:0.002'), thinell=('ell:0.16:0.045', 'ell:0.15:0.035'),
          rect=('rect:0.13:0.05', 'rect:0.1:0.02:0.005:0.003:0'), star=('star:0.14', 'star:0.09:0.01:0.004'))
def line(d, tag, v, extra):
    return '%s__%s %s OUT variant=%s save=%s/out/%s/%s__%s.npz %s\n' % (tag, v, T, v, R, d, tag, v, extra)
with open('l74s.txt', 'w') as f:
    for sh, (outer, core) in SH.items():
        L = perimeter(core, N)
        for t in (0.3, 0.7, 0.95, 1.05, 1.5, 3.0):
            mat = '4,-%.10g,1,0' % loss_for(t, L); geo = 'shape=gen outer=%s cores=%s n=%d f=1 mat=%s step=15' % (outer, core, N, mat)
            for d, vs in ((1, ('standard', 'core', 'flip_core', 'flip_both')), (3, ('standard', 'flip_both'))):
                for v in vs: f.write(line('s', '%s_t%.2f_p%d' % (sh, t, d), v, geo + ' degree=%d' % d))
            if sh in ('ecc', 'ell10', 'kite') and t in (0.7, 1.05, 3.0):
                for v in ('standard', 'core', 'flip_both'): f.write(line('s', '%s_t%.2f_p2' % (sh, t), v, geo + ' degree=2'))
with open('l74t.txt', 'w') as f:       # continuity across the threshold (t = f/1 GHz), scaling, units, disconnected cores
    for sh in ('ecc', 'ell5'):
        outer, core = SH[sh]; L = perimeter(core, N); mat = '4,-%.10g,1,0' % loss_for(1., L)
        for fr in ('0.9900', '0.9990', '0.9999', '1.0001', '1.0010', '1.0100'):
            for d in (1, 2):
                for v in ('standard', 'core', 'flip_core'): f.write(line('t', 'cont_%s_f%s_p%d' % (sh, fr, d), v, 'shape=gen outer=%s cores=%s n=%d f=%s mat=%s step=15 degree=%d' % (outer, core, N, fr, mat, d)))
        for t in (0.999, 1.001):
            mat = '4,-%.10g,1,0' % loss_for(t, L)
            for sc, fr, un in (('1', '1', 'meters'), ('1000', '0.001', 'meters'), ('0.001', '1000', 'meters'), ('%.17g' % (1/.0254), '1', 'inches')):
                for v in ('core', 'standard'): f.write(line('t', 'scale_%s_t%.3f_s%s_%s' % (sh, t, sc[:6], un), v, 'shape=gen outer=%s cores=%s n=%d f=%s scale=%s units=%s mat=%s step=15' % (outer, core, N, fr, sc, un, mat)))
    # two cores in one coating.  big = resonant circle (n = 0 zero), tiny/medium second core; loss fixed by the resonance of the big one
    big = 'ell:0.098:0.098:-0.02:0'; res = '19.90317267,-8.055637001,1,0'            # -Im(k) a = 1.819 for a = 0.098
    for name, second, n2 in (('tiny', 'ell:0.012:0.012:0.105:0', 64), ('small', 'ell:0.03:0.03:0.125:0', 128), ('medium', 'ell:0.056:0.056:0.14:0', 160), ('none', '', 0)):
        outer = 'ell:0.21:0.15:0.03:0'; cores = big + ('+' + second if second else '')
        for v in ('standard', 'core', 'flip_core', 'flip_both'):
            f.write(line('t', 'two_%s' % name, v, 'shape=gen outer=%s cores=%s n=512 ncore1=%d f=1 mat=%s step=15' % (outer, cores, n2, res)))
print(open('l74s.txt').read().count('\n'), open('l74t.txt').read().count('\n'))
