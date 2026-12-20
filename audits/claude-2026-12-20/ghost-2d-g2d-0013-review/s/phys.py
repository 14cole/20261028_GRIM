"""Reviewer's physical checks on dense fields: duality (exchange eps and mu: VV and HH must exchange) and mesh convergence with Richardson extrapolation.  usage: phys.py E_DIR"""
import sys, numpy as np
e = sys.argv[1]; L = lambda tag, c: np.load('%s/%s_%s.npy' % (e, tag, c))
print('duality: max |VV_dual - HH| / peak, |HH_dual - VV| / peak')
for c in ('ferrite_1400_360', 'ferrite_1400_720', 'gap_1130_432', 'gap_1130_864', 'mag_1100_640'):
    v, h, vd, hd = L(c + '_dense_t1', 'VV'), L(c + '_dense_t1', 'HH'), L(c + '_dense_t1_dual', 'VV'), L(c + '_dense_t1_dual', 'HH')
    print(' %-18s %.2e %.2e   (for scale VV vs HH differ by %.2e)' % (c, abs(vd - h).max()/abs(h).max(), abs(hd - v).max()/abs(v).max(), abs(v - h).max()/abs(h).max()))
print('convergence: channel-peak complex difference between meshes; order = log2(d(N,2N)/d(2N,4N)); Richardson limit R = f4 + (f4 - f2)/3')
for fam, Ns in (('ferrite_1400', (360, 720, 1440)), ('gap_1130', (432, 864, 1728)), ('mag_1100', (320, 640, 1280))):
    for ch in ('VV', 'HH'):
        f = [L('%s_%d_dense_t1' % (fam, N), ch) for N in Ns]; pk = abs(f[2]).max(); d1, d2 = abs(f[1] - f[0]).max()/pk, abs(f[2] - f[1]).max()/pk; R = f[2] + (f[2] - f[1])/3
        err = [abs(x - R).max()/pk for x in f]; i = int(abs(f[2] - R).argmax())
        db = 20*np.log10(abs(f[2])/abs(R)); ph = np.degrees(np.angle(f[2]/R)); floor = 20*np.log10(abs(R).min()/pk)
        print(' %-13s %s  d %.2e %.2e order %.2f  error vs R: %.2e %.2e %.2e  finest: max |dB| %.5f max |deg| %.4f worst angle %d  floor %.1f dB' % (fam, ch, d1, d2, np.log2(d1/d2), *err, abs(db).max(), abs(ph).max(), i, floor))
