import sys, json
for l in sys.stdin:
    if not l.startswith('{'): print('RAW', l[-300:]); continue
    d = json.loads(l); t = d['trace']
    print(d['case'], d['arm'], d.get('n'), d.get('backend'), d.get('passed'), '%.1fs' % d['wall'], round(d['peak']), '%.2e' % d['cond'] if d.get('cond') else None, d.get('ranks'), d['error'], d['cause'], d['second'],
          'fills', t['fills'], 'refine', t['refine'], t['protect'], [w[1:4] for w in t['weights']], [e.get('transmission_corrected_columns') for e in d.get('events') or []], t['fired'][:2], d['warnings'][:2])
