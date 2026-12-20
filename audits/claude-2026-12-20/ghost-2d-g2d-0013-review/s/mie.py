"""Reviewer's own series for a coated magnetic circular cylinder (independent of the study's modal.py).
Time factor exp(+jwt), outgoing Hankel H2. Core radius a, shell radius b. Log-derivative (admittance) recursion with mpmath special functions at 40 digits.
Per mode n: scattered coefficient c_n = -[k0 J'(k0 b) - D J(k0 b)] / [k0 H2'(k0 b) - D H2(k0 b)], D = (1/q1) d/dr ln(field) at r=b inside,
q = mu for E along the axis, q = eps for H along the axis.  Backscatter sum S = sum_n (-1)^n c_n.
usage: mie.py EVIDENCE_DIR  -> compares S with the dense fields of mag_1100_N and their Richardson limit."""
import sys, json, numpy as np, mpmath as mp
mp.mp.dps = 40
def S(fGHz, pol, a=mp.mpf('0.045'), b=mp.mpf('0.1'), e1=mp.mpc('4.1', '-0.13'), m1=mp.mpc('1.7', '-0.03'), e2=mp.mpc('24', '-1.2'), m2=mp.mpc('2.5', '-0.08'), nmax=40):
    k0 = 2*mp.pi*mp.mpf(fGHz)*mp.mpf(10)**9/mp.mpf(299792458); k1 = k0*mp.sqrt(e1*m1); k2 = k0*mp.sqrt(e2*m2)
    q1, q2 = (m1, m2) if pol == 'E' else (e1, e2)
    J = lambda n, z: mp.besselj(n, z); Y = lambda n, z: mp.bessely(n, z); H = lambda n, z: mp.hankel2(n, z)
    d = lambda F, n, z: (F(n - 1, z) - F(n + 1, z))/2
    tot = mp.mpc(0); terms = []
    for n in range(-nmax, nmax + 1):
        # core: A J(k2 r); shell: J(k1 r) + r Y(k1 r); continuity of field and (1/q) d/dr at r=a
        m00, m01, m10, m11 = J(n, k1*a), Y(n, k1*a), k1*d(J, n, k1*a)/q1, k1*d(Y, n, k1*a)/q1; r0, r1 = J(n, k2*a), k2*d(J, n, k2*a)/q2
        det = m00*m11 - m01*m10; ab = [(r0*m11 - m01*r1)/det, (m00*r1 - m10*r0)/det]   # Cramer; the 2 by 2 is badly scaled at high order
        f = ab[0]*J(n, k1*b) + ab[1]*Y(n, k1*b); df = (ab[0]*d(J, n, k1*b) + ab[1]*d(Y, n, k1*b))*k1/q1
        D = df/f
        c = -(k0*d(J, n, k0*b) - D*J(n, k0*b))/(k0*d(H, n, k0*b) - D*H(n, k0*b)); terms.append(c); tot += (-1)**n*c
    return complex(tot), float(abs(terms[0])), float(k0)
if __name__ == '__main__':
    ev = sys.argv[1]
    for f, tagf in ((1.1, ''), (0.8, '_f0.8')):
        ser = {p: S(f, p) for p in 'EH'}; k0 = ser['E'][2]
        chk = {p: S(f, p, nmax=28)[0] for p in 'EH'}
        print('f', f, 'k0', k0, 'series E %r H %r' % (ser['E'][0], ser['H'][0]), 'last term', ser['E'][1], ser['H'][1], 'nmax 28 vs 40', abs(chk['E'] - ser['E'][0]), abs(chk['H'] - ser['H'][0]))
        dense = {}
        for N in (320, 640, 1280, 2560):
            try: dense[N] = [np.load('%s/mag_1100_%d_dense_t1%s_%s.npy' % (ev, N, tagf, c)) for c in ('VV', 'HH')]
            except FileNotFoundError: pass
        for N, (vv, hh) in dense.items():
            print(' N', N, 'angle spread VV %.1e HH %.1e' % (np.ptp(np.abs(vv))/abs(vv).mean(), np.ptp(np.abs(hh))/abs(hh).mean()), 'VV/E %r VV/H %r HH/E %r HH/H %r' % tuple(complex(np.round(x.mean()/ser[p][0], 7)) for x in (vv, hh) for p in 'EH'))
