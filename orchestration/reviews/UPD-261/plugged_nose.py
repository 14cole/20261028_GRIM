"""plugged_nose.py CHECKOUT [GHZ=1,3] [WALL=1,3,10] [LOOSE=0,.2,.5] [GAP=0,.3,1,1.7]: a nose cone or boat tail with a shoulder that plugs into a hollow tube, as in CAD, against the same outside as one solid.
A tube 1.7 m long, 0.2 m across, with a wall of WALL mm; the shoulder is 50 mm long, LOOSE mm thinner than the bore; the joint stands GAP mm open. Printed: the share of the ring at the joint that counts as an edge, one solid/assembled, for each frequency; lines that differ by more than a tenth are marked."""
import sys, pathlib
flags = sys.argv[2:]; tree = sys.argv[1]; sys.argv = ['x', tree, '0', '0', *[a for a in flags if '=' in a]]
exec(pathlib.Path(__file__).with_name('rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0])
R, SIDES, LONG, IN = .1, 72, 1.7, .05; many_of = lambda key, usual: [float(x) for x in opt.get(key, usual).split(',')]
print(f'{tree.rstrip("/").split("/")[-1]}: share of the ring at the joint that counts, one solid/assembled, at {", ".join(f"{b:g}" for b in bands)} GHz; a level is {.25e-3 * 1.8 * 1e3:.2f} mm'); wrong = cases = 0
for kind, leans in (('nose cone', (8, 15, 30, 45, 60)), ('boat tail', (8, 15, 30, 45))):
    for lean in leans:
        t = np.tan(np.radians(lean)); high = R / t if kind == 'nose cone' else .4 * R / t; z = LONG
        for wall in many_of('WALL', '1,3,10'):
            row = []
            for loose in many_of('LOOSE', '0,.2,.5'):
                for gap in many_of('GAP', '0,.3,1,1.7'):
                    b, s, g = R - wall * 1e-3, R - (wall + loose) * 1e-3, gap * 1e-3
                    tube = [(0., 0.), (R, 0.), (R, z), (b, z), (b, .1), (0., .1)]                              # a cup, closed at the far end
                    plug = [(0., z + g - IN), (s, z + g - IN), (s, z + g), (R, z + g), *([(0., z + g + high)] if kind == 'nose cone' else [(.6 * R, z + g + high), (0., z + g + high)])]
                    whole = [(0., 0.), (R, 0.), (R, z), *([(0., z + high)] if kind == 'nose cone' else [(.6 * R, z + high), (0., z + high)])]
                    one, many = MeshBody(MeshShape(turned(whole, SIDES)), bounces=1), MeshBody(MeshShape(np.concatenate([turned(tube, SIDES), turned(plug, SIDES)])), bounces=1)
                    def at(body):
                        e = body.edges_at(np.array(bands)); w = (e.share @ e.rungs) * e.length[:, None]; near = np.abs(e.middle[:, 2] - z) < 4e-3; return w[near].sum(axis=0) / (2 * SIDES * R * np.sin(np.pi / SIDES))
                    A, B = at(one), at(many); off = np.abs(A - B).max() > .1; cases += 1; wrong += off
                    row.append(f'{loose:g}/{gap:g}: ' + ' '.join(f'{x:.2f}/{y:.2f}' for x, y in zip(A, B)) + (' <--' if off else ''))
            print(f'  {kind} of {lean} degrees, wall {wall:g} mm, looser by/gap in mm: ' + '; '.join(row), flush=True)
print(f'  {wrong} of {cases} off by more than a tenth')
