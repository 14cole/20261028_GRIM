"""Rotate every coordinate row of a .geo about the origin.  python rotate_geo.py <in.geo> <degrees> <out.geo>"""
import sys
import numpy as np
src, deg, dst = sys.argv[1], float(sys.argv[2]), sys.argv[3]; t = np.deg2rad(deg); c, s = np.cos(t), np.sin(t); out = []
for line in open(src).read().splitlines():
    p = line.split()
    if len(p) == 4:
        try:
            x1, y1, x2, y2 = map(float, p); line = " ".join("%.17g" % v for v in (c * x1 - s * y1, s * x1 + c * y1, c * x2 - s * y2, s * x2 + c * y2))
        except ValueError: pass
    out.append(line)
open(dst, "w").write("\n".join(out) + "\n")
