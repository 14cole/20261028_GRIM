"""Campaign A summary: each variant against the analytic coated-cylinder series (independent, mie.py). usage: anaA.py DIR OUT.json
GHOST amplitude = -4j * series coefficient sum at backscatter; VV <-> series 'TE', HH <-> series 'TM' (calibrated on the PR's own 55-digit values, matched to 1e-13)."""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mie
d, out = sys.argv[1:3]; rows = {}
for f in sorted(glob.glob(d+'/*.json')):
    r = json.load(open(f)); tag, variant = os.path.basename(f)[:-5].split('__'); kw = r['kw']; e = dict(error=r['error'])
    if not r['error']:
        z = np.load(f[:-5]+'.npz'); eps, ei, mu, mi = [float(x) for x in kw['mat'].split(',')]; a = float(kw.get('a', .098)); b = float(kw.get('b', .14)); fr = float(kw['f'])
        s, k0 = mie.far('coat', fr, a, [180.], eps=eps+1j*ei, mu=mu+1j*mi, b=b); exact = {'VV': -4j*s['TE'][0], 'HH': -4j*s['TM'][0]}
        k = k0*np.sqrt((eps+1j*ei)*(mu+1j*mi)); k = -k if k.imag > 0 else k
        e.update(dofs=r['dofs'], used=r['used'], gate=r['gate_passed'], cond={c: v['condition'] for c, v in r['gate'].items()},
                 err={p: float(np.max(abs(z['fields'][z['pol'] == p]/exact[p]-1))) for p in ('VV', 'HH')}, per_wavelength=float(-2*np.pi*k.imag/k.real), across_core=float(-2*k.imag*a),
                 across_coat=float(-k.imag*(b-a)), exact_abs={p: abs(v) for p, v in exact.items()}, sha=r['sha'], seconds=r['seconds'])
    rows.setdefault(tag, {})[variant] = e
json.dump(rows, open(out, 'w'), indent=1)
V = ('standard', 'absorbing', 'flip_core', 'flip_outer')
print('%-30s %5s %5s %4s | %-41s | %-43s | used' % ('case', 'a/wl', 'core', 'coat', 'max condition: std absorbing core outer', 'worst field error vs series: std abs core outer'))
for tag, v in rows.items():
    if any(x.get('error') for x in v.values()) or not all(k in v for k in V): print(tag, {k: (x.get('error') or '')[:80] for k, x in v.items() if x.get('error')}, [k for k in V if k not in v]); continue
    s = v['standard']
    if 'flip_both' in v and v['absorbing']['used'] and v['flip_both']['sha'] != v['absorbing']['sha']: print('  !! patched flip_both differs from the PR absorbing mode', tag)
    if not v['absorbing']['used'] and v['absorbing']['sha'] != s['sha']: print('  !! ineligible absorbing differs from standard', tag)
    print('%-30s %5.2f %5.1f %4.1f | %9.2e %9.2e %9.2e %9.2e | %9.1e %9.1e %9.1e %9.1e | %s' % ((tag, s['per_wavelength'], s['across_core'], s['across_coat']) + tuple(max(v[k]['cond'].values()) for k in V) + tuple(max(v[k]['err'].values()) for k in V) + (v['absorbing']['used'],)))
