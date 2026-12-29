"""step_down.py CHECKOUT: a nose that is 2 to 30 mm wider or narrower than the tube behind it, both of them solids. What does the outline look like at the step,
and does GHOST take it? "REFUSED" gives GHOST's text. The true outline has the corners (radius of the nose, 1.0) and (0.1, 1.0) there, in m.
"""
import sys, pathlib
tree = sys.argv[1]; source = pathlib.Path(__file__).with_name('other_solids.py'); __file__ = str(source)
exec(source.read_text().split("\nif __name__ == '__main__':")[0])
np.set_printoptions(precision=6, suppress=True, linewidth=200)
looks = np.array([[0, 0, 1.], [1., 0, 0]])
extra = {}
for t in (.002, .005, .01, .03):
    w = np.concatenate([ogive_line(1.6, .1+t, .4, 14)[:-2], [[.1+t, 1.0], [.1, 1.0], [.1, 0], [0, 0]]])
    for how, (n, a) in (('same', (36, 0)), ('other', (40, 3))):
        extra[f'nose {1e3*t:.0f} mm wider, {how} triangles'] = [solid([*w[:-4], [.1+t, 1.0], [0, 1.0]]), solid([[0, 1.0], [R, 1.0], [R, 0], [0, 0]], n, a)], w
for t in (.002, .005, .01, .03):
    w = np.concatenate([ogive_line(1.6, .1-t, .4, 14)[:-2], [[.1-t, 1.0], [.1, 1.0], [.1, 0], [0, 0]]])
    for how, (n, a) in (('same', (36, 0)), ('other', (40, 3))):
        extra[f'nose {1e3*t:.0f} mm narrower, {how} triangles'] = [solid([*w[:-4], [.1-t, 1.0], [0, 1.0]]), solid([[0, 1.0], [R, 1.0], [R, 0], [0, 0]], n, a)], w
print(pathlib.Path(tree).name)
for name, (parts, true) in extra.items():
    try: b = rb.find_round_body(np.concatenate(parts))
    except Exception as e: print(f'{name:38s}', type(e).__name__, str(e)[:90]); continue
    o = b.outline; near = o[np.abs(o[:, 1]-b.outline[:, 1].max()+.6) < .02]
    try: rb.solved_fields(b, looks, [1.]); said = 'solved'
    except Exception as e: said = 'REFUSED ' + str(e)[:80]
    print(f'{name:38s}', said, ' '.join(f'({r:.5f},{z:.5f})' for r, z in near), flush=True)
