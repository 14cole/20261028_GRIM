"""Compare t71.py moments with the mpmath reference lines of a log. usage: t71ref.py MOMENTS.npz MP.log"""
import sys, re, numpy as np
z = np.load(sys.argv[1]); worst = {}
for line in open(sys.argv[2]):
    m = re.match(r'(\w+) (\S+) (\d) (\d) ([SK]) (\(.*\))', line)
    if not m: continue
    kname, name, i, j, kind, v = m.groups(); v = complex(v); i, j = int(i), int(j)
    for order in (20, 36, 72):
        got = z['%s__%s__%d__1' % (kname, name, order)][0 if kind == 'S' else 1, i, j]
        scale = abs(z['%s__%s__%d__1' % (kname, name, order)][0 if kind == 'S' else 1, 0, 0])
        e = abs(got-v)/max(scale, 1e-300); key = (kname, name, kind, order); worst[key] = max(worst.get(key, 0), e)
names = sorted({k[:3] for k in worst})
print('%-34s %10s %10s %10s   (|moment - reference| / |moment_00|, worst of the (0,0), (1,2), (3,3) moments)' % ('case', 'order 20', 'order 36', 'order 72'))
for k in names: print('%-34s %10.1e %10.1e %10.1e' % (' '.join(k), *(worst.get(k+(o,), float('nan')) for o in (20, 36, 72))))
