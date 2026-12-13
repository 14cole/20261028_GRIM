"""Rotate every coordinate of a .geo: rot.py IN.geo OUT.geo DEGREES"""
import math, sys
a = math.radians(float(sys.argv[3])); c, s = math.cos(a), math.sin(a); out = []
for line in open(sys.argv[1]).read().replace('\r', '').split('\n'):
    p = line.split()
    try:
        v = [float(x) for x in p]; assert len(v) == 4
        line = '%.15g %.15g %.15g %.15g' % (c*v[0]-s*v[1], s*v[0]+c*v[1], c*v[2]-s*v[3], s*v[2]+c*v[3])
    except Exception: pass
    out.append(line)
open(sys.argv[2], 'w').write('\n'.join(out))
