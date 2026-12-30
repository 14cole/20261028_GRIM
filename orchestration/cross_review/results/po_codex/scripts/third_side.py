"""third_side.py CHECKOUT CODEX_R11 OUT.npz GHZ CASE... [moved]: does it help to look at all three sides of a ray tube before it is split (R3 of Codex's seventh review)?
Codex's finned bodies, all bounces, 72 azimuths at 0 and 20 degrees up, in three ways: GRIM's (two sides), all three sides, and GRIM's with a limit 1.4 times lower. Each against bounced rays 4 times finer; CPU seconds.
With "moved" each against itself instead: the body mirrored, turned by 33 degrees, and with the corners of its triangles taken in another order. The right answer is no difference.
CHECKOUT needs third_side.diff. CODEX_R11 is the folder PO_REVIEW_2/R11 of its second review (branch codex/po-review-2).
third_side.py show OUT.npz...: all bodies of these files together, by depth below the peak in dB."""
import sys, time
sys.dont_write_bytecode = True
import numpy as np
ways, moves = ('two sides', 'three sides', 'two, 1.4 rad'), ('mirror', 'turn', 'order')
BANDS = (0, 10), (10, 20), (20, 30), (30, 40), (40, 60)
dB = lambda f: 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)
if sys.argv[1] == 'show':
    kept = {k: v for file in sys.argv[2:] for k, v in dict(np.load(file)).items()}
    for what in ('fine', *moves):
        cases = sorted({k.split('|')[0] for k in kept if k.endswith('|' + what)})
        if not cases:
            continue
        base = {w: np.concatenate([dB(kept[f'{c}|{w}']).ravel() for c in cases]) for w in ways}
        one = {w: np.concatenate([dB(kept[f'{c}|fine' if what == 'fine' else f'{c}|{w}|{what}']).ravel() for c in cases]) for w in ways}
        down = np.concatenate([(f.max(axis=1, keepdims=True) - f).ravel() for c in cases for f in [dB(kept[f'{c}|' + ('fine' if what == 'fine' else ways[0])])]])
        print(f'{"against rays 4 times finer" if what == "fine" else what}: {len(cases)} runs, {len(down)} levels')
        for w in ways:
            a = abs(base[w] - one[w])
            print(f'  {w:13s} {sum(float(kept[f"{c}|{w}|time"]) for c in cases):6.1f} CPU s | ' + ' | '.join(
                f'{lo}-{hi}: {np.median(a[some]):.2f} dB, {(a[some] > 1).sum()} over 1, {(a[some] > 3).sum()} over 3 of {some.sum()}' for lo, hi in BANDS for some in [(down >= lo) & (down < hi)] if some.any()))
    sys.exit()
moved = sys.argv[-1] == 'moved'
tree, shapes, out, ghz, cases = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), [int(c) for c in sys.argv[5:len(sys.argv) - moved]]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.fields import radar_frame_basis
sys.path.insert(0, shapes)
from shapes import fixture
settings = '_TUBES_ACROSS', '_MAX_TUBES', '_MAX_CARRIED', '_MAX_BEND', '_MAX_FAN', '_HALVINGS', '_ALL_SIDES'
usual = {name: getattr(m, name) for name in settings}
AZ, FINER = np.arange(0., 360., 5.) + .3, 4
a = np.radians(33.); TURN = np.array([[np.cos(a), -np.sin(a), 0.], [np.sin(a), np.cos(a), 0.], [0., 0., 1.]])


def level(xyz, way, az=AZ):
    """The field at these azimuths, in their order; triangles in the tab's frame."""
    for name, value in usual.items():
        setattr(m, name, value)
    m._ALL_SIDES = way in ('three sides', 'fine')
    if way == 'two, 1.4 rad':
        m._MAX_BEND, m._MAX_FAN = m._MAX_BEND / 2 ** .5, m._MAX_FAN / 2 ** .5
    if way == 'fine':
        m._TUBES_ACROSS *= FINER; m._MAX_TUBES *= 2 * FINER ** 2; m._MAX_CARRIED *= 2 * FINER ** 2
        m._MAX_BEND /= FINER; m._MAX_FAN /= FINER; m._HALVINGS += 2
    begun, F, order = time.process_time(), [], np.argsort(az % 360.)
    body = m.MeshBody(m.MeshShape(m.to_axis_frame(xyz)))
    for el in (0., 20.):
        d, P = radar_frame_basis((az % 360.)[order], [el], 90.)
        H = body.fields(d, [ghz], workers=1)[:, 0][:, [0, 2, 2, 1]].reshape(-1, 2, 2)
        F.append(np.einsum('nai,nab,nbi->ni', P, H, P)[np.argsort(order)])
    return np.array(F), time.process_time() - begun


found = {}
for case in cases:
    t = fixture(case)[0]
    key = f'{case} at {ghz:g}'
    for w in (*ways, *(() if moved else ('fine',))):
        found[f'{key}|{w}'], found[f'{key}|{w}|time'] = level(t, w)
        if moved:
            found[f'{key}|{w}|mirror'] = level((t * [-1., 1., 1.])[:, ::-1], w, 180. - AZ)[0]
            found[f'{key}|{w}|turn'] = level(t @ TURN.T, w, AZ + 33.)[0]
            found[f'{key}|{w}|order'] = level(t[:, [1, 2, 0]], w)[0]
    base = {w: dB(found[f'{key}|{w}']) for w in ways}
    near = base[ways[0]].max(axis=1, keepdims=True) - base[ways[0]] < 30
    say = lambda other, w: f'{(abs(dB(found[other]) - base[w])[near] > 3).sum()}'
    print(key, len(t), f'triangles, over 3 dB of {near.sum()} levels within 30 dB of the peak:',
          *(f'{w} ' + ('/'.join(say(f'{key}|{w}|{move}', w) for move in moves) if moved else say(f'{key}|fine', w)) + f' ({found[f"{key}|{w}|time"]:.1f} s);' for w in ways), flush=True)
    np.savez_compressed(out, **found)
