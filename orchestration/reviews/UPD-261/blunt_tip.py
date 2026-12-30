"""blunt_tip.py CHECKOUT [CHECKOUT ...] [GHZ=1,3] [OVER=-1,-.4,-.2,-.1,0,.1,.2,.4,1] [PAIRS=20:45,35:75] [levels] [EXACT=FOLDER] [step]: a nose of two solids, a cone that is cut off and a blunter tip on top, whose base is wider than the cut by OVER mm (narrower if negative).
A tube 1.6 m long and 0.2 m across with a cone of LEAN degrees per side up to half the radius, and a tip of TIP degrees as a solid of its own; LEAN 0 puts the tip on the tube itself. Printed: the share of the ring at the joint that counts as an edge, one solid with no step/assembled, for each frequency.
With "levels" also how far the two are apart at 0 to 180 degrees, by depth below the peak, and how many levels are within 3 dB of GHOST's exact solution for the body without the step. FOLDER keeps the exact solutions.
With "step" the one solid has the same step as the two, instead of none, and so has the body of the exact solution."""
import sys, pathlib
if __name__ == '__main__':
    trees = [a for a in sys.argv[1:] if '=' not in a and a not in ('levels', 'step')]; flags = [a for a in sys.argv[1:] if a not in trees]
    if len(trees) > 1:
        import subprocess
        for t in trees: subprocess.run([sys.executable, '-W', 'ignore', __file__, t, *flags])
        sys.exit()
    tree = trees[0]; here = __file__; sys.argv = ['x', tree, '0', '0', *[a for a in flags if '=' in a]]
    exec(pathlib.Path(here).with_name('rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0])
    R, SIDES, LONG = .1, 72, 1.6; OVER = [float(x) for x in opt.get('OVER', '-1,-.4,-.2,-.1,0,.1,.2,.4,1').split(',')]; wrong = cases = 0; total = np.zeros((4, 4))
    pairs = [tuple(map(float, p.split(':'))) for p in opt.get('PAIRS', '20:45,30:45,35:75,40:60,45:60,45:80,60:80').split(',')]
    print(f'{tree.rstrip("/").split("/")[-1]}: one solid/assembled at {", ".join(f"{b:g}" for b in bands)} GHz; a level is about {.25e-3 * 1.7 * 1e3:.2f} mm'); print('  tip wider by, mm            ' + ' '.join(f'{o:>{10 * len(bands) - 1}g}' for o in OVER))
    for lean, tip in pairs:
        row, far = [], []
        for over in OVER:
            r = .5 * R if lean else R; z = LONG + (.5 * R / np.tan(np.radians(lean)) if lean else 0.); b = r + over * 1e-3; ahead = 1 / np.tan(np.radians(tip)); cone = [(r, z)] if lean else []
            low = [(0., 0.), (R, 0.), (R, LONG), *cone, (0., z)]; top = [(0., z), (b, z), (0., z + b * ahead)]; whole = [(0., 0.), (R, 0.), (R, LONG), *cone, (0., z + r * ahead)] if 'step' not in flags or not over else [(0., 0.), (R, 0.), (R, LONG), *cone, (b, z), (0., z + b * ahead)]
            def at(parts):
                body = MeshBody(MeshShape(np.concatenate([turned(p, SIDES) for p in parts])), bounces=1); e = body.edges_at(np.array(bands)); w = (e.share @ e.rungs) * e.length[:, None]; near = (np.abs(e.middle[:, 2] - z) < 2e-3) & (np.hypot(e.middle[:, 0], e.middle[:, 1]) > .9 * r)
                return w[near].sum(axis=0) / (2 * SIDES * r * np.sin(np.pi / SIDES)), body
            (A, one), (B, many) = at([whole]), at([low, top]); cases += 1; wrong += np.abs(A - B).max() > .1; row.append(' '.join(f'{x:4.2f}/{y:4.2f}' for x, y in zip(A, B)))
            if 'levels' in flags:
                kept = pathlib.Path(opt['EXACT']) / f'tip_{lean:g}_{tip:g}_{"_".join(f"{x:g}" for x in bands)}{f"_step_{over:g}" if "step" in flags and over else ""}.npy' if 'EXACT' in opt else None
                if kept and kept.exists(): E = np.load(kept)
                else:
                    line = np.array(whole)[::-1]; f = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, np.zeros(len(line) - 1, int), 1., 0., SIDES), looks, bands))[:, :, :2]; E = 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi)
                    if kept: np.save(kept, E)
                P, Q = level(one), level(many); deep = E.max(axis=0, keepdims=True) - E; q = deep < 40; apart = np.abs(P - Q)
                for i in range(4): c = (deep >= 10 * i) & (deep < 10 * i + 10); total[i] += (np.abs(P - E)[c] > 3).sum(), (np.abs(Q - E)[c] > 3).sum(), c.sum(), 0; total[i, 3] = max(total[i, 3], apart[c].max(initial=0))
                far.append(f'{over:g} mm: {100 * (np.abs(P - E)[q] <= 3).mean():.0f}/{100 * (np.abs(Q - E)[q] <= 3).mean():.0f}% within 3 dB of exact, the two apart by over 3 dB in {(apart[q] > 3).sum()} of {q.sum()}, most {apart[q].max():.1f} dB')
        print(f'  {"cone" if lean else "tube"} {lean:2g}, tip {tip:g} degrees:   ' + ' '.join(row), flush=True)
        for x in far: print('       ' + x, flush=True)
    print(f'  {wrong} of {cases} off by more than a tenth')
    if 'levels' in flags: print('  all, levels more than 3 dB from the exact solution, one solid/assembled, by depth below the peak: ' + '; '.join(f'{10 * i}-{10 * i + 10} dB: {int(x[0])}/{int(x[1])} of {int(x[2])}, the two apart by at most {x[3]:.1f} dB' for i, x in enumerate(total)) + f'; together {100 * (1 - total[:, 0].sum() / total[:, 2].sum()):.1f}/{100 * (1 - total[:, 1].sum() / total[:, 2].sum()):.1f}% within 3 dB')
