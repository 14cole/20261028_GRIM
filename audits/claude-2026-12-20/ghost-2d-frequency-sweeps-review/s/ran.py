"""Summarise recovery scenarios. usage: ran.py OUTDIR"""
import json, glob, os, sys, numpy as np
o = sys.argv[1]; J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(o + '/*.json'))}
def fld(tag, kind='result'):
    p = '%s/%s.%s.npy' % (o, tag, kind); return np.load(p) if os.path.exists(p) else None
def by_freq(j, kind='result'):
    g = j[kind]['grid']; F = fld(j['tag'], kind); out = {}
    for i, (f, a, p) in enumerate(g): out.setdefault(f, []).append(F[i])
    return {f: np.array(v) for f, v in out.items()}
clean = {k: by_freq(J[k]) for k in J if k.startswith('clean-') and J[k]['outcome'] == 'result'}
for tag, j in J.items():
    line = '%-24s %-7s' % (tag, j['outcome']); e = j.get('exception') or {}
    v = j['visits']; fs = j['frequencies']; na = len(j['angles'])
    line += ' visits %2d' % len(v)
    if j['outcome'] == 'raised':
        line += ' %s partial=%s' % (e['type'], 'none' if e['partial_none'] else ('yes' if 'partial' in j else 'n/a')) + (' failures=%s' % [(f_['frequency_ghz'], f_['error']) for f_ in e['failures']] if e.get('failures') else '') + ' chain=%s' % [c[0] for c in e['chain']]
    for kind in ('result', 'partial'):
        if kind not in j: continue
        r = j[kind]; m = r['meta']; freqs_in = list(dict.fromkeys(g[0] for g in r['grid']))
        expected = [[f, a, p] for f in freqs_in for a in j['angles'] for p in ('VV', 'HH')]
        ok_grid = r['grid'] == expected; order_ok = freqs_in == [f for f in fs if f in freqs_in]
        # compare each frequency with the clean run of the same tree and mesh options
        ckey = 'clean-%s-%s' % ({('global', None): 'g', ('adaptive', None): 'a', ('global', '1.3'): 'r', ('adaptive', '1.3'): 'ar'}[(j['options'].get('mesh', 'global'), j['options'].get('ref'))], j['tree'])
        same = {}
        if ckey in clean:
            mine = by_freq(j, kind)
            for f in freqs_in: same[f] = bool(np.array_equal(mine[f], clean[ckey][f])) if f in clean[ckey] else None
        line += ' | %s: freqs %s grid_ok %s order_ok %s whole_pairs %s co_ok %s identical_to_clean %s gate %s incomplete %s backends %s retried %s' % (kind, freqs_in, ok_grid, order_ok, all(len([g for g in r['grid'] if g[0] == f]) == 2*na for f in freqs_in),
                  all(r['co_matches_samples'].values()), ''.join('Y' if same.get(f) else 'n' for f in freqs_in), (m['quality_gate'] or {}).get('passed'), m.get('incomplete'), [u['backend'][4:] or 'lu' for u in m['units']], (m.get('frequency_execution') or {}).get('retried_frequencies'))
    line += ' | visited %s' % ''.join('%g%s%s ' % (a, b[1], c[0]) for a, b, c in v)
    print(line)
