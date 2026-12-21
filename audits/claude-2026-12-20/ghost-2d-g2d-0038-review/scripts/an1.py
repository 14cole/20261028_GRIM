import sys, json, glob, os, numpy as np
sys.path.insert(0, sys.argv[1]); import mfs
o = sys.argv[2]
def rel(x, y): return abs(x-y).max(0)/abs(y).max(0)
cache = {}
def ref(c):
    fam = c['family']
    if fam == 'ring':
        eps = [complex(*v) for v in c['eps']]; mu = [complex(*v) for v in c['mu']]
        key = json.dumps([c['eps'], c['mu'], c['f']])
        if key not in cache:
            old = mfs.materials; mfs.materials = lambda *a: (eps, mu); cache[key] = np.broadcast_to(mfs.series(0, c['f']), (361, 2)); mfs.materials = old
        return cache[key]
    key = (fam, c['f'], c.get('core', 400.))
    if key not in cache:
        fn = o+'/ref-%s-%s-%s.npy' % key
        if not os.path.exists(fn): np.save(fn, mfs.solve(fam, c['f'], c.get('core', 400.), N=(400, 500), tau=(6, 6)))
        cache[key] = np.load(fn)
    return cache[key]
print('%-24s %6s %2s %-9s %-5s %10s %5s %10s %10s %6s %6s' % ('name', 'n', 'p', 'variant', 'form', 'cond', 'gate', 'VV err', 'HH err', 'wall', 'MiB'))
for f in sorted(glob.glob(o+'/g-*.json'), key=os.path.getmtime):
    if not os.path.getsize(f): print(os.path.basename(f), 'FAILED'); continue
    d = json.load(open(f)); c = d['cfg']; F = np.load(f[:-5]+'.npy'); e = rel(F, ref(c))
    print('%-24s %6d %2d %-9s %-5s %10.4g %5s %10.3e %10.3e %6.1f %6.0f' % (os.path.basename(f)[2:-5], c['n'], c.get('p', 1), c.get('variant', 'sample'), c.get('form', 'base'), d['condition'], d['gate'], e[0], e[1], d['wall'], d['rss']))
