"""into_each_other.py CHECKOUT [GHZ=1,3] [OVER=0,.1,.3,.5,.8,1.2,1.6,2,3] [ONLY=nose cone,boat tail,flare] [levels] [EXACT=FOLDER]: two solids whose ends go into each other, as with parts drawn a little too long.
A tube 1.7 m long, 0.2 m across, with a nose cone, a boat tail or a flare of its own. For each overlap in mm: how much of the ring at the joint counts as an edge in one solid with the same outside, and assembled.
With "levels" also how many levels within 40 dB of the highest are within 3 dB of GHOST's exact solution, for the one solid and assembled, how far the two are apart at most, and at the end the sum of it all by depth below the peak. FOLDER keeps the exact solutions for the next version."""
import sys, pathlib
flags = [a for a in sys.argv[2:]]; tree = sys.argv[1]; sys.argv = ['x', tree, '0', '0', *[a for a in flags if '=' in a]]
exec(pathlib.Path(__file__).with_name('rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0])
R, SIDES = .1, 72
def pair(kind, lean, by):
    """The outlines of the two solids, rear to nose, and the z of the joint."""
    t = np.tan(np.radians(lean)); long = 1.7
    if kind == 'nose cone': high = R / t; return [[(0., 0.), (R, 0.), (R, long), (0., long)], [(0., long - by), (R, long - by), (0., long - by + high)]], long
    if kind == 'boat tail': high = .4 * R / t; return [[(0., 0.), (.6 * R, 0.), (R, high), (0., high)], [(0., high - by), (R, high - by), (R, high - by + long), (0., high - by + long)]], high
    high = .4 * R / t; return [[(0., 0.), (1.4 * R, 0.), (R, high), (0., high)], [(0., high - by), (R, high - by), (R, high - by + long), (0., high - by + long)]], high
OVER = [float(x) for x in opt.get('OVER', '0,.1,.3,.5,.8,1.2,1.6,2,3').split(',')]; kinds = opt.get('ONLY', 'nose cone,boat tail,flare').split(','); total = np.zeros((4, 4))
said = ', '.join(f'{b:g}' for b in bands)
print(f'{tree.rstrip("/").split("/")[-1]}: share of the ring at the joint that counts, one solid/assembled, at {said} GHz; a level is {.25e-3 * 1.8 * 1e3:.2f} mm, the play {1.8:.1f} mm (nose cone of 45 degrees)')
print('  goes into the other by, mm    ' + ' '.join(f'{b:>{10 * len(bands) - 1}g}' for b in OVER))
for kind, leans in (('nose cone', (15, 30, 45, 60)), ('boat tail', (10, 20, 30, 45)), ('flare', (15, 30, 45))):
    for lean in leans if kind in kinds else ():
        row, far = [], []
        for b in OVER:
            parts, z = pair(kind, lean, b * 1e-3); line = together(parts); one = MeshBody(MeshShape(turned(line, SIDES)), bounces=1); many = MeshBody(MeshShape(np.concatenate([turned(p, SIDES) for p in parts])), bounces=1)
            at = [min(rings(body, line), key=lambda g: abs(g[0] - z))[1] for body in (one, many)]; row.append(' '.join(f'{x:4.2f}/{y:4.2f}' for x, y in zip(*at)))
            if 'levels' in flags and (b in (.3, .8, 1.6) or 'OVER' in opt):
                kept = pathlib.Path(opt['EXACT']) / f'into_{kind.replace(" ", "_")}_{lean}_{b:g}_{said.replace(", ", "_")}.npy' if 'EXACT' in opt else None
                if kept and kept.exists(): E = np.load(kept)
                else:
                    f = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., SIDES), looks, bands))[:, :, :2]; E = 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi)
                    if kept: np.save(kept, E)
                A, B = level(one), level(many); deep = E.max(axis=0, keepdims=True) - E; q = deep < 40
                for i in range(4): c = (deep >= 10 * i) & (deep < 10 * i + 10); total[i] += (np.abs(A - E)[c] > 3).sum(), (np.abs(B - E)[c] > 3).sum(), c.sum(), 0; total[i, 3] = max(total[i, 3], np.abs(A - B)[c].max(initial=0))
                far.append(f'{b:g} mm: {100 * (np.abs(A - E)[q] <= 3).mean():.0f}/{100 * (np.abs(B - E)[q] <= 3).mean():.0f}% within 3 dB of exact, apart over 3 dB {(np.abs(A - B)[q] > 3).sum()} of {q.sum()}, most {np.abs(A - B)[q].max():.1f} dB')
        print(f'  {kind} of {lean:2d} degrees:    ' + ' '.join(row), flush=True)
        for x in far: print('       ' + x, flush=True)
if 'levels' in flags: print('  all, levels more than 3 dB from the exact solution, one solid/assembled, by depth below the peak: ' + '; '.join(f'{10 * i}-{10 * i + 10} dB: {int(x[0])}/{int(x[1])} of {int(x[2])}, the two apart by at most {x[3]:.1f} dB' for i, x in enumerate(total)) + f'; together {100 * (1 - total[:, 0].sum() / total[:, 2].sum()):.1f}/{100 * (1 - total[:, 1].sum() / total[:, 2].sum()):.1f}% within 3 dB')
