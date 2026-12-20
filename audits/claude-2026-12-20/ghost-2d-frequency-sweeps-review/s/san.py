"""Budget scan summary. usage: san.py OUTDIR"""
import json, glob, os, sys
o = sys.argv[1]; J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(o + '/*.json')}
def d(j):
    if j['outcome'] == 'raised': return 'refused:' + j['exception'][0]
    pool = [x for x in j['trials'] if x['workers'] > 1]
    if j['mode'] == 'sequential': return 'seq'
    f = pool[-1]; return 'w%d[%s]%s' % (f['workers'], ''.join(r['sel'][0] if r['sel'] else '?' for r in sorted(f['records'], key=lambda r: r['f'])), 'D' if any(r['disk'] for r in f['records']) else '')
def parts(t):
    x = t.split('.'); return x[0], '.'.join(x[1:-2]), x[-2]
keys = sorted({parts(t) for t in J}, key=lambda k: (k[0], k[2], float(k[1][1:]) if k[1][0] == 'b' else 100 + float(k[1][1:])))
for c, b, g in keys:
    B = J.get('%s.%s.%s.base' % (c, b, g)); P = J.get('%s.%s.%s.p79' % (c, b, g))
    if not B or not P: continue
    dec = P['decision'][-1] if P['decision'] else None; s = ''
    if dec:
        frac = dec['isolated_cost']/dec['pool_cost'] if dec['pool_cost'] else 0
        s = 'isolated %s share %.2f cutoff %.2f' % (dec['isolated'], frac, dec['funded_cpus']/min(dec['cores'], 4))
        if dec['proposal_cost'] is not None:
            prop = P['trials'][-1]['records']; s += ' proposal/isolated %.2f serial=%s proposal mem max %.2f sel %s' % (dec['proposal_cost']/dec['isolated_cost'], dec['serial'], max(max(r['mem'], r['paired'] or 0) for r in prop), ''.join(sorted({r['sel'][0] for r in prop})))
    print('%-10s %-6s %-8s base %-22s draft %-22s %s %s' % (c, b, g, d(B), d(P), 'CHANGED' if d(B) != d(P) else '', s))
