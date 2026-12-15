"""Egg integration summary: every run against the dense absorbing P1 fields and the P2 absorbing reference. usage: anaI.py I_DIR E_DIR OUT.json"""
import glob, json, os, sys
import numpy as np
di, de, out = sys.argv[1:4]
def load(p):
    r = json.load(open(p))
    if r['error']: return dict(r=r)
    z = np.load(p[:-5]+'.npz'); return dict(r=r, f=z['fields'], pol=z['pol'])
def diff(a, b):
    if 'f' not in a or 'f' not in b or a['f'].shape != b['f'].shape: return None
    return max(float(np.max(abs(a['f'][a['pol'] == p]-b['f'][b['pol'] == p]))/np.max(abs(b['f'][b['pol'] == p]))) for p in ('VV', 'HH'))
dabs = load(de+'/egg_egg_p1__absorbing.json'); dstd = load(de+'/egg_egg_p1__standard.json'); p2 = load(de+'/egg_egg_p2__flip_both.json'); rows = []
runs = {os.path.basename(f)[:-5]: load(f) for f in sorted(glob.glob(di+'/*.json'))}
print('%-18s %-5s %-12s %-6s %-5s %-9s %-9s | vs dense abs | vs dense std | vs P2 ref | rank inv | retained MiB | s    | MiB' % ('run', 'tree', 'backend', 'used', 'gate', 'cond VV', 'cond HH'))
for name, x in runs.items():
    r = x['r']
    if r['error']: print('%-18s ERROR %s' % (name, r['error'][:230])); rows.append(dict(run=name, error=r['error'])); continue
    c = {k: v['condition'] for k, v in r['gate'].items()}; ref = runs.get('d_abs_bi') if name.endswith('_bi') else dabs; ref2 = runs.get('d_std_bi') if name.endswith('_bi') else dstd
    row = dict(run=name, tree=r['tree'], backend=r['backend'], used=r['used'], gate=r['gate_passed'], condition=c, vs_dense_absorbing=diff(x, ref), vs_dense_standard=diff(x, ref2), vs_p2=diff(x, p2), max_rank=r['max_rank'], inverse_rank=r['inverse_rank'],
               retained=r['retained'], coefficients=r['coefficients'], seconds=r['seconds'], peak_mib=r['peak_mib'], sha=r['sha'], dofs=r['dofs'], operators=r['operators'], warnings=r['warnings'], stages=r.get('stages'))
    rows.append(row); f = lambda v: '   -    ' if v is None else '%8.1e' % v
    print('%-18s %-5s %-12s %-6s %-5s %9.2e %9.2e | %s     | %s     | %s  | %4d %4d | %12s | %4.0f | %4.0f' % (name, r['tree'], r['backend'], r['used'], r['gate_passed'], c.get('VV', 0), c.get('HH', 0), f(row['vs_dense_absorbing']), f(row['vs_dense_standard']), f(row['vs_p2']),
          r['max_rank'], r['inverse_rank'], '+'.join('%.0f' % (b/2**20) for b in r['retained'] if b), r['seconds'], r['peak_mib']))
same = lambda a, b: a in runs and b in runs and runs[a]['r'].get('sha') == runs[b]['r'].get('sha')
print('main standard == p67 standard (bitwise):', same('c_main_std', 'c_std'), '| p67 flag-absent == p67 standard:', same('c_p67_flagabsent', 'c_std'), '| comb absorbing == p67 absorbing:', same('c_abs_comb', 'c_abs_strict'), '| strict == non-strict absorbing:', same('c_abs', 'c_abs_strict'))
json.dump(rows, open(out, 'w'), indent=1)
