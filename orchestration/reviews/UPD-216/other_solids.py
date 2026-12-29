"""other_solids.py CHECKOUT [PART OF A NAME …]: rockets put together from other solids than those of second_round/scripts/po_assembled_outline.py:
sleeves, a fin can, steps, a wing through the body, a ring wing, nozzles, bands. Only the search for the round body: its length, greatest radius and surface
beside those of the true outline, how far the two outlines lie apart, and what is said if there is none. Start in any folder; no PYTHONPATH.
"""
import sys, pathlib
tree, wanted = sys.argv[1], sys.argv[2:]
here = pathlib.Path(__file__).resolve(); scripts = here.parents[2]/'cross_review/results/second_round/scripts'
sys.path[:0] = [str(scripts), tree, tree + '/tools/GHOST']; sys.argv = [sys.argv[0], 'x']
source = (scripts/'po_assembled_outline.py').read_text(); exec(source.split("\ncases = {")[0])
N = 36
solid = lambda line, n=N, a=0: tilt(revolve(side(np.array(line, float)), n), a)
sleeve = lambda line, n=N, a=0: tilt(ring(np.array(line, float), n), a)
tube = lambda r0, r1, low, high: [[r1, high], [r1, low], [r0, low], [r0, high], [r1, high]]
body = [*line[:-2], [R, 0], [0, 0]]                                            # the rocket of one solid, 1.6 m long, 0.1 m in radius
bump = lambda low, high, r: [*line[:-2], [R, high], [r, high], [r, low], [R, low], [R, 0], [0, 0]]
def hub_and_fins(low, high, r, n=N, a=0, count=4):                             # a fin can: a sleeve with fins that go into it, all one solid or not
    parts = [sleeve(tube(R, r, low, high), n, a)]
    for k in range(count): parts.append(fin(45 + 360*k/count, z0=low+.02))
    return np.concatenate(parts)
def wing(z0, chord, half, thick, up=0.):                                       # one solid from tip to tip, through the body
    p = np.array([[x, up+s*thick/2, z] for s in (-1, 1) for x, z in ((-half, z0), (half, z0), (half, z0+chord), (-half, z0+chord))]); t = []
    q = lambda *i: t.extend([p[list(i[:3])], p[[i[0], i[2], i[3]]]]); q(0, 1, 2, 3); q(7, 6, 5, 4)
    for i in range(4): j = (i+1) % 4; q(i, i+4, j+4, j)
    return np.array(t)
