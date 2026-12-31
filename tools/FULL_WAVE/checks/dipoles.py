"""Exploratory volume equation. Dense electric dipoles, spherical self term."""
import sys
import numpy as np
from time import perf_counter
from scipy.linalg import solve
from .equations import transmission
from .metrics import score, report


def dyad(x, k, d, self_term=True):
    length = np.linalg.norm(x, axis=-1)
    r = np.where(length>0, length, 1.)
    n = x/r[..., None]
    kr = k*r
    g = np.exp(-1j*kr)/(4*np.pi*r**3)*d**3
    iso = g*(kr**2-1-1j*kr)
    longitudinal = g*(3+3j*kr-kr**2)
    t = (iso[..., None, None]*np.eye(3)
         + longitudinal[..., None, None]*n[..., None]*n[..., None, :])
    if self_term:
        z = k*d*(3/(4*np.pi))**(1/3)
        t[length==0] = (-1/3+2/3*((1+1j*z)*np.exp(-1j*z)-1))*np.eye(3)
    return t


def sphere(size, ka, eps, samples):
    d = 2/size
    a = np.arange(size)*d+d/2-1.
    points = np.stack(np.meshgrid(a, a, a), -1).reshape(-1, 3)
    z = (np.arange(samples)+.5)/samples-.5
    offsets = d*np.stack(np.meshgrid(z, z, z), -1).reshape(-1, 3)
    fill = (np.linalg.norm(points[:, None]+offsets, axis=-1)<1).mean(1)
    xyz, fill = points[fill>0], fill[fill>0]
    t = dyad(xyz[:, None]-xyz, ka, d)
    a = t.transpose(0, 2, 1, 3).reshape(3*len(xyz), -1)
    chi = (eps-1)*fill
    a[np.diag_indices_from(a)] -= 1./np.repeat(chi, 3)
    angles = np.arange(24)*2*np.pi/24
    directions = np.stack([np.cos(angles), np.sin(angles), 0*angles])
    b = (np.exp(1j*ka*(xyz@directions))[:, None]*np.array([0., 0., 1.])[None, :, None]).reshape(len(a), -1)
    p = solve(a, -b)
    return ka**2*d**3/(4*np.pi)*np.sum(p*b, axis=0), len(a)


if __name__ == '__main__':
    n, order = map(int, sys.argv[1:3])
    eps, ka = complex(sys.argv[3]), 1.6
    truth = transmission(np.array([ka]), eps, 1, 'exact')[0][0]
    start = perf_counter()
    f, dof = sphere(n, ka, eps, order)
    report('dipoles', start, n=n, samples=order, eps=str(eps), ka=ka, dof=dof, **score(f, truth))
