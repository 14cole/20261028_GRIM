"""same_as_before.py CHECKOUT SEED COUNT             prints the fields, one line for each body
same_as_before.py compare OLD.log NEW.log [show]  compares two such prints

Random round bodies that both versions solve, each kind COUNT times: how far do the fields of the two versions lie apart, compared with the
body's peak? Bare metal, an impedance on it, impedance bands, a complete coating, two complete coatings, a coated part, a dielectric body, a
dielectric body in a shell, a card. The session says: metal bodies and bodies with one complete coating keep their results, the others move by a few hundredths of a dB.
"""
import json, os, sys, time
import numpy as np
KINDS = 'metal', 'impedance', 'bands', 'coated', 'two coatings', 'partly coated', 'dielectric', 'dielectric in a shell', 'card'


def body(kind, rng):
    """Outlines from the +z end to the -z end, in wavelengths of free space; coatings outside."""
    n = int(rng.integers(2, 5)); half = rng.uniform(.3, 1.2)
    z = np.sort(rng.uniform(-half, half, n))[::-1]; z[0], z[-1] = half, -half
    r = rng.uniform(.15, .7, n)
    core = [(0., half + (rng.uniform(.1, .4) if rng.random() < .5 else 0.)), *zip(r, z), (0., -half)]
    thick = rng.uniform(.02, .06)
    eps, mu = complex(rng.uniform(1.5, 6.), -rng.uniform(.01, 1.5)), complex(rng.uniform(1., 2.), -rng.uniform(0., .8))
    media = [(eps, mu), (complex(rng.uniform(1.5, 4.), -rng.uniform(.01, .5)), 1 + 0j)]
    ohm = complex(rng.uniform(20., 600.), rng.uniform(-200., 200.))

    def out(line, t):
        """The outline a thickness t farther out: every side moved along its normal, met with its neighbors."""
        p = np.array(line, float); d = np.diff(p, axis=0); normal = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
        q = [np.array([0., p[0, 1] + t / max(abs(normal[0, 1]), 1e-9)])]
        for i in range(1, len(p) - 1):
            a, b = normal[i - 1], normal[i]
            q.append(p[i] + np.linalg.solve(np.array([a, b]), [t, t]))
        q.append(np.array([0., p[-1, 1] - t / max(abs(normal[-1, 1]), 1e-9)]))
        return [tuple(map(float, x)) for x in q]
    if kind == 'metal': return [('2 0 0 0 0', core, False)], [], None
    if kind == 'impedance': return [('2 0 1 0 0', core, False)], [], ohm
    if kind == 'bands':
        k = int(rng.integers(1, len(core) - 1)); return [('2 0 1 0 0', core[:k + 1], False), ('2 0 0 0 0', core[k:], False)], [], ohm
    if kind == 'card':                                    # an open sheet from the axis
        return [('1 0 1 0 0', core[:3], False)], [], ohm
    if kind == 'dielectric': return [('3 0 0 1 0', core, False)], media, None
    if kind == 'coated': return [('3 0 0 1 0', out(core, thick), False), ('4 0 0 1 0', core, False)], media, None
    if kind == 'two coatings':
        return [('3 0 0 1 0', out(core, 2 * thick), False), ('5 0 0 1 2', out(core, thick), False), ('4 0 0 2 0', core, False)], media, None
    if kind == 'dielectric in a shell': return [('3 0 0 1 0', out(core, thick), False), ('5 0 0 1 2', core, False)], media, None
    if kind == 'partly coated':                           # a coated tube between two bare ends
        a, b, cut, low = rng.uniform(.2, .5), half, rng.uniform(.1, .5) * half, -rng.uniform(.1, .5) * half
        return [('2 0 0 0 0', [(0., b), (a, b), (a, cut)], False), ('3 0 0 1 0', [(a, cut), (a + thick, cut), (a + thick, low), (a, low)], False),
                ('4 0 0 1 0', [(a, cut), (a, low)], False), ('2 0 0 0 0', [(a, low), (a, -b), (0., -b)], False)], media, None


def solve(tree, seed, count):
    sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
    from ghost_kit import snapshot
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    ghz = 10.; wave = 299792458. / ghz / 1e9
    for number in range(count):
        for index, kind in enumerate(KINDS):
            parts, media, ohm = body(kind, np.random.default_rng([seed, number, index]))
            snap = snapshot([(p, [(x * wave, y * wave) for x, y in line], closed) for p, line, closed in parts],
                            impedances='' if ohm is None else f'1 constant {ohm.real:.12g} {ohm.imag:.12g} 0 0',
                            dielectrics='\n'.join('%d %.12g %.12g %.12g %.12g' % (i + 1, e.real, e.imag, m.real, m.imag) for i, (e, m) in enumerate(media)))
            start = time.time()
            try:
                out = solve_monostatic_rcs_bor(snap, [ghz], np.arange(0., 181., 9.).tolist(), geometry_units='meters')
                f = [[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in out['co_solved_samples'][c]] for c in ('VV', 'HH')]
                print(json.dumps(dict(kind=kind, seed=seed, number=number, seconds=round(time.time() - start, 1), f=f)), flush=True)
            except Exception as problem:
                print(json.dumps(dict(kind=kind, seed=seed, number=number, seconds=round(time.time() - start, 1), problem=f'{type(problem).__name__}: {problem}'[:300])), flush=True)


def main():
    if sys.argv[1] != 'compare': return solve(os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
    a, b = ({(d['seed'], d['number'], d['kind']): d for d in (json.loads(line) for line in open(name, encoding='utf-8', errors='replace') if line.startswith('{"kind"'))} for name in sys.argv[2:4])
    both = sorted(set(a) & set(b))
    print(f'{len(a)} and {len(b)} answers, {len(both)} of the same bodies; seconds together {sum(a[k]["seconds"] for k in both):.0f} and {sum(b[k]["seconds"] for k in both):.0f}')
    for kind in KINDS:
        rows, told = [], []
        for key in both:
            if key[2] != kind: continue
            x, y = a[key], b[key]
            if 'f' in x and 'f' in y:
                f, g = (np.array(v['f'])[..., 0] + 1j * np.array(v['f'])[..., 1] for v in (x, y))
                near = np.abs(f) > np.abs(f).max() * 10 ** (-40 / 20)
                rows.append((np.abs(f - g).max() / np.abs(f).max(), np.abs(20 * np.log10(np.abs(g[near]) / np.abs(f[near]))).max(), key[:2]))
            else: told.append((key[:2], x.get('problem', 'solved')[:150], y.get('problem', 'solved')[:150]))
        rows.sort(reverse=True)
        if rows: print(f'  {kind:22s} {len(rows):3d} bodies: fields apart by at most {rows[0][0]:.1e} of the peak, median {np.median([r[0] for r in rows]):.1e}; levels within 40 dB of the peak by at most {max(r[1] for r in rows):.3f} dB' + (f'; most in {[r[2] for r in rows[:3]]}' if 'show' in sys.argv else ''))
        for number, x, y in told[:6]: print(f'     {kind} {number}: before {x} | now {y}')


if __name__ == '__main__':
    main()
