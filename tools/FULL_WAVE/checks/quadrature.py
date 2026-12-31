"""Close-pair tests. Distinct quadrature schemes and independent refinements."""
from time import perf_counter
import numpy as np
from .reference import element_pairs, potential, rules
from .metrics import report


def case(height):
    a = np.array([[0., 0., 0.], [1., 0., 0.], [.15, .8, 0.]])
    return np.array([a, a+[0., 0., height]])


def integrate(t, kind, n):
    i, j, k = np.array([0]), np.array([1]), 1.22
    if kind in ('series', 'tensor'):
        return element_pairs(t, i, j, k, n, kind=='series')[0]
    q, w = rules(n, grade=kind=='graded')
    x = q @ t[i]
    scalar, vector, area = potential(x, t[j], k, terms=12)
    a = x[:, :, None]-t[i, None]
    b = vector[:, :, None]-scalar[:, :, None, None]*t[j, None]
    z = np.einsum('bqai,bqdi,q->bad', a, b, w)/4
    return 1j*k/(4*np.pi*area[0])*(z[0]-(scalar[0]@w)/k**2)


def main():
    for height in (0., 1.e-4, .02, .2, 1.):
        t = case(height)
        truth = integrate(t, 'series', 32)
        for kind in ('tensor', 'short', 'graded', 'series'):
            if not height and kind == 'tensor':
                continue
            for n in (3, 5, 8, 12):
                start = perf_counter()
                for _ in range(5):
                    mat = integrate(t, kind, n)
                report('quadrature', start, repeats=5, kind=kind, order=n, height=height,
                       relative_frobenius=float(np.linalg.norm(mat-truth)/np.linalg.norm(truth)))


if __name__ == '__main__':
    main()
