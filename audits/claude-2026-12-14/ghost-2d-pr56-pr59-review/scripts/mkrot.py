"""Two clockwise dielectric quadrilaterals facing each other across a gap, rotated as a whole.
usage: mkrot.py OUT.geo theta_rad gap_m N "eps1r eps1i mu1r mu1i" "eps2r eps2i mu2r mu2i" [third=1] [core=1]
third=1 adds a third body below; core=1 puts a clockwise TYPE 5 core (material 3) in the left body."""
import sys, numpy as np
out, theta, gap, n, m1, m2 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
kw = dict(a.split('=') for a in sys.argv[7:])
c, s = np.cos(theta), np.sin(theta); rot = np.array([[c, -s], [s, c]])
def seg(name, pts, props):
    p = np.array(pts) @ rot.T
    return ['Segment: %s' % name, 'properties: ' + props] + ['%.16g %.16g %.16g %.16g' % (*a, *b) for a, b in zip(p, np.roll(p, -1, axis=0))] + ['']
h = gap/2
lines = ['Title: rotated pair theta=%g gap=%g' % (theta, gap)]
lines += seg('left 3', [(-.078, -.033), (-.064, .039), (-h, .031), (-h, -.027)], '3 %d 0 1 0' % n)
lines += seg('right 3', [(h, -.027), (h, .031), (.062, .049), (.081, -.005)], '3 %d 0 2 0' % n)
mats = ['1 ' + m1, '2 ' + m2]
if kw.get('third') == '1':
    lines += seg('low 3', [(-.05, -.0335-gap-.021), (-.045, -.0335-gap), (.047, -.0335-gap), (.061, -.0335-gap-.017)], '3 %d 0 3 0' % n); mats.append('3 6 -1 1.5 -0.2')
if kw.get('core') == '1':
    lines += seg('core 5', [(-.055, -.012), (-.05, .02), (-.02, .016), (-.024, -.014)], '5 %d 0 1 3' % max(8, n//3)); mats.append('3 9 -0.5 1 0')
open(out, 'w').write('\n'.join(lines + ['Dielectrics:'] + mats + ['']))
