"""The compiled integrals of two elements that nearly touch, against an own integration in extended precision.

    python element_pairs.py CHECKOUT [SEED [PAIRS]]

Pairs side by side, tilted, in line, one end over the other element, and corners that nearly meet:
gaps from .35 down to 1e-7 of the shorter element, lengths up to 100 times apart, with and without
losses, linear, quadratic and cubic. The reference shares nothing with the C code but the formulas:
panels that double in length away from the nearest points, Hankel functions of SciPy, and positions
in 80 bits. Errors are fractions of the largest value of the pair, for K and T at least of the jump
term (a sixth of the shorter element).
"""
from concurrent.futures import ProcessPoolExecutor
import ctypes
import os
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from scipy import special

KINDS = 'side by side', 'tilted', 'in line', 'end over element', 'corner'
LIMIT = 5e-12
L = np.longdouble


def load(checkout):
    for folder in ('tools/GHOST', ''):
        sys.path.insert(0, os.path.join(os.path.abspath(checkout), folder))


def pair(rng, kind):
    """Two elements as (p0, p1, normal), the wavenumber and the gap over the shorter length."""
    longer, ratio = 1., 10**rng.uniform(-2, 0) if rng.random() < .6 else 1.
    gap = ratio*10**rng.uniform(-7, np.log10(.35))
    a = np.array([[0., 0.], [longer, 0.]])
    if kind == 0:
        at = rng.uniform(-ratio, longer) if rng.random() < .7 else rng.choice([0., longer-ratio])
        b = np.array([[at, gap], [at+ratio, gap]])
    elif kind == 1:
        at, angle = rng.uniform(-.5*ratio, longer), 10**rng.uniform(-6, -.5)
        b = np.array([[at, gap], [at+ratio*np.cos(angle), gap+ratio*np.sin(angle)]])
    elif kind == 2:
        angle = rng.choice([0., 10**rng.uniform(-6, -1)])
        b = np.array([[longer+gap, 0.], [longer+gap+ratio*np.cos(angle), ratio*np.sin(angle)]])
    elif kind == 3:
        angle = rng.uniform(.1, np.pi-.1)
        at = rng.uniform(0., longer)
        b = np.array([[at, gap], [at+ratio*np.cos(angle), gap+ratio*np.sin(angle)]])
    else:
        angle, where = rng.uniform(.02, 2*np.pi-.02), rng.uniform(-np.pi/2, np.pi/2)
        start = np.array([longer+gap*np.cos(where), gap*np.sin(where)])
        if start[1] < 0:                            # the second element leaves on its own side
            start[1], angle = -start[1], angle
        angle = np.clip(angle % np.pi, .02, np.pi-.02)
        b = np.array([start, start+ratio*np.array([np.cos(angle), np.sin(angle)])])
    if rng.random() < .5:
        b = b[::-1]
    turn, size, shift = rng.uniform(0, 2*np.pi), 10**rng.uniform(-3, 1), rng.uniform(-3, 3, 2)
    rotation = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    a, b = (size*(x @ rotation.T+shift) for x in (a, b))
    if rng.random() < .5:
        a, b = b, a
    electrical = 10**rng.uniform(-2, np.log10(5.5))     # |k| times the longer length; the rule ends at 6
    k = electrical/size*(np.exp(-1j*rng.uniform(0, 1.2)) if rng.random() < .5 else 1.)
    result = []
    for x in (a, b):
        edge = x[1]-x[0]
        result.append((x[0], x[1], rng.choice([-1., 1.])*np.array([-edge[1], edge[0]])/np.hypot(*edge)))
    return result, complex(k), gap/ratio


