"""Bodies put together from several solids, as CAD programs export them: does "Solve the round body with GHOST" find the whole outline?

usage: po_assembled_outline.py x      Only the search for the round body, no solution. Right: 1.6 m high, 0.1 m in radius, and what is said for "right".
"""
from po_bodies import *
import time
from GRIM_Backend.po.calculation import round_body as rb
L, R, nose = 1.6, .1, .4; H = L-nose; line = ogive_line(L, R, nose, 14)
def side(line, step=.05):
    out = [np.asarray(line[0], float)]; line = np.asarray(line, float)
    for p, q in zip(line[:-1], line[1:]):
        m = 1 if abs(p[1]-q[1]) < 1e-12 else max(1, int(math.ceil(np.linalg.norm(q-p)/step))); out += [p+(q-p)*(i+1)/m for i in range(m)]
    return np.array(out)
tilt = lambda t, deg: t@rot((0, 0, 1), deg).T
def ring(line, sides):                      # a closed loop off the axis, such as a pipe
    line = side(line); turn = 2*np.pi*np.arange(sides)/sides; at = np.stack([line[:, None, 0]*np.cos(turn), line[:, None, 0]*np.sin(turn), np.repeat(line[:, 1:], sides, 1)], -1)
    a, b, c, d = at[:-1], np.roll(at, -1, 1)[:-1], at[1:], np.roll(at, -1, 1)[1:]; t = np.concatenate([np.stack([a, c, d], 2), np.stack([a, d, b], 2)], 1).reshape(-1, 3, 3)
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]
def fin(angle, z0=.0, root=.25, span=.12, thick=.006, inside=.02):
    x0 = R-inside; low = np.array([[x0, z0], [R+span, z0], [R+span, z0+.1], [x0, z0+root]]); t = []
    p = np.array([[x, s*thick/2, z] for s in (-1, 1) for x, z in low]); q = lambda *i: t.extend([p[list(i[:3])], p[[i[0], i[2], i[3]]]])
    q(0, 1, 2, 3); q(7, 6, 5, 4)
    for i in range(4): j = (i+1) % 4; q(i, i+4, j+4, j)
    return tilt(np.array(t), angle)
front = np.concatenate([line[:-2], [[0, H]]]); back = np.array([[0, H], [R, H], [R, 0], [0, 0]])
def plug(play): r = .96*R-play; return np.concatenate([line[:-2], [[r, H], [r, H-.1], [0, H-.1]]])
cup = np.array([[0, H-.1], [.96*R, H-.1], [.96*R, H], [R, H], [R, 0], [0, 0]]); pushed = back.copy(); pushed[:2, 1] += .002
pipe = lambda t, low=0., top=H: np.array([[R, top], [R, low], [R-t, low], [R-t, top], [R, top]])
end = np.array([[0, .2], [R-.0021, .2], [R-.0021, 0], [0, 0]]); disk = lambda z, t=.004: np.array([[0, z+t], [R-.0021, z+t], [R-.0021, z], [0, z]])
nose_in = np.concatenate([line[:-2], [[R-.0021, H], [R-.0021, H-.1], [0, H-.1]]])
at = lambda lines: [tilt(revolve(side(x), n), a) if x[0][0] == 0 else tilt(ring(x, n), a) for x, n, a in lines]
fins = [fin(a) for a in (45, 135, 225, 315)]
cases = {'one solid': at([(line, 36, 0)]),
  'nose and tube touch, the same triangles': at([(front, 36, 0), (back, 36, 0)]), 'nose and tube touch, other triangles': at([(front, 36, 0), (back, 40, 3)]),
  'nose 2 mm inside the tube': at([(front, 36, 0), (pushed, 40, 3)]), 'nose with a shoulder, no play': at([(plug(0), 36, 0), (cup, 36, 0)]),
  'nose with a shoulder, 0.1 mm play': at([(plug(1e-4), 36, 0), (cup, 36, 3)]), 'nose with a shoulder, 0.5 mm play': at([(plug(5e-4), 36, 0), (cup, 40, 3)]),
  'nose with a shoulder, one solid 0.3 mm above the other': at([(plug(1e-4)+[0, 3e-4], 36, 0), (cup, 36, 3)]),
  'nose, pipe of 2 mm, tail plug (hollow)': at([(nose_in, 36, 0), (pipe(.002), 36, 0), (end, 36, 3)]),
  'nose, two pipes of 2 mm, tail plug (hollow)': at([(nose_in, 36, 0), (pipe(.002, .6), 36, 0), (pipe(.002, 0., .6), 36, 0), (end, 36, 3)]),
  'nose, pipe of 2 mm, bulkhead at 0.5 m (open at the rear)': at([(nose_in, 36, 0), (pipe(.002), 36, 0), (disk(.5), 36, 3)]),
  'nose with a shoulder and four separate fins': at([(plug(1e-4), 36, 0), (cup, 36, 3)])+fins,
  'one solid and four separate fins': at([(line, 36, 0)])+fins,
  'one solid with a payload inside': at([(line, 36, 0), (np.array([[0, .9], [.05, .9], [.05, .5], [0, .5]]), 24, 0)])}
if __name__ == '__main__':
    for name, parts in cases.items():
        T = np.concatenate(parts); begun = time.time(); b = rb.find_round_body(T); spent = time.time()-begun
        if b is None: print(f'{name:62s} no round body found, {spent:.1f} s'); continue
        o = b.outline; print(f'{name:62s} {np.ptp(o[:, 1]):.3f} m high, {o[:, 0].max():.4f} m in radius, surface {rb._surface(o).sum():.4f} m2, shown {b.shown:.3f}, {len(o)} points, {spent:.1f} s')