wide = np.concatenate([ogive_line(1.6, .13, .4, 14)[:-2], [[.13, 1.0], [.1, 1.0], [.1, 0], [0, 0]]])            # a nose wider than the tube
small = np.concatenate([ogive_line(1.6, .07, .4, 14)[:-2], [[.07, 1.2], [.1, 1.2], [.1, 0], [0, 0]]])           # a nose narrower than the tube
cases = {
  'sleeve around the tube, same triangles': ([solid(body), sleeve(tube(R, .11, .3, .9))], bump(.3, .9, .11)),
  'sleeve around the tube, other triangles': ([solid(body), sleeve(tube(R, .11, .3, .9), 40, 3)], bump(.3, .9, .11)),
  'sleeve around the tube, 0.3 mm off it': ([solid(body), sleeve(tube(R+3e-4, .11, .3, .9), 40, 3)], bump(.3, .9, .11)),
  'sleeve at the rear, its end flush': ([solid(body), sleeve(tube(R, .11, 0, .3), 40, 3)], [*line[:-2], [R, .3], [.11, .3], [.11, 0], [0, 0]]),
  'fin can, sleeve of 2 mm and four fins': ([solid(body), hub_and_fins(.0, .3, .102)], [*line[:-2], [R, .3], [.102, .3], [.102, 0], [0, 0]]),
  'fin can, sleeve of 10 mm and four fins': ([solid(body), hub_and_fins(.05, .35, .11, 40, 3)], bump(.05, .35, .11)),
  'fin can of 0.6 m, three fins': ([solid(body), hub_and_fins(.05, .65, .105, 40, 3, 3)], bump(.05, .65, .105)),
  'nose wider than the tube, two solids': ([solid([*wide[:-4], [.13, 1.0], [0, 1.0]]), solid([[0, 1.0], [R, 1.0], [R, 0], [0, 0]], 40, 3)], wide),
  'nose wider than the tube, same triangles': ([solid([*wide[:-4], [.13, 1.0], [0, 1.0]]), solid([[0, 1.0], [R, 1.0], [R, 0], [0, 0]])], wide),
  'nose narrower than the tube, two solids': ([solid([*small[:-4], [.07, 1.2], [0, 1.2]]), solid([[0, 1.2], [R, 1.2], [R, 0], [0, 0]], 40, 3)], small),
  'nose narrower than the tube, same triangles': ([solid([*small[:-4], [.07, 1.2], [0, 1.2]]), solid([[0, 1.2], [R, 1.2], [R, 0], [0, 0]])], small),
  'wing of one solid through the body': ([solid(body), wing(.5, .3, .6, .02)], body),
  'wing through the body below its axis': ([solid(body), wing(.5, .3, .6, .02, -.06)], body),
  'wing and body of two solids': ([solid(front), solid(back, 40, 3), wing(.5, .3, .6, .02)], body),
  'twelve fins in two rows': ([solid(body), *[fin(30*k, z0=.0) for k in range(12)], *[fin(30*k, z0=.8, root=.15) for k in range(12)]], body),
  'ring wing on four struts': ([solid(body), sleeve(tube(.2, .206, .1, .3)), *[fin(a, z0=.1, root=.15, span=.103) for a in (0, 90, 180, 270)]], body),
  'duct around a body of the same length (none is right)': ([solid(body), sleeve(tube(.2, .206, .1, 1.5)), *[fin(a, z0=.1, root=.15, span=.103) for a in (0, 90, 180, 270)]], body),
  'nose 20 mm in front of the tube (none is right)': ([solid(front) + [0, 0, .02], solid(back, 40, 3)], body),
  'open skin with a closed plug (none is right)': ([solid(body)[solid(body)[..., 2].mean(1) > 1e-4], solid([[0, .3], [.095, .3], [.095, 0], [0, 0]], 40, 3)], body),
  'two bands, 5 mm high and 10 mm long': ([solid(body), sleeve(tube(R, .105, .5, .51), 40, 3), sleeve(tube(R, .105, 1.0, 1.01), 40, 3)],
                                           [*line[:-2], [R, 1.01], [.105, 1.01], [.105, 1.0], [R, 1.0], [R, .51], [.105, .51], [.105, .5], [R, .5], [R, 0], [0, 0]]),
  'thin nozzle on the flat rear': ([solid(body), sleeve([[.04, 0], [.08, -.15], [.078, -.15], [.038, 0], [.04, 0]], 40, 3)],
                                     [*line[:-2], [R, 0], [.04, 0], [.08, -.15], [.078, -.15], [.038, 0], [0, 0]]),
  'thin nozzle on the flat rear, same triangles': ([solid([*body[:-1], [.04, 0], [.038, 0], [0, 0]]), sleeve([[.04, 0], [.08, -.15], [.078, -.15], [.038, 0], [.04, 0]])],
                                     [*line[:-2], [R, 0], [.04, 0], [.08, -.15], [.078, -.15], [.038, 0], [0, 0]]),
  'boat tail and tube of two solids': ([solid([*line[:-2], [R, .3], [0, .3]]), solid([[0, .3], [R, .3], [.06, 0], [0, 0]], 40, 3)], [*line[:-2], [R, .3], [.06, 0], [0, 0]]),
  'five solids, gaps of 1 mm between them': ([solid([*line[:-2], [R, 1.2], [0, 1.2]]), *[solid([[0, 1.199-.3*k], [R, 1.199-.3*k], [R, .9-.3*k], [0, .9-.3*k]], 36+k, k) for k in range(4)]], body),
  'five solids that touch, other triangles': ([solid([*line[:-2], [R, 1.2], [0, 1.2]]), *[solid([[0, 1.2-.3*k], [R, 1.2-.3*k], [R, .9-.3*k], [0, .9-.3*k]], 36+k, k) for k in range(4)]], body),
  'five solids that touch, same triangles': ([solid([*line[:-2], [R, 1.2], [0, 1.2]]), *[solid([[0, 1.2-.3*k], [R, 1.2-.3*k], [R, .9-.3*k], [0, .9-.3*k]]) for k in range(4)]], body),
}
for t in (.5, 1, 1.5, 2, 2.5, 3, 4, 5):                                          # a layer around half of the tube, as a coating may be drawn
    cases[f'layer of {t} mm around the tube'] = [solid(body), sleeve(tube(R, R+t/1e3, .3, .9), 40, 3)], bump(.3, .9, R+t/1e3)
    cases[f'layer of {t} mm around the tube, same triangles'] = [solid(body), sleeve(tube(R, R+t/1e3, .3, .9))], bump(.3, .9, R+t/1e3)
for n in (6, 8, 10, 12, 16):
    cases[f'{n} fins in one row'] = [solid(body), *[fin(360*k/n) for k in range(n)]], body
    cases[f'{n} fins in each of two rows'] = [solid(body), *[fin(360*k/n) for k in range(n)], *[fin(360*k/n, z0=.8, root=.15) for k in range(n)]], body
if __name__ == '__main__':
    print(pathlib.Path(tree).name)
    for name, (parts, true) in cases.items():
        if wanted and not any(w in name for w in wanted): continue
        true = np.array(true, float); true = true if true[0, 1] > true[-1, 1] else true[::-1]; begun = time.time(); size = np.ptp(true[:, 1])
        area = lambda o: np.pi*np.sum((o[:-1, 0]+o[1:, 0])*np.linalg.norm(np.diff(o, axis=0), axis=1))
        try: b = rb.find_round_body(np.concatenate(parts))
        except Exception as e: print(f'{name:47s} {type(e).__name__}: {e.told("m", 1.) if hasattr(e, "told") else str(e)[:110]}', flush=True); continue
        if b is None: print(f'{name:47s} no round body', flush=True); continue
        o = b.outline - [0, b.outline[:, 1].max() - true[:, 1].max()]
        many = lambda l: np.concatenate([p + (q-p)*np.linspace(0, 1, 2+int(np.linalg.norm(q-p)/.005))[:, None] for p, q in zip(l[:-1], l[1:])]); away = max(rb._nearest_piece(true, many(o))[0].max(), rb._nearest_piece(o, many(true))[0].max())
        print(f'{name:47s} {"RIGHT" if away < .003*size else "WRONG"}  {np.ptp(o[:, 1]):.3f} m long (true {size:.3f}), {o[:, 0].max():.3f} in radius ({true[:, 0].max():.3f}), {area(o):.3f} m2 ({area(true):.3f}), outlines {1e3*away:.1f} mm apart, {time.time()-begun:.1f} s', flush=True)
