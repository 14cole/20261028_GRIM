"""Independent asymmetric test geometries: a smooth quadratic warp + rotation of an existing .geo (topology and property lines kept).
usage: mkwarp.py IN.geo OUT.geo SEED    u' = u + a v^2 + b u v, v' = v + c u^2 + d u v on the unit-normalised bounding box, then rotation by theta."""
import sys, re, numpy as np
src, out, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); rng = np.random.default_rng(seed)
a, b, c, d = rng.uniform(-.22, .22, 4); theta = rng.uniform(.2, 2.9); lines = open(src).read().replace('\r', '').split('\n')
num = re.compile(r'^\s*(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s*$'); pts = []; stop = False
for l in lines:
    if l.strip().lower().startswith(('dielectrics', 'ibcs', 'materials')): stop = True
    m = num.match(l)
    if m and not stop: pts += [(float(m[1]), float(m[2])), (float(m[3]), float(m[4]))]
p = np.array(pts); lo, hi = p.min(0), p.max(0); cen = (lo+hi)/2; L = float((hi-lo).max())
def f(x, y):
    u, v = (x-cen[0])/L, (y-cen[1])/L; u2, v2 = u + a*v*v + b*u*v, v + c*u*u + d*u*v
    return cen[0] + L*(np.cos(theta)*u2 - np.sin(theta)*v2), cen[1] + L*(np.sin(theta)*u2 + np.cos(theta)*v2)
res = []; stop = False
for l in lines:
    if l.strip().lower().startswith(('dielectrics', 'ibcs', 'materials')): stop = True
    m = num.match(l)
    if m and not stop:
        x1, y1 = f(float(m[1]), float(m[2])); x2, y2 = f(float(m[3]), float(m[4])); res.append('%.16g %.16g %.16g %.16g' % (x1, y1, x2, y2))
    else: res.append(l)
open(out, 'w').write('\n'.join(res)); print(out, 'pairs', len(pts)//2, 'L', L, 'abcd', np.round([a, b, c, d], 3), 'theta', round(theta, 3))
