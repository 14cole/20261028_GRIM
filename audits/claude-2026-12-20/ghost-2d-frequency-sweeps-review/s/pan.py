"""Summarise plan-only probes. usage: pan.py OUTDIR"""
import json, glob, os, sys
o = sys.argv[1]; J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(o + '/*.json')}
def desc(j):
    t = j['trials'][-1] if j['trials'] else None
    # the funded pool trial is the last trial priced before the decision (the draft's serial proposal is priced with workers=1 afterwards)
    pool = [x for x in j['trials'] if x['workers'] > 1]; fund = pool[-1] if pool else t
    s = j['mode']
    if j['mode'] != 'sequential' and fund: s = 'pool w%d x%dcpu' % (fund['workers'], fund['records'][0]['cpus'])
    return s, fund
cases = 'pair-tail trap-tail blob-tail foil-tail control pair trap blob foil'.split(); grants = 'c4p4 c3p3 c2p2 c1p1 c4p2emu c3p2emu c2p1emu'.split()
print('%-10s %-8s %-9s | %-14s | %-14s | decision (draft)' % ('case', 'grant', 'cpus', 'base', 'draft'))
for c in cases:
    for g in grants:
        b = J.get('%s.%s.base' % (c, g)); p = J.get('%s.%s.p79' % (c, g))
        if not b or not p: continue
        d = p['decision'][-1] if p['decision'] else {}
        sel = ''.join(r['sel'][0] for r in sorted(desc(p)[1]['records'], key=lambda r: r['f'])) if desc(p)[1] else ''
        print('%-10s %-8s %-9s | %-14s | %-14s | %s sel=%s' % (c, g, p['cpus'][:3], desc(b)[0], desc(p)[0],
              ('serial=%s isolated=%s iso %.1f pool %.1f prop %s' % (d.get('serial'), d.get('isolated'), d.get('isolated_cost') or 0, d.get('pool_cost') or 0, '%.1f' % d['proposal_cost'] if d.get('proposal_cost') is not None else '-')) if d else 'not consulted', sel))
