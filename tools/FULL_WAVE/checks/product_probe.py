"""Compare original and reduction-tiled products at physical and stress sizes.

Use random complex matrices outside the solver. The probes check the action
in double precision, while the factor experiment checks physical currents.
"""
from argparse import ArgumentParser
from time import perf_counter, process_time

import numpy as np

from fullwave import blocked
from .metrics import report
from .product_tiles import DEPTH, plan, tiled


# (kind, m, n, k), for A(m,k) B(k,n). The first two triples are observed.
SHAPES = {
    'deep': ('product', 1283, 1283, 4738),
    'top': ('product', 503, 503, 9454),
    'long': ('product', 512, 512, 59301),
    'wave': ('product', 512, 181, 59301),
    'back': ('subtract', 59301, 181, 512),
    'panel': ('view', 4738, 1283, 384),
}
METHODS = ('ordinary', 'slice', 'balance', 'shallow', 'wide')


def generate(rng, m, n):
    return rng.standard_normal((m, 2*n), dtype=np.float32).view(np.complex64)


def project(a, y):
    """Limit temporary promotion of operands with a long reduction."""
    m, k = a.shape
    out = np.zeros((m, y.shape[1]), dtype=np.complex128)
    for i in range(0, k, 256):
        out += a[:, i:i+256].astype(np.complex128) @ y[i:i+256]
    return out


def prepare(kind, m, n, k):
    rng = np.random.default_rng(m*n+k)
    a = generate(rng, m, k) if kind == 'product' else generate(rng, k, m).T
    b = generate(rng, n, k).T
    dest = generate(rng, n, m+19).T if kind != 'product' else None
    omega = rng.choice([-1., 1.], (n, 8)).astype(np.complex128)
    ref = project(a, project(b, omega))
    if dest is not None:
        ref = project(dest[4:4+m], omega)-ref
    return (a, b, dest), (omega, ref)


def sample(kind, method, data, witness):
    a, b, src = data
    omega, ref = witness
    m, k = a.shape
    n = b.shape[1]
    if src is not None:
        dst = src.copy(order='F')
        c = dst[4:4+m]
    else:
        c = None
    start, tick = perf_counter(), process_time()
    if method == 'ordinary':
        if kind == 'product':
            c = blocked.product(a, b)
        elif kind == 'subtract':
            blocked.subtract_product(a, b, c)
        else:
            blocked.subtract_view(a, b, c)
    else:
        c = tiled(a, b, None, depth=DEPTH[method], negative=src is not None, dest=c)
    wall, cpu = perf_counter()-start, process_time()-tick
    if src is not None:
        assert np.array_equal(src[:4], dst[:4]) and np.array_equal(src[m+4:], dst[m+4:])
    action = project(c, omega)
    rel = np.linalg.norm(action-ref, axis=0)/np.linalg.norm(ref, axis=0)
    dims = None if method == 'ordinary' else plan(m,n,k,DEPTH[method])
    return dict(variant=method, wall=wall, cpu_s=cpu, max_error=float(rel.max()),
                dimensions=dims, gflops=8.e-9*m*n*k/wall)


def run(shape, repeat):
    begin = perf_counter()
    kind, m, n, k = SHAPES[shape]
    data, witness = prepare(kind, m, n, k)
    rows = []
    for i in range(repeat):
        # Rotate through a balanced sequence, reversing half the experiments.
        order = METHODS[i//2 % len(METHODS):] + METHODS[:i//2 % len(METHODS)]
        if i%2:
            order = order[::-1]
        for method in order:
            result = sample(kind, method, data, witness)
            rows.append(dict(repeat=i+1, **result))
    report('product_probe', begin, shape=shape, kind=kind, m=m, n=n, k=k, rows=rows)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('shape', choices=SHAPES)
    parser.add_argument('--repeat', type=int, default=4)
    run(**vars(parser.parse_args()))
