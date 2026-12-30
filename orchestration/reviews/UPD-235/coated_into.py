"""coated_into.py CHECKOUT: a tube with a coating and a thinner one of bare metal in front of it (radius less by STEP mm), which touches it or goes into it: how much of the ring at the joint counts as an edge, 1 and 3 GHz.
coated_into.py CHECKOUT levels [OHM=377] [STEP=0,1,3] [thin]: the same against GHOST's exact solution of the coated round body: levels within 40 dB of the peak that are within 3 dB of it, for one solid, for two that touch, and for two of which the thinner goes 5 mm into the other. With "thin" the thinner tube has the coating and the thicker one is bare."""
import sys, pathlib
tree, more = sys.argv[1], sys.argv[2:]; sys.argv = ['x', tree, '0', '0', *[a for a in more if '=' in a]]
exec((pathlib.Path(__file__).resolve().parents[1]/'UPD-261/rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0])
R, n = .1, 72; print(tree.split('/')[-1], '| share of the ring at the joint that counts at 1 and 3 GHz, by how far the thinner tube goes in, mm')
if 'levels' in more:
    ohm = float(opt.get('OHM', 377)) / 376.730313668; Z = np.full((1, len(bands)), ohm); thick, thin = (0, 1) if 'thin' in more else (1, 0); coat = lambda k, m: np.full(m, k)
    db = lambda f: 20 * np.log10(np.abs(f[:, :, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
    for step in [float(x) * 1e-3 for x in opt.get('STEP', '0,1,3').split(',')]:
        r = R - step; line = np.array([(0., 0.), (R, 0.), (R, 1.), *([(r, 1.)] if step else []), (r, 1.8), (0., 1.8)]); skin = np.array([thick] * (3 if step else 2) + [thin] * 2)
        E = db(np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], skin[::-1], 1., 0., n), looks, bands, impedance=np.concatenate([np.zeros((1, len(bands))), Z]))))
        pieces = [turned(line[[i, i + 1]].tolist(), n) if i not in (0, len(line) - 2) else turned(line[[i, i + 1]].tolist(), n) for i in range(len(line) - 1)]; got = {'one solid': (np.concatenate(pieces), np.concatenate([coat(k, len(q)) for k, q in zip(skin, pieces)]))}
        for word, by in (('touching', 0.), ('5 mm in', 5e-3)):
            a, b = turned([(0., 0.), (R, 0.), (R, 1.), (0., 1.)], n), turned([(0., 1. - by), (r, 1. - by), (r, 1.8), (0., 1.8)], n); got[word] = (np.concatenate([a, b]), np.concatenate([coat(thick, len(a)), coat(thin, len(b))]))
        q = E > E.max(axis=0, keepdims=True) - 40; say = []
        for word, (tri, s) in got.items():
            if word == '5 mm in' and not step: continue
            B = db(MeshBody(MeshShape(tri, skin=s), bounces=1).fields(looks, bands, workers=1, impedance=Z)); far = B - E
            say.append(f'{word} ' + ' '.join(f'{name} {100 * (np.abs(far[:, f, p])[q[:, f, p]] <= 3).mean():.0f}%' for f in range(len(bands)) for p, name in enumerate((f'{bands[f]:g} GHz VV', 'HH'))) + f', all {100 * (np.abs(far)[q] <= 3).mean():.1f}%')
        print(f'  step {1e3 * step:g} mm, {opt.get("OHM", "377")} ohm on the {"thinner" if thin else "thicker"} tube: ' + '; '.join(say), flush=True)
    sys.exit()
for step in (0., .3, 1., 3., 6.):
    row = []
    for by in (0., .3, 1., 5., 30., 200.):
        a, b = turned([(0., 0.), (R, 0.), (R, 1.), (0., 1.)], n), turned([(0., 1. - by * 1e-3), (R - step * 1e-3, 1. - by * 1e-3), (R - step * 1e-3, 1.8), (0., 1.8)], n)
        body = MeshBody(MeshShape(np.concatenate([a, b]), skin=np.r_[np.ones(len(a), int), np.zeros(len(b), int)]), bounces=1)
        e = body.edges_at(np.array(bands)); w = (e.share @ e.rungs) * e.length[:, None]; q = (np.abs(e.along[:, 2]) < .12) & (np.abs(e.middle[:, 2] - 1.) < 4e-3); row.append('/'.join(f'{x:.2f}' for x in w[q].sum(axis=0) / (2 * n * R * np.sin(np.pi / n))))
    print(f'  thinner by {step:g} mm: ' + '  '.join(f'{by:g}: {x}' for by, x in zip((0, .3, 1, 5, 30, 200), row)), flush=True)
