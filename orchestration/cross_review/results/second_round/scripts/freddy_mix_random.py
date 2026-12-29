"""Formulations with narrow limits (3-4 materials, spheres and short fibers): page's search against uniform samples in the same limits plus the same kind of refinement."""
import sys, tempfile, time
from pathlib import Path
import numpy as np
from scipy import optimize
from freddy_fast import reflection
from ibc.compute import combine_mix, UncertaintyConfig
from ibc.particle_shape import component_shape
from ibc.design_search import MixSearchRequest, run_mix_search
from ibc.ui_options import MIX_PERFORMANCE_SPEC_BY_LABEL, MIX_SCORE_MODE_OPTIONS
folder = Path(tempfile.mkdtemp(dir='.')).resolve(); fg = np.linspace(1, 20, 381); E0 = 8.8541878128e-12
cond = lambda s, inf=1.: inf - 1j*s/(2*np.pi*fg*1e9*E0)
one = 1+0j+0*fg
mats = {'epoxy': (2.9-.03j+0*fg, one), 'titanate': (90-4j+0*fg, one), 'iron': (cond(3e3, 5.), 1+4/(1+1j*fg/3.)), 'black': (cond(300., 3.), one), 'fiber': (cond(6e4), one)}
for n, (e, m) in mats.items(): (folder/f'{n}.csv').write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n' + '\n'.join(f'{f*1e9:.9g},{a.real:.12g},{a.imag:.12g},{b.real:.12g},{b.imag:.12g}' for f, a, b in zip(fg, e, m)))
spec = next(s for l, s in MIX_PERFORMANCE_SPEC_BY_LABEL.items() if s['metric_key'] == 'metal_loss_db')
r = np.random.default_rng(int(sys.argv[1]) if sys.argv[1:] else 1); start = time.time(); miss = []; n = 0; counts = []
while time.time()-start < 98:
    asp = float(r.choice([5, 10, 20])); fill = [k for k in ('titanate', 'iron', 'black', 'fiber') if r.random() < .6]
    if len(fill) < 2: continue
    lim = {'titanate': (0, 40), 'iron': (0, 45), 'black': (0, 3), 'fiber': (0, 1)}
    if r.random() < .6: lim.update(titanate=(10, 15), iron=(25, 30))
    t = float(r.choice([.08, .125, .2, .3, .4])); fc = float(r.choice([8, 10, 12, 16])); bw = float(r.choice([.5, 2., 4.])); fs = np.round(np.arange(fc-bw/2, fc+bw/2+.001, bw/10), 9)
    shape = lambda k: dict(shape='fiber', aspect=asp, orientation='random') if k == 'fiber' else {}
    comps = [dict(file=str(folder/'epoxy.csv'), parts=1., min=0., max=100., density=0.)] + [dict(file=str(folder/f'{k}.csv'), parts=1., min=float(lim[k][0]), max=float(lim[k][1]), density=0., **shape(k)) for k in fill]
    names = ['epoxy']+fill
    E = [list(np.interp(fs, fg, mats[k][0].real)+1j*np.interp(fs, fg, mats[k][0].imag)) for k in names]; M = [list(np.interp(fs, fg, mats[k][1].real)+1j*np.interp(fs, fg, mats[k][1].imag)) for k in names]
    sh = [component_shape(c) for c in comps]; lo = np.array([lim[k][0] for k in fill])/100; hi = np.array([lim[k][1] for k in fill])/100
    def own(x):
        x = np.clip(x, lo, hi)
        tab = combine_mix(list(fs), E, M, [1-x.sum(), *x], 'maxwell-garnett', sh)
        return 20*np.log10(abs(reflection(fs, 0, [('bulk', np.array(tab.eps_r), np.array(tab.mu_r), t*.0254)])[0])).max()
    req = MixSearchRequest(UncertaintyConfig(False, 0., 0., 0.), comps, list(fs), 'maxwell-garnett', False, True, None, t, {**spec, 'target': -10., 'angles': [0.], 'wave_pol': 'te'}, MIX_SCORE_MODE_OPTIONS[0], int(r.integers(1e6)), [0., *lo], [1., *hi], 400, 10, True)
    c, _, msg = run_mix_search(req); got = c[0].score_db-10; n += 1; k = int(msg.split(':')[1].split('recipes')[0].replace(',', '')); counts.append(k)
    X = lo+r.random((400, len(fill)))*(hi-lo); v = np.array([own(x) for x in X]); best = v.min(); arg = X[v.argmin()]
    for i in np.argsort(v)[:3]:
        o = optimize.minimize(lambda u: own(lo+u*(hi-lo)), (X[i]-lo)/(hi-lo), method='Nelder-Mead', options=dict(maxfev=200))
        if o.fun < best: best, arg = o.fun, np.clip(lo+o.x*(hi-lo), lo, hi)
    if got-best > .5: miss.append((got-best, f'{"+".join(names)} limits {[lim[k] for k in fill]} asp {asp:g} t {t} in {fc}±{bw/2}: page {got:.2f} dB at {np.round(100*np.array(c[0].fractions[1:]), 3)}, mine {best:.2f} dB at {np.round(100*arg, 3)}; {k} recipes'))
print(n, 'problems;', len(miss), 'missed by more than 0.5 dB; recipes evaluated: median', np.median(counts), 'share below 40:', np.mean(np.array(counts) < 40))
for d, text in sorted(miss, reverse=True)[:12]: print(f'{d:6.2f} dB', text)