def job(module, elements, k, width, options):
    """S, K, T and W for all basis functions, from the library: (4, width, width)."""
    from ghost_backend.twod.basis import coefficients
    power = coefficients(width-1).T
    slope = np.zeros_like(power)
    slope[:, :-1] = power[:, 1:]*np.arange(1, width)
    p0, p1, normal = (np.array([e[i] for e in elements]) for i in range(3))
    length = np.hypot(*(p1-p0).T)
    data = dict(zip(module.ELEMENTS, [p0, p1, normal, length, np.ascontiguousarray(power), np.ascontiguousarray(slope), *module._rules()]))
    table = module.SECOND_TABLE if options else {}
    record, values = module._medium(k, 1.1*np.hypot(*(np.concatenate((p0, p1)).max(0)-np.concatenate((p0, p1)).min(0))), **table)
    record['table'] = values.ctypes.data
    record = np.array([record])
    # Each element is a cluster of its own. Traces and charges are unknowns 0.., fluxes and dipoles come after them.
    reach, keep = np.zeros(1, module.REACH), []
    arrays = dict(start=np.arange(3), element=np.arange(2), function=np.tile(np.arange(width), 2), functions=np.full(2, width))
    for name, a in arrays.items():
        a = np.ascontiguousarray(a, 'i8')
        keep.append(a)
        reach[name] = a.ctypes.data
    for i in range(4):
        items = np.zeros(2*width, module.ITEM)
        items['function'], items['row'], items['weight'] = np.tile(np.arange(width), 2), np.tile(np.arange(width), 2)+width*(i % 2), 1.
        pointer = np.arange(3, dtype='i8')*width
        keep += [items, pointer]
        reach['items'][0, i], reach['item'][0, i] = pointer.ctypes.data, items.ctypes.data
    out, task = np.zeros((2*width, 2*width), complex), np.array([[0, 1]], 'i8')
    target, stride = np.array([out.ctypes.data, 0], 'i8'), np.array([2*width, 0], 'i8')
    j = module._address(np.zeros((), module.JOB), reach=reach, medium=record, task=task, target=target, stride=stride, **data)
    j['width'], j['media'], j['polarizations'], j['tasks'] = width, 1, 1, 1
    j['tolerance'] = -np.log(1e-14)                 # as ``Quadrature.near_rows`` sets it
    for name, value in options.items():
        j[name] = value
    counter = np.zeros(1, 'i8')
    status = module.libraries.nearfield().ghost_fmm_nearfield(j.ctypes.data, counter.ctypes.data)
    return status, np.array([out[:width, :width], out[:width, width:], out[width:, :width], out[width:, width:]])


NODES, WEIGHTS = np.polynomial.legendre.leggauss(20)


def graded(feet):
    """Points and weights on [0, 1] with panels that double in length away from every (place, distance)."""
    edges = [L(0), L(1)]
    for foot, distance in feet:
        step = L(distance)/2
        while step < 4:
            edges += [foot-step, foot+step]
            step *= 2
        edges.append(foot)
    edges = np.unique(np.clip(np.array(edges, L), 0, 1))
    middle, half = (edges[1:]+edges[:-1])/2, np.diff(edges)/2
    return (middle[:, None]+half[:, None]*NODES).ravel(), (half[:, None]*WEIGHTS).ravel()


