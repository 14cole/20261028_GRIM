"""Compensated bilinear products on stored complex binary64 data. Diagnostic only.

Split the factors with 2^27+1. Keep a high and low component for each
product. A balanced tree carries addition errors into the low component.
The last real and imaginary sums include the original RHS before rounding.
"""

import math

import numpy as np


def split(x):
    y = 134217729.0 * x
    hi = y - (y - x)
    return hi, x - hi


def real_dot(a, x):
    ah, al = split(a)
    xh, xl = split(x)
    h = a * x
    e = ((ah * xh - h) + ah * xl + al * xh) + al * xl
    n = h.shape[1]
    while n > 1:
        k = n // 2
        u, v = h[:, :k], h[:, n - k :]
        z = u + v
        r = z - u
        lo = (u - (z - r)) + (v - r)
        e[:, :k] = (e[:, :k] + e[:, n - k :]) + lo
        h[:, :k] = z
        n -= k
        h, e = h[:, :n], e[:, :n]
    return h[:, 0].copy(), e[:, 0].copy()


def residual(a, x, b, checkpoint=lambda: None):
    assert a.ndim == 2 and a.shape == (b.size, x.size)
    assert a.dtype == x.dtype == b.dtype == np.complex128
    out = np.empty(b.shape, dtype=np.complex128)
    for i in range(0, len(b), 64):
        checkpoint()
        piece = a[i : i + 64]
        aa = np.ascontiguousarray(piece.real)
        ab = np.ascontiguousarray(piece.imag)
        rr, rr2 = real_dot(aa, x.real)
        ii, ii2 = real_dot(ab, x.imag)
        ri, ri2 = real_dot(aa, x.imag)
        ir, ir2 = real_dot(ab, x.real)
        for j in range(len(piece)):
            v = b[i + j]
            out[i + j] = complex(
                math.fsum([v.real, -rr[j], -rr2[j], ii[j], ii2[j]]),
                math.fsum([v.imag, -ri[j], -ri2[j], -ir[j], -ir2[j]]),
            )
    assert np.isfinite(out).all()
    return out


def dot(a, x):
    return -residual(a[None, :], x, np.zeros(1, complex))[0]


def decimal_difference(b, a, x):
    from decimal import Decimal, localcontext

    with localcontext() as ctx:
        ctx.prec = 85

        def d(x):
            return Decimal.from_float(float(x))

        re, im = d(b.real), d(b.imag)
        for t, v in zip(a, x, strict=True):
            c, g, u, w = d(t.real), d(t.imag), d(v.real), d(v.imag)
            re -= c * u - g * w
            im -= c * w + g * u
        return complex(float(re), float(im))


def tests():
    rng = np.random.default_rng(20261216)
    for n in (1, 2, 3, 29, 512, 4536):

        def values(shape):
            return rng.normal(size=shape) + 1j * rng.normal(size=shape)

        a = values((8, n))
        x = values(n)
        y = a @ x
        v = residual(a, x, y)
        for i, r in enumerate(v):
            u = decimal_difference(y[i], a[i], x)
            assert abs(u - r) <= max(1e-29, 2e-12 * abs(u)), (n, i, u, r)
    print("Compensated complex residuals checked against 85-digit sums on 48 rows.")


if __name__ == "__main__":
    tests()
