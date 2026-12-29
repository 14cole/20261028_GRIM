"""Own fast stack solution (numpy): impedance transformation through each layer; checked against tmm.py below."""
import numpy as np
C = 299792458.0; ETA = 376.730313668
def reflection(f_ghz, theta_deg, layers, pol='te', backing='pec'):
    """Complex reflection coefficient of the stack; f broadcast with the layer values. layers outer first."""
    f = np.asarray(f_ghz, float); k0 = 2*np.pi*f*1e9/C
    s = np.sin(np.radians(theta_deg)); c = np.cos(np.radians(theta_deg))
    z0 = ETA/c if pol == 'te' else ETA*c
    z = 0j*f if backing == 'pec' else z0 + 0j*f
    for kind, *v in reversed(layers):
        if kind == 'sheet':
            y = 1/np.where(z == 0, 1e-300, z) + 1/v[0]; z = 1/y
        else:
            eps, mu, d = v
            q = np.sqrt(eps*mu - s*s + 0j); q = np.where(q.imag > 0, -q, q)
            zl = ETA*mu/q if pol == 'te' else ETA*q/eps
            t = np.tanh(1j*k0*q*d)
            z = zl*(z + zl*t)/(zl + z*t)
    return (z - z0)/(z + z0), z
if __name__ == '__main__':
    import freddy_tmm as tmm
    r = np.random.default_rng(4); w = 0
    for _ in range(300):
        L = [('sheet', 10**r.uniform(1, 3.5)) if r.random() < .3 else ('bulk', complex(r.uniform(1, 20), -10**r.uniform(-3, 1)), complex(r.uniform(.5, 5), -10**r.uniform(-3, .5)), 10**r.uniform(-5, -1.8)) for _ in range(r.integers(1, 5))]
        f, th = r.uniform(.5, 40), r.uniform(0, 85)
        for pol in ('te', 'tm'):
            for b, key in (('pec', 'g_pec'), ('air', 'g_air')):
                w = max(w, abs(reflection(f, th, L, pol, b)[0]-complex(tmm.stack(f, th, L, pol)[key])))
    print('fast.py against tmm.py, worst |dGamma|', w)
