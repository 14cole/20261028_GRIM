"""Compare GHOST with the exact solution of a flat metal strip (Mathieu functions).

    python studies/corner_grading/strip.py

The strip has open ends, the strongest corner there is. Its exact echo width needs no mesh, so this
checks the grading rules without trusting any GHOST reference. GHOST refuses a sheet of zero ohm;
the 0.0001 ohm used instead changes the fields by 5e-7 of the peak. The series loses its accuracy
for wider strips, so frequencies above 1 GHz are refused.
"""
import json
import sys

import numpy as np
from scipy import linalg
from scipy.special import jv, jvp, yv, yvp

import corners

HALF, C0 = .6, 299792458.


def _periodic(q, parity, odd, size=80):
    """Orders and Fourier coefficients (as columns) of the periodic Mathieu functions of one symmetry class."""
    n = 2*np.arange(size)+(1 if odd else 0 if parity == 'c' else 2)
    diagonal, off = (n**2).astype(float), np.full(size-1, float(q))
    if odd:
        diagonal[0] += q if parity == 'c' else -q
    elif parity == 'c':
        off[0] *= np.sqrt(2)
    vectors = linalg.eigh_tridiagonal(diagonal, off)[1]
    if parity == 'c' and not odd:
        vectors[0] /= np.sqrt(2)          # so that every function has the norm pi over one turn
    return n, vectors


def strip_width(frequency, angles, terms=30):
    """Exact echo width in metres for TE (VV) and TM (HH), one row per angle from the strip's plane.

    On the strip only the even angular functions matter for TM and only the odd ones for TE. Each
    radial function is a series of products of Bessel functions (Abramowitz and Stegun, 20.6).
    """
    if frequency > 1:
        raise ValueError('The series is not accurate above 1 GHz.')
    k = 2*np.pi*frequency*1e9/C0
    h, phi, out = k*HALF/2, np.radians(np.asarray(angles)), []
    for parity in 'sc':
        total = np.zeros(len(phi), complex)
        for odd in (False, True):
            n, vectors = _periodic(h*h, parity, odd)
            j = np.arange(len(n))
            for column in range(terms):
                a = vectors[:, column]
                s = int(np.argmax(abs(a)))
                lower, upper = j-s, j+s+(1 if odd else 0 if parity == 'c' else 2)
                weight = (-1.)**(j+s)*a
                if parity == 'c':          # value on the strip
                    radial = [np.sum(weight*(jv(lower, h)*z(upper, h)+jv(upper, h)*z(lower, h))) for z in (jv, yv)]
                else:                      # slope across the strip
                    radial = [np.sum(weight*(jv(lower, h)*dz(upper, h)-jvp(lower, h)*z(upper, h)
                                             - jv(upper, h)*dz(lower, h)+jvp(upper, h)*z(lower, h))) for z, dz in ((jv, jvp), (yv, yvp))]
                angular = a @ (np.cos if parity == 'c' else np.sin)(np.outer(n, phi))
                total += (-1.)**n[column]*angular**2*radial[0]/(radial[0]-1j*radial[1])
        out.append(16/k*abs(total)**2)
    return np.column_stack(out)


def main():
    frequency = float(sys.argv[1]) if len(sys.argv) > 1 else 1.
    exact = np.sqrt(4*2*np.pi*frequency*1e9/C0*strip_width(frequency, corners.ANGLES))     # GHOST's amplitudes are sqrt(4 k width)
    text, title = corners.SHAPES['strip']
    corners.SHAPES['strip'] = text.replace('constant 0.001', 'constant 0.0001'), title
    for degree, density, rule in ((1, 20, 'off'), (1, 20, 'today'), (1, 20, 'x2:0.25'), (1, 20, 'x2'), (2, 5, 'today'), (2, 5, 'x2:0.25'),
                                  (2, 5, 'order:0.25'), (3, 4, 'today'), (3, 4, 'x2:0.25'), (3, 4, 'order:0.25'), (3, 12, 'today'), (3, 12, 'deep')):
        fields, report = corners.solve('strip', frequency, degree, density, rule)
        error = abs(abs(fields)-exact)
        print(json.dumps(dict(f=frequency, degree=degree, density=density, rule=rule, n=report['n'],
                              err=(error/exact.max(0)).max(0).tolist())), flush=True)


if __name__ == '__main__':
    main()
