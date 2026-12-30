"""regions_exact.py CHECKOUT [GHZ=3,6.546,10.72] [N=-20] [STEP=2.5] [only=NAME;NAME]

Spheres whose exact answer is known however their coating is drawn: areas filled with a material that is air, one
coating drawn as several materials with the same values, a coating on a coating, an air pocket all around. Metal
20 mm in radius, coating to 24 mm. At 6.546 and 10.72 GHz the hollow inside of the metal resonates (ka 2.744 and
4.493). For each: the largest error of the field over that of the straight look, and the largest error in dB, over
aspects 0 to 180.
"""
import os, sys, time
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
import exact
from ghost_kit import snapshot
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
A, B, MID = .020, .024, .022
N = opt.get('N', '-20')
LOOKS = np.arange(0., 181., 7.5)


STEP = float(opt.get('STEP', 2.5))


def arc(r, first, last, step=STEP):
    t = np.radians(np.linspace(first, last, int(round(abs(last - first) / step)) + 1))
    points = np.c_[r * np.sin(t), r * np.cos(t)]
    points[np.abs(points) < 1e-15] = 0.
    # Same area as the circle, so that the corners of the outline do not make the body smaller.
    d = np.radians(step)
    return points * np.sqrt(d / np.sin(d))


def spoke(r0, r1, at):
    s = np.sqrt(np.radians(STEP) / np.sin(np.radians(STEP)))
    t = np.radians(at)
    return s * np.array([[r0 * np.sin(t), r0 * np.cos(t)], [r1 * np.sin(t), r1 * np.cos(t)]])


p = lambda kind, one=0, two=0: f'{kind} {N} 0 {one} {two}'
metal = lambda a, b: (p(2), arc(A, a, b), False)
under = lambda mat, a, b, r=A: (p(4, mat), arc(r, a, b), False)
skin = lambda mat, a, b, r=B: (p(3, mat), arc(r, a, b), False)
AIR, ONE = '1 0 1 0', '3 -0.3 1.2 -0.1'
E, M = 3 - .3j, 1.2 - .1j
SECOND = '6 -1 1 0'
cases = {
    'whole coating': ([under(1, 0, 180), skin(1, 0, 180)], ONE, [(B, E, M)]),
    'whole coating of air': ([under(1, 0, 180), skin(1, 0, 180)], AIR, []),
    'cap of air, 60 degrees': ([under(1, 0, 60), metal(60, 180), skin(1, 0, 60), (p(3, 1), spoke(B, A, 60), False)], AIR, []),
    'belt of air, 60 to 100': ([metal(0, 60), under(1, 60, 100), metal(100, 180), (p(3, 1), spoke(A, B, 60), False), skin(1, 60, 100),
                               (p(3, 1), spoke(B, A, 100), False)], AIR, []),
    'two caps of one air': ([under(1, 0, 50), metal(50, 130), under(1, 130, 180), skin(1, 0, 50), (p(3, 1), spoke(B, A, 50), False),
                             (p(3, 1), spoke(A, B, 130), False), skin(1, 130, 180)], AIR, []),
    'two caps of two airs': ([under(1, 0, 50), metal(50, 130), under(2, 130, 180), skin(1, 0, 50), (p(3, 1), spoke(B, A, 50), False),
                              (p(3, 2), spoke(A, B, 130), False), skin(2, 130, 180)], AIR + '|' + AIR, []),
    'two layers of one material': ([under(2, 0, 180), (p(5, 1, 2), arc(MID, 0, 180), False), skin(1, 0, 180)], ONE + '|' + ONE, [(B, E, M)]),
    'three layers of one material': ([under(3, 0, 180), (p(5, 2, 3), arc(.0215, 0, 180), False), (p(5, 1, 2), arc(.023, 0, 180), False),
                                      skin(1, 0, 180)], '|'.join([ONE] * 3), [(B, E, M)]),
    'belt of the same material': ([under(1, 0, 60), under(2, 60, 100), under(1, 100, 180), skin(1, 0, 60), skin(2, 60, 100), skin(1, 100, 180),
                                   (p(5, 1, 2), spoke(A, B, 60), False), (p(5, 1, 2), spoke(B, A, 100), False)], ONE + '|' + ONE, [(B, E, M)]),
    'cap of air on the coating': ([under(1, 0, 180), (p(5, 2, 1), arc(MID, 0, 60), False), skin(2, 0, 60), (p(3, 2), spoke(B, MID, 60), False),
                                   skin(1, 60, 180, MID)], ONE + '|' + AIR, [(MID, E, M)]),
    'belt of air on the coating': ([under(1, 0, 180), skin(1, 0, 60, MID), (p(3, 2), spoke(MID, B, 60), False), skin(2, 60, 100),
                                    (p(3, 2), spoke(B, MID, 100), False), (p(5, 2, 1), arc(MID, 60, 100), False), skin(1, 100, 180, MID)],
                                   ONE + '|' + AIR, [(MID, E, M)]),
    'air pocket all around': ([metal(0, 180), (p(3, 1), arc(MID, 180, 0), False), skin(1, 0, 180)], ONE, [(MID, 1, 1), (B, E, M)]),
    'the same pocket as a material': ([under(2, 0, 180), (p(5, 1, 2), arc(MID, 0, 180), False), skin(1, 0, 180)], ONE + '|' + AIR,
                                      [(MID, 1, 1), (B, E, M)]),
    'filled ring in the coating': ([under(1, 0, 60), under(2, 60, 100), under(1, 100, 180), skin(1, 0, 180),
                                    (p(5, 1, 2), spoke(A, MID, 60)[::-1], False), (p(5, 1, 2), arc(MID, 60, 100), False),
                                    (p(5, 1, 2), spoke(A, MID, 100), False)][:3] + [skin(1, 0, 180)] +
                                   [(p(5, 1, 2), np.vstack([spoke(A, MID, 60), arc(MID, 60, 100)[1:], spoke(MID, A, 100)[1:]]), False)],
                                   ONE + '|' + ONE, [(B, E, M)]),
    'two coatings': ([under(2, 0, 180), (p(5, 1, 2), arc(MID, 0, 180), False), skin(1, 0, 180)], ONE + '|' + SECOND,
                     [(MID, 6 - 1j, 1), (B, E, M)]),
}
if __name__ == '__main__':
    wanted = opt.get('only', '').split(';') if 'only' in opt else list(cases)
    for ghz in map(float, opt.get('GHZ', '3,6.546,10.72').split(',')):
        for name in wanted:
            parts, media, layers = cases[name]
            lines = '\n'.join(f'{i + 1} {m}' for i, m in enumerate(media.split('|')))
            right = exact.sphere(A, layers, ghz)
            start = time.time()
            try:
                out = solve_monostatic_rcs_bor(snapshot(parts, dielectrics=lines), [ghz], LOOKS.tolist(), geometry_units='meters')
            except Exception as problem:
                print(f'{os.path.basename(tree)} {ghz:6.3f} GHz {name:30s} refused: {str(problem)[:150]}', flush=True)
                continue
            f = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in out['co_solved_samples'][c]] for c in ('VV', 'HH')])
            # GHOST's sign and phase origin are those of the exact series up to one sign.
            off = min((np.abs(s * f - right).max() for s in (1, -1, 1j, -1j)))
            print(f'{os.path.basename(tree)} {ghz:6.3f} GHz {name:30s} field off by at most {off / abs(right):.5f}, level by {np.abs(exact.db(f) - exact.db(right)).max():.3f} dB; '
                  f'{exact.db(right):.2f} dBsm; {time.time() - start:.1f} s', flush=True)
