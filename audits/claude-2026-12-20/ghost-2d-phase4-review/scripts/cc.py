"""Analytical accuracy on two concentric penetrable circular cylinders: each arm and the dense solve against my own series (cser.py).
usage: cc.py OUTDIR CASE R A FREQ_GHZ SHELL_RE SHELL_IM CORE_RE CORE_IM ARM...   reads OUTDIR/CASE-ARM.npy ([angle, channel]) and CASE-lu.npy
Reports, per channel: magnitude error (dB) and phase error (degrees) against the series, and the complex distance to dense."""
import sys, io, contextlib, os, numpy as np
o, case = sys.argv[1:3]; arms = sys.argv[10:]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'cser.py')).read().split("N = int(abs(k1)*R + 30)")[0]
g = {}; old = sys.argv; sys.argv = ['cser.py'] + old[3:10]
exec(compile(src, 'cser.py', 'exec'), g); sys.argv = old
N = int(abs(g['k1'])*g['R'] + 30); s = g['backscatter'](N); s2 = g['backscatter'](N+12)
print('series orders +-%d, change with 12 more orders %.1e' % (N, abs(s-s2).max()/abs(s).max()))
D = np.load(f'{o}/{case}-lu.npy').reshape(-1, 2)
def match(v):
    best = None
    for name, t in (('E-par', s[0]), ('H-par', s[1])):
        for cname, cst in (('-4j', -4j), ('4j', 4j), ('4', 4), ('-4', -4)):
            for conj in (0, 1):
                ref = np.conj(cst*t) if conj else cst*t; d = abs(v-ref).max()/abs(ref)
                if best is None or d < best[0]: best = (d, name, cname+('*' if conj else ''), ref)
    return best
refs = [match(D[:, c]) for c in range(2)]
for c in range(2): print('channel %d matches %s x %s' % (c, refs[c][2], refs[c][1]))
for arm in ['lu'] + arms:
    V = np.load(f'{o}/{case}-{arm}.npy').reshape(-1, 2); line = '%-6s' % arm
    for c in range(2):
        ref = refs[c][3]; v = V[:, c]
        line += ' | ch%d vs series: complex %.3e, magnitude %.3e dB, phase %.3e deg, spread over angle %.1e; vs dense complex %.2e' % (c, abs(v-ref).max()/abs(ref), abs(20*np.log10(abs(v)/abs(ref))).max(), abs(np.angle(v/ref, deg=True)).max(), abs(v-v.mean()).max()/abs(ref), abs(v-D[:, c]).max()/abs(D[:, c]).max())
    print(line)