def reference(elements, k, width):
    from ghost_backend.twod.basis import coefficients
    power = coefficients(width-1).T.astype(L)
    slope = np.zeros_like(power)
    slope[:, :-1] = power[:, 1:]*np.arange(1, width)
    shape = lambda c, x: np.array([np.polynomial.polynomial.polyval(x, row) for row in c])
    (e0, e1, ne), (f0, f1, nf) = ([np.asarray(v, L) for v in e] for e in elements)
    e, f = e1-e0, f1-f0
    le, lf = np.sqrt(e @ e), np.sqrt(f @ f)
    nearest = lambda p, start, edge: (lambda t: (t, np.sqrt(((p-start-np.clip(t, 0, 1)*edge)**2).sum())))((p-start) @ edge/(edge @ edge))
    s, ws = graded([(t, d/le) for t, d in (nearest(p, e0, e) for p in (f0, f1))])
    total = np.zeros((4, width, width), complex)
    side = np.array([-f[1], f[0]])/lf
    for one, weight in zip(s, ws):
        x = e0-f0+one*e                             # from the start of f
        foot, height = (x @ f)/(f @ f), x @ side
        distance = np.sqrt((height/lf)**2+max(L(0), -foot, foot-1)**2)
        t, wt = graded([(foot, distance)])
        along = (t-foot)*lf
        r = np.sqrt((height*height+along*along).astype(float))
        z = (k if k.imag else k.real)*r
        if k.imag:
            h0, h1 = special.hankel2(0, z), special.hankel2(1, z)
        else:
            h0, h1 = special.j0(z)-1j*special.y0(z), special.j1(z)-1j*special.y1(z)
        g, h = .25j*h0, .25j*k*h1/r                 # G and -G'/r
        away = height*side[:, None]-along*(f/lf)[:, None]      # x-y
        b, db = shape(power, t).astype(float), shape(slope, t).astype(float)
        a, da = shape(power, one).astype(float), shape(slope, one).astype(float)
        w = float(weight)*wt.astype(float)
        both = float(le*lf)
        total[0] += both*np.outer(a, b @ (w*g))
        total[1] += both*np.outer(a, b @ (w*h*(nf @ away).astype(float)))
        total[2] -= both*np.outer(a, b @ (w*h*(ne @ away).astype(float)))
        total[3] += np.outer(da, db @ (w*g))
    turn = np.sign(float((e[0]*ne[1]-e[1]*ne[0])*(f[0]*nf[1]-f[1]*nf[0])))
    total[3] = k*k*float(ne @ nf)*total[0]-turn*total[3]
    return total


def one(arguments):
    checkout, seed, number = arguments
    load(checkout)
    from ghost_backend.fmm import nearfield
    rng = np.random.default_rng([seed, number])
    kind, width = number % len(KINDS), 2+(number//len(KINDS)) % 3
    elements, k, gap = pair(rng, kind)
    wanted = reference(elements, k, width)
    length = [np.hypot(*(e[1]-e[0])) for e in elements]
    scale = abs(wanted).max((1, 2))
    scale[1:3] = np.maximum(scale[1:3].max(), min(length)/6)
    errors, status = [], []
    for options in ({}, nearfield.SECOND):
        state, found = job(nearfield, elements, k, width, options)
        status.append(state)
        errors.append(abs(found-wanted).max((1, 2))/scale)
    return dict(kind=kind, width=width, gap=gap, k=k*max(length), ratio=min(length)/max(length), status=status, errors=np.array(errors), number=number)


def main():
    checkout, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    begin, wrong = time.time(), 0
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        results = list(pool.map(one, [(checkout, seed, i) for i in range(count)], chunksize=4))
    for kind, name in enumerate(KINDS):
        mine = [r for r in results if r['kind'] == kind]
        usable = [r for r in mine if r['status'] == [0, 0]]
        worst = np.max([r['errors'] for r in usable], axis=0)
        print('{:17s} {} pairs, {} without a rule; largest error of S {:.0e}, K {:.0e}, T {:.0e}, W {:.0e}; of the second evaluation {:.0e} {:.0e} {:.0e} {:.0e}'.format(
            name, len(mine), len(mine)-len(usable), *worst[0], *worst[1]))
        for r in sorted(usable, key=lambda r: -r['errors'].max())[:2]:
            if r['errors'].max() > LIMIT:
                wrong += 1
                print('     {:.0e}: gap {:.1e} of the shorter, lengths 1:{:.0f}, |k| L {:.2f}{}, degree {} (number {})'.format(
                    r['errors'].max(), r['gap'], 1/r['ratio'], abs(r['k']), ' with losses' if r['k'].imag else '', r['width']-1, r['number']))
        wrong += len(mine)-len(usable)
    print('{}, {:.0f} s'.format('LOOK AGAIN' if wrong else 'ALL RIGHT', time.time()-begin))


if __name__ == '__main__':
    main()
