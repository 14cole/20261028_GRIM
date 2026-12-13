"""Geometry generators for the PR 53 review (all clockwise solids, chords pre-discretised unless noted).
usage: gen.py NAME OUT.geo [key=value ...]   (see the functions; lengths in metres)"""
import math, sys, numpy as np
MAT = ['1 3.4 -0.08 1 0', '2 2.2 -0.18 1.1 -0.015', '3 6 -1 1.5 -0.2', '4 12 0 1 0']
def chords(p, closed=True):
    q = list(p) + ([p[0]] if closed else []); return ['%.14g %.14g %.14g %.14g' % (*a, *b) for a, b in zip(q[:-1], q[1:])]
def cw(p):
    p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]; area = .5*np.sum(x*np.roll(y, -1) - np.roll(x, -1)*y)
    return p[::-1] if area > 0 else p
def rot(p, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.asarray(p)@np.array([[c, s], [-s, c]])
def doc(title, bodies, cards=(), typ=3, n=1, ibc=None, mats=MAT):
    L = ['Title: ' + title]
    for i, b in enumerate(bodies):
        prop = ('3 %d 0 %d 0' % (n, i % len(mats) + 1)) if typ == 3 else ('2 %d %d 0 0' % (n, 20 if typ == 'ibc' else 0))
        L += ['Segment: b%d %s' % (i, prop.split()[0]), 'properties: ' + prop] + chords(cw(b)) + ['']
    for i, (c, flag) in enumerate(cards): L += ['Segment: c%d 1' % i, 'properties: 1 %d %d 0 0' % (n, flag)] + chords(c, False) + ['']
    L += ['IBCS_Resistances:', '10 constant 120 -35 0 0', '11 linear 40 -10 500 80', '20 constant 90 40 0 0', '', 'Dielectrics:'] + (mats if typ == 3 else []) + ['']
    return '\n'.join(L)
def line(a, b, m): return [tuple(np.array(a) + (np.array(b)-np.array(a))*i/m) for i in range(m)]
def rect(x0, x1, y0, y1, h):
    nx = max(1, round((x1-x0)/h)); ny = max(1, round((y1-y0)/h))
    return line((x0, y0), (x0, y1), ny) + line((x0, y1), (x1, y1), nx) + line((x1, y1), (x1, y0), ny) + line((x1, y0), (x0, y0), nx)
def blob(n, phase=0.):
    t = math.pi - 2*math.pi*np.arange(n)/n
    x = np.cos(t) + .65*np.cos(2*t) - .65 + .12*np.sin(3*t + .9 + phase); y = 1.5*np.sin(t) + .30*x + .15*np.cos(3*t + .4)
    return np.column_stack((x, y))
def offset(p, d):
    p = np.asarray(p); t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    nrm = np.column_stack((t[:, 1], -t[:, 0]))          # outward for a clockwise contour is the left... chosen by test below
    return p + d*nrm
# ---- cases -------------------------------------------------------------------------------------
def slabs(gap=6e-4, length=.20, t1=.03, t2=.022, h=2e-3, angle=0., typ='3', shift=.013, count=2):
    """`count` slabs stacked across narrow gaps; long faces are parallel, sizes differ."""
    gap, length, t1, t2, h, angle, shift, count = float(gap), float(length), float(t1), float(t2), float(h), float(angle), float(shift), int(count)
    bodies = []; y = 0.
    for i in range(count):
        t = t1 if i % 2 == 0 else t2; x0 = -length/2 + i*shift
        bodies.append(rot(rect(x0, x0 + length*(1 - .11*i), y, y + t, h), angle)); y += t + gap
    return doc('slabs', bodies, typ=3 if typ == '3' else typ)
def wedge(gap=3e-4, open=10., length=.20, h=2e-3, angle=17.):
    """Non-parallel facing surfaces: the gap opens linearly from `gap` to `open*gap`."""
    gap, open_, length, h, angle = float(gap), float(open), float(length), float(h), float(angle); m = round(length/h)
    low = rect(-length/2, length/2, -.03, 0., h)
    top = line((-length/2, gap), (-length/2 + .004, .035), 16) + line((-length/2 + .004, .035), (length/2, .028 + open_*gap), m) + line((length/2, .028 + open_*gap), (length/2, open_*gap), 14) + line((length/2, open_*gap), (-length/2, gap), m)
    return doc('wedge', [rot(low, angle), rot(top, angle)])
def hug(m=1400, gap=5e-4, frac=.45, thick=.012, start=.08, card=0, scale=.05):
    """A blob and a curved shell that follows `frac` of its boundary at distance `gap` (long curved near-contact interface)."""
    m, gap, frac, thick, start, card, scale = int(m), float(gap), float(frac), float(thick), float(start), int(card), float(scale)
    A = cw(scale*blob(m)); out = offset(A, 1e-3)
    sign = 1. if abs(np.sum(out[:, 0]*np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1)*out[:, 1])) > abs(np.sum(A[:, 0]*np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1)*A[:, 1])) else -1.
    i0 = int(start*m); k = int(frac*m); idx = (i0 + np.arange(k + 1)) % m
    inner = offset(A, sign*gap)[idx]; outer = offset(A, sign*(gap + thick))[idx]
    ends = max(2, int(round(thick/np.linalg.norm(A[1]-A[0]))))
    B = list(map(tuple, inner)) + line(inner[-1], outer[-1], ends)[1:] + list(map(tuple, outer[::-1])) + line(outer[0], inner[0], ends)[1:]
    cards = []
    if card:
        j = (i0 + k + m//5) % m; p = A[j]; q = offset(A, sign*.03)[j]; cards.append((line(p, q, max(8, m//40)) + [tuple(q)], 10))
        f0, f1 = np.array([-.06, -.11])*scale/.05, np.array([.10, -.085])*scale/.05; cards.append((line(f0, f1, max(8, m//12)) + [tuple(f1)], 11))
    return doc('hug', [A, B], cards)
def lens(gap=4e-4, radius=.06, h=1.5e-3, angle=23.):
    """Curved facing surfaces: a disc segment and a crescent on concentric arcs."""
    gap, radius, h, angle = float(gap), float(radius), float(h), float(angle)
    def arc(r, a0, a1): m = max(4, round(abs(a1-a0)*r/h)); return [(r*math.cos(a), r*math.sin(a)) for a in np.linspace(a0, a1, m + 1)]
    disc = arc(radius, 0, 2*math.pi)[:-1]
    cres = arc(radius + gap, -1.1, 1.3) + arc(radius + gap + .02, 1.3, -1.1)
    return doc('lens', [rot(disc, angle), rot(cres, angle)])
def thin(length=.3, t=1.2e-3, h=1.5e-3, angle=31., typ='3'):
    """One thin slab: its own two long faces are closely facing boundaries."""
    return doc('thin', [rot(rect(-float(length)/2, float(length)/2, 0., float(t), float(h)), float(angle))], typ=3 if typ == '3' else typ)
def pecpair(gap=5e-4, h=1.2e-3, angle=0., typ='pec'):
    return doc('pecpair', [rot(rect(-.1, .1, 0., .03, float(h)), float(angle)), rot(rect(-.087, .09, .03 + float(gap), .052 + float(gap), float(h)), float(angle))], typ=typ)
def cardface(gap=4e-4, h=1.2e-3, angle=11.):
    """A free tapered card running parallel to a dielectric face at distance `gap`, plus a second solid."""
    gap, h, angle = float(gap), float(h), float(angle)
    b0 = rect(-.1, .1, -.04, 0., h); b1 = rect(-.06, .11, .03, .07, h); m = round(.16/h)
    c = line((-.08, gap), (.08, gap), m) + [(.08, gap)]
    L = doc('cardface', [rot(b0, angle), rot(b1, angle)], [(list(map(tuple, rot(c, angle))), 11)])
    return L
def far(sep=.5, m=900):
    return doc('far', [cw(.05*blob(int(m))), cw(.04*blob(int(m), .7)) + np.array([float(sep), .1])])
def single(m=2800, typ='3'):
    return doc('single', [cw(.05*blob(int(m)))], typ=3 if typ == '3' else typ)
def cards(h=1e-3, e1='40 0 1 0', e2='2.2 -0.18 1.1 -0.015', e3='12 -0.5 1.5 -0.2', third=1, floating=1, reverse=0, angle=0., gap=0.1, zs='120 -35'):
    """Unequal dielectric bodies, a card joining two of them, a card attached at one end only, a free tapered card.
    reverse=1 swaps the direction of every card; gap is the bridge length (two bodies approach as it shrinks)."""
    h, angle, gap = float(h), float(angle), float(gap); third, floating, reverse = int(third), int(floating), int(reverse)
    A = rect(-.12, -.046, -.024, .032, h); B = rect(-.046 + gap, .018 + gap, -.026, .028, h); bodies = [A, B]
    if third: bodies.append(rect(-.03, .008, -.09, -.06, h))
    def seg(a, b, n): return line(a, b, n) + [tuple(b)]
    cs = [(seg((-.046, 0.), (-.046 + gap, 0.), max(4, round(gap/h))), 10)]
    if third: cs.append((seg((.008, -.074), (.05, -.058), max(4, round(.045/h))), 20))
    if floating: cs.append((seg((-.1, .06), (.03, .075), max(4, round(.13/h))), 11))
    if reverse: cs = [(c[::-1], f) for c, f in cs]
    L = ['Title: cards']
    for i, b_ in enumerate(bodies): L += ['Segment: b%d 3' % i, 'properties: 3 1 0 %d 0' % (i + 1)] + chords(cw(rot(b_, angle))) + ['']
    for i, (c, f) in enumerate(cs): L += ['Segment: c%d 1' % i, 'properties: 1 1 %d 0 0' % f] + chords(list(map(tuple, rot(c, angle))), False) + ['']
    L += ['IBCS_Resistances:', '10 constant %s 0 0' % zs, '11 linear 40 -10 500 80', '20 constant 90 40 0 0', '', 'Dielectrics:', '1 ' + e1, '2 ' + e2, '3 ' + e3, '']
    return '\n'.join(L)
if __name__ == '__main__':
    kw = dict(a.split('=', 1) for a in sys.argv[3:]); open(sys.argv[2], 'w').write(globals()[sys.argv[1]](**kw))
