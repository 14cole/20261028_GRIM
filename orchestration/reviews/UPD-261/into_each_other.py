"""into_each_other.py CHECKOUT [GHZ=1,3] [levels]: two solids whose ends go into each other by a little, as with parts drawn a fraction of a millimeter too long.
A tube 1.7 m long, 0.2 m across, with a nose cone, or a boat tail or a flare, of its own. For each overlap: how much of the ring at the joint counts as an edge in one solid with the same outside, and assembled.
With "levels" also how many levels within 40 dB of the highest are within 3 dB of GHOST's exact solution, for the one solid and assembled, and how far the two are apart at most."""
import sys, pathlib
flags = [a for a in sys.argv[2:]]; tree = sys.argv[1]; sys.argv = ['x', tree, '0', '0', *[a for a in flags if '=' in a], 'EXACT=/tmp']
exec(pathlib.Path(__file__).with_name('rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0])
R, SIDES = .1, 72
def pair(kind, lean, by):
    """The outlines of the two solids, rear to nose, and the z of the joint."""
    t = np.tan(np.radians(lean)); long = 1.7
    if kind == 'nose cone': high = R / t; return [[(0., 0.), (R, 0.), (R, long), (0., long)], [(0., long - by), (R, long - by), (0., long - by + high)]], long
    if kind == 'boat tail': high = .4 * R / t; return [[(0., 0.), (.6 * R, 0.), (R, high), (0., high)], [(0., high - by), (R, high - by), (R, high - by + long), (0., high - by + long)]], high
    high = .4 * R / t; return [[(0., 0.), (1.4 * R, 0.), (R, high), (0., high)], [(0., high - by), (R, high - by), (R, high - by + long), (0., high - by + long)]], high
OVER = [0., .1, .3, .5, .8, 1.2, 1.6, 2., 3.]
print(f'{tree.rstrip("/").split("/")[-1]}: share of the ring at the joint that counts, one solid/assembled, at {bands[-1]:g} GHz; a level is {.25e-3 * 1.8 * 1e3:.2f} mm, the play {1.8:.1f} mm (nose cone of 45 degrees)')
print('  goes into the other by, mm    ' + ' '.join(f'{b:9g}' for b in OVER))
for kind, leans in (('nose cone', (15, 30, 45, 60)), ('boat tail', (10, 20, 30, 45)), ('flare', (15, 30, 45))):
    for lean in leans:
        row, far = [], []
        for b in OVER:
            parts, z = pair(kind, lean, b * 1e-3); line = together(parts); one = MeshBody(MeshShape(turned(line, SIDES)), bounces=1); many = MeshBody(MeshShape(np.concatenate([turned(p, SIDES) for p in parts])), bounces=1)
            at = [min(rings(body, line), key=lambda g: abs(g[0] - z))[1][-1] for body in (one, many)]; row.append(f'{at[0]:4.2f}/{at[1]:4.2f}')
            if 'levels' in flags and b in (.3, .8, 1.6):
                f = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., SIDES), looks, bands))[:, :, :2]; E = 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi)
                A, B = level(one), level(many); q = E > E.max(axis=0, keepdims=True) - 40; far.append(f'{b:g} mm: {100 * (np.abs(A - E)[q] <= 3).mean():.0f}/{100 * (np.abs(B - E)[q] <= 3).mean():.0f}% within 3 dB of exact, apart over 3 dB {(np.abs(A - B)[q] > 3).sum()} of {q.sum()}, most {np.abs(A - B)[q].max():.1f} dB')
        print(f'  {kind} of {lean:2d} degrees:    ' + ' '.join(row), flush=True)
        for x in far: print('       ' + x, flush=True)
