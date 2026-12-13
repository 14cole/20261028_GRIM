"""Scale the panel counts of a .geo by a factor: scale.py IN.geo OUT.geo FACTOR"""
import sys
src, dst, factor = sys.argv[1], sys.argv[2], float(sys.argv[3]); out = []
for line in open(src).read().replace('\r', '').split('\n'):
    if line.startswith('properties:'):
        p = line.split(); v = int(p[2]); p[2] = str((1 if v > 0 else -1)*max(1, round(abs(v)*factor))); line = ' '.join(p)
    out.append(line)
open(dst, 'w').write('\n'.join(out))
