import sys, json
for l in sys.stdin:
    if not l.startswith('{'): print(l.strip()[:300]); continue
    d = json.loads(l); ev = d.get('events') or []
    print(d['case'], d['arm'], d['mode'], d.get('n'), d.get('backend'), 'pass', d.get('passed'), '%.1fs' % d['wall'], 'peak %d' % d['peak'], 'cond', d.get('cond') and '%.2e' % d['cond'],
          'err', d['error'], '| fired', d['trace']['fired'], '| ops', d['trace']['operators'], d['trace']['factors'], d['trace']['solves'],
          '| sampled', [e.get('max_sampled_backward_error') and '%.1e' % e['max_sampled_backward_error'] for e in ev], 'bw', [e.get('max_backward_error') and '%.1e' % e['max_backward_error'] for e in ev],
          'passes', [e.get('passes') for e in ev], 'gmres', [e.get('gmres_columns') for e in ev], '| batches', [(b['shape'], b['factor'], {k: v for k, v in b.items() if k not in ('shape', 'b', 'factor')}) for b in d['batches']][:6], d['warnings'][:3], d.get('second'))
