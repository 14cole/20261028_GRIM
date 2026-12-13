"""Independent analytic references (own derivation, e^{+jwt}, outgoing H2).
u = Ez (TM/HH) or Hz (TE/VV).  amp = -4j * sum_n s_n e^{jn(phi_obs-phi_inc)} (-1)^n
"""
import numpy as np
from scipy import special as sp
ETA0 = 376.730313668; C0 = 299792458.

def concentric(freq_hz, a, b, eps, mu, zs, te, dphi=0., nmax=None, core=True, sheet=True):
    """Core radius a (eps, mu) inside a circular sheet radius b (b>a) with sheet impedance zs."""
    k = 2*np.pi*freq_hz/C0; k1 = k*np.sqrt(eps*mu); p = eps if te else mu
    nmax = nmax or int(np.ceil(k*max(a, b)*1.5 + 25))
    total = 0j; dphi = np.atleast_1d(dphi).astype(float); out = np.zeros(len(dphi), complex)
    for n in range(-nmax, nmax + 1):
        # unknowns: A (core J_n(k1 r)), B, C (annulus J, Y), s (outer H2); incident J_n outside
        M = np.zeros((4, 4), complex); r = np.zeros(4, complex)
        J, Y, H = sp.jv, sp.yv, sp.hankel2; Jp, Yp, Hp = sp.jvp, sp.yvp, sp.h2vp
        if core == 'pec':
            M[0] = [1, 0, 0, 0]
            M[1] = [0, k*Jp(n, k*a), k*Yp(n, k*a), 0] if te else [0, J(n, k*a), Y(n, k*a), 0]
        elif core:
            M[0] = [J(n, k1*a), -J(n, k*a), -Y(n, k*a), 0]
            M[1] = [k1/p*Jp(n, k1*a), -k*Jp(n, k*a), -k*Yp(n, k*a), 0]
        else:
            M[0] = [1, 0, 0, 0]; M[1] = [0, 0, 1, 0]
        ui, dui = J(n, k*b), k*Jp(n, k*b)          # annulus basis at b
        if not sheet:
            M[2] = [0, J(n, k*b), Y(n, k*b), -H(n, k*b)]; r[2] = ui
            M[3] = [0, k*Jp(n, k*b), k*Yp(n, k*b), -k*Hp(n, k*b)]; r[3] = dui
        elif te:
            # d_r u continuous;  u_out - u_in = d_r u * eta0/(j k zs)
            M[2] = [0, k*Jp(n, k*b), k*Yp(n, k*b), -k*Hp(n, k*b)]; r[2] = dui
            c = ETA0/(1j*k*zs)
            M[3] = [0, J(n, k*b) + c*k*Jp(n, k*b), Y(n, k*b) + c*k*Yp(n, k*b), -H(n, k*b)]; r[3] = ui
        else:
            # u continuous;  d_r u_out - d_r u_in = j k eta0/zs * u
            M[2] = [0, J(n, k*b), Y(n, k*b), -H(n, k*b)]; r[2] = ui
            c = 1j*k*ETA0/zs
            M[3] = [0, k*Jp(n, k*b) + c*J(n, k*b), k*Yp(n, k*b) + c*Y(n, k*b), -k*Hp(n, k*b)]; r[3] = dui
        s = np.linalg.solve(M, r)[3]
        out += (-1.)**n * s*np.exp(1j*n*dphi)
    return -4j*out

def circles_text(n_core, n_sheet, a, b, eps, mu, zs, sheet_cw=True, nper=1, pec=False):
    lines = ['Title: concentric']
    def ring(n, radius, cw):
        t = (-1 if cw else 1)*np.arange(n)*2*np.pi/n
        # area-preserving polygon radius is NOT applied; plain inscribed polygon
        pts = radius*np.column_stack((np.cos(t), np.sin(t)))
        return ['%.15g %.15g %.15g %.15g' % (*p, *q) for p, q in zip(pts, np.roll(pts, -1, axis=0))]
    if n_core:
        lines += (['Segment: core 2', 'properties: 2 %d 0 0 0' % nper] if pec else ['Segment: core 3', 'properties: 3 %d 0 1 0' % nper]) + ring(n_core, a, True)
    if n_sheet:
        lines += ['Segment: sheet 1', 'properties: 1 %d 10 0 0' % nper] + ring(n_sheet, b, sheet_cw)
    lines += ['IBCS_Resistances:', '10 constant %.15g %.15g 0 0' % (zs.real, zs.imag),
              'Dielectrics:', '1 %.15g %.15g %.15g %.15g' % (eps.real, eps.imag, mu.real, mu.imag), '']
    return '\n'.join(lines)
