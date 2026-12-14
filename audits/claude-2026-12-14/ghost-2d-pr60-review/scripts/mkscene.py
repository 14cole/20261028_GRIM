"""Scalable asymmetric scene: two different blob dielectrics, one bowed card attached to both, one free tapered card.
usage as module: text(m) with m vertices per blob (card panels scale with m)."""
import math, numpy as np
def blob(n):
    t = math.pi - 2*math.pi*np.arange(n)/n
    x = np.cos(t) + .65*np.cos(2*t) - .65 + .12*np.sin(3*t + .9)
    y = 1.5*np.sin(t) + .30*x + .15*np.cos(3*t + .4)
    return np.column_stack((x, y))
def text(m, zs=(120-35j), free_card=True):
    A = .05*blob(m) + np.array([-.10, 0.]); 
    al = np.deg2rad(40.); Rm = np.array([[np.cos(al), -np.sin(al)], [np.sin(al), np.cos(al)]])
    B = (.035*blob(m - m//7))@Rm.T + np.array([.13, .02])
    ia = int(np.argmax(A[:, 0])); ib = int(np.argmin(B[:, 0])); pa, pb = A[ia], B[ib]
    mid = .5*(pa + pb) + np.array([0., .03])
    def seg(pts, closed):
        q = list(pts) + ([pts[0]] if closed else [])
        return ['%.14g %.14g %.14g %.14g' % (*a, *b) for a, b in zip(q[:-1], q[1:])]
    nc = max(2, m//12)
    L = ['Title: two blobs and cards', 'Segment: A 3', 'properties: 3 1 0 1 0'] + seg(A, True) + ['', 'Segment: B 3', 'properties: 3 1 0 2 0'] + seg(B, True)
    t = np.linspace(0, 1, nc + 1)[:, None]
    bow = (1-t)**2*pa + 2*t*(1-t)*mid + t**2*pb          # quadratic Bezier between the two contact vertices
    L += ['', 'Segment: card 1', 'properties: 1 1 10 0 0'] + seg(bow, False)
    if free_card:
        f0, f1 = np.array([-.06, -.11]), np.array([.10, -.085])
        L += ['', 'Segment: free 1', 'properties: 1 %d 11 0 0' % nc, '%.14g %.14g %.14g %.14g' % (*f0, *f1)]
    L += ['', 'IBCS_Resistances:', '10 constant %.12g %.12g 0 0' % (zs.real, zs.imag), '11 linear 40 -10 500 80', '', 'Dielectrics:', '1 3.4 -0.08 1 0', '2 2.2 -0.18 1.1 -0.015', '']
    return '\n'.join(L)
if __name__ == '__main__':
    import sys; open(sys.argv[2], 'w').write(text(int(sys.argv[1])))
