"""two_points.py CHECKOUT [CASE GHZ ...]: a filled gap in a wide panel less the same panel without it, for a line part of Assembly, solved as the Solver page does it by default (the drawn mesh, cubic elements, local rule).
Does the drawing without the gap need the gap's two corner points? With them, the panel's upper side is cut into the same pieces in both runs. Without them it is one line.
CASE = panel width x height @ gap's place : gap's width x depth : eps' : eps'' in mm, or a letter of seam_in_panel.py. The reference has extra points beside both corners of the gap, down to a 1/32 of its width, in both drawings, and 1.5 times the panels."""
import os, sys, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
keep_argv = sys.argv[:]; here = os.path.dirname(os.path.abspath(__file__)); sys.argv = sys.argv[:2]
source = os.path.join(here, '../../cross_review/results/codex_second_round/scripts/seam_in_panel.py'); __file__, mine = source, __file__
exec(open(source, encoding='utf-8').read().split('for case, ghz in zip(')[0]); __file__ = mine; sys.argv = keep_argv
asked = sys.argv[2:] or ['E', '2.95', 'E', '3', 'A', '2.95', 'D', '3.02', '300x50@20:0.5x3:1:0', '10', '300x50@20:2x5:3.1:-0.09', '10', '400x60@0:0.25x2:3.1:-0.09', '6']
level = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-300))


def pieces(p, q, w, near_p, near_q):
    """The line from p to q with points at w/32, 3 w/32, 9 w/32 ... from the marked ends, up to a third of it."""
    p, q = np.asarray(p, float), np.asarray(q, float); long = np.hypot(*(q - p)); steps = [w / 32 * 3 ** k for k in range(12) if w / 32 * 3 ** k < long / 3]
    at = sorted({0., long, *(steps if near_p else []), *([long - s for s in steps] if near_q else [])})
    return np.array([p + (q - p) * s / long for s in at])


def drawings(case):
    size, seam, e1, e2 = CODEX.get(case, case).split(':'); size, x = size.split('@'); (a, h), (w, d), x = [[float(v) / 1e3 for v in t.split('x')] for t in (size, seam)] + [float(x) / 1e3]
    t = h / 2; l, r = x - w / 2, x + w / 2; rest = [[a / 2, t], [a / 2, -t], [-a / 2, -t], [-a / 2, t]]; material = f'1 {e1} {e2} 1 0'
    there = snap([('2 0 0 0 0', np.array([[r, t], *rest, [l, t]])), ('3 0 0 1 0', np.array([[l, t], [r, t]])), ('4 0 0 1 0', np.array([[l, t], [l, t - d], [r, t - d], [r, t]]))], material)
    fine_side = lambda: np.vstack([pieces([r, t], rest[0], w, True, False), rest[1:-1], pieces(rest[-1], [l, t], w, False, True)])
    fine_top = pieces([l, t], [r, t], w, True, True)
    fine = snap([('2 0 0 0 0', fine_side()), ('3 0 0 1 0', fine_top), ('4 0 0 1 0', np.vstack([pieces([l, t], [l, t - d], w, True, False), pieces([r, t - d], [r, t], w, False, True)]))], material)
    return there, snap([('2 0 0 0 0', np.array([[r, t], *rest, [l, t], [r, t]]))]), snap([('2 0 0 0 0', np.array([*rest, rest[0]]))]), fine, snap([('2 0 0 0 0', np.vstack([fine_side(), fine_top[1:]]))])


def solve(s, strategy='local', factor=None):
    s = scale_snapshot_panel_density(s, factor) if factor else s
    return field(solve_monostatic_rcs_2d(s, [ghz], LOOKS, geometry_units='meters', execution_options=dict(automatic_options(), basis_order=3, mesh_strategy=strategy, mesh_grading=True, **OPTIONS)))


print(f'{os.path.basename(sys.argv[1])}: looks more than 3 dB off within 20 and 40 dB of the peak, and the largest error within 40 dB')
for case, ghz in zip(asked[::2], map(float, asked[1::2])):
    begun = time.time(); there, kept, one, fine, fine_plain = drawings(case); gap = solve(there); plain = solve(kept); right = solve(fine, factor=1.5) - solve(fine_plain, factor=1.5); other = solve(fine) - solve(fine_plain)
    for title, got in (("with the gap's two corner points", gap - plain), ('one line', gap - solve(one))):
        told = []
        for p, name in ((0, 'VV'), (1, 'HH')):
            x, e = level(right[p]), level(got[p]) - level(right[p]); near, far = x > x.max() - 20, x > x.max() - 40; i = np.argmax(np.where(far, abs(e), 0)); sure = abs(level(other[p]) - x)[far].max()
            told.append(f'{name} {(abs(e[near]) > 3).sum()} of {near.sum()}, {(abs(e[far]) > 3).sum()} of {far.sum()}, {e[i]:+.2f} dB ({x.max() - level(plain[p]).max():.0f} dB from the panel, reference sure within {sure:.2f})')
        print(f'{case} at {ghz:g} GHz, {title}: ' + '; '.join(told), flush=True)
    print(f'   {time.time() - begun:.0f} s')
