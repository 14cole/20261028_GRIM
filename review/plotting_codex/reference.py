"""Predictions before importing GRIM. SI, exp(+jwt), undeclared look frame."""
import numpy as np

C = 299792458.


def k(a, f, el=0., center=0.):
    t = np.radians(np.asarray(a)[:, None] - center)
    h = 4*np.pi/C*np.cos(np.radians(el))*np.asarray(f)
    return np.sin(t)*h, np.cos(t)*h


def point(a, f, x=0., y=0., el=0., center=0., amplitude=1.):
    u, v = k(a, f, el, center)
    return amplitude*np.exp(-1j*(u*x+v*y))


def direct(a, f, data, x, y, el=0., center=0., weights=1., baseband=True):
    u, v = k(a, f, el, center)
    if baseband:
        u -= (u.min()+u.max())/2
        v -= (v.min()+v.max())/2
    w = np.isfinite(data)*weights
    return np.nansum(w*data*np.exp(1j*(x*u+y*v)))/w.sum()


def limits(a, f, el=0.):
    # Uniform steps. Test each acquired direction separately in the image frame.
    c = C/(4*np.cos(np.radians(el)))
    return c/(max(f)*np.radians(a[1]-a[0])), c/(f[1]-f[0])


def db(amplitude):
    with np.errstate(divide="ignore"):
        return 20*np.log10(abs(np.asarray(amplitude)))
