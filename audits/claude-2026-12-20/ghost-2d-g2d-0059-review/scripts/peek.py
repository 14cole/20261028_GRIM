import sys, json
for line in sys.stdin:
    if not line.startswith('{'): print(line[:300]); continue
    d = json.loads(line); print(d['case'], d['arm'], d['n'], d['backend'], d['passed'], '%.1fs' % d['wall'], '%.0fMiB' % d['peak'], '%.2e' % d['cond'], d['regular'], d['radial'], d['ranks'], {k: round(v, 1) for k, v in d['stages'].items() if v > .5})
