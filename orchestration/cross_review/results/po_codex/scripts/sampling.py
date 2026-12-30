"""sampling.py CHECKOUT CODEX_R11 OUT.npz GHZ CASE...: how far the PO Solver's rays are from much finer ones, on Codex's finned bodies.
All bounces, 72 azimuths at 0 and 20 degrees up. The rays as they are, 1.4 and 2 times finer (only the bounced ones, or all), against 6 times finer ones; CPU seconds of each.
CODEX_R11 is the folder PO_REVIEW_2/R11 of its second review (branch codex/po-review-2).
sampling.py show OUT.npz...: all bodies of these files together, by depth below the peak."""
import sys, time
sys.dont_write_bytecode = True
import numpy as np
names = '1', 'tubes 1.4', 'tubes 2', 'all 1.4', 'all 2', '6'
if sys.argv[1] == 'show':
    down, away, seconds = [], {n: [] for n in names[:-1]}, {n: 0. for n in names}
    bodies = 0
    for file in sys.argv[2:]:
        kept = np.load(file)
        for case in sorted({key.split()[0] for key in kept.files}, key=int):
            if f'{case} 6 time' not in kept.files:
                continue
            db = {n: 10 * np.log10(4 * np.pi * abs(kept[f'{case} {n}']) ** 2 + 1e-30) for n in names}
            bodies += 1
            down.append((db['6'].max(axis=1, keepdims=True) - db['6']).ravel())
            for n in names:
                seconds[n] += kept[f'{case} {n} time'][1]
                if n != '6':
                    away[n].append(abs(db[n] - db['6']).ravel())
    down = np.concatenate(down)
    print(f'{bodies} bodies, {len(down)} levels')
    for n in away:
        a = np.concatenate(away[n])
        parts = [(low, high, (down >= low) & (down < high)) for low, high in ((0, 10), (10, 20), (20, 30), (30, 40), (40, 60))]
        print(f'  {n:9s} {seconds[n]:7.1f} CPU s | ' + ' | '.join(f'{low}-{high} dB down: {np.median(a[some]):.2f} dB in the middle, {(a[some] > 3).mean():.1%} over 3 of {some.sum()}' for low, high, some in parts if some.any()))
    print(f'  6 times finer: {seconds["6"]:.1f} CPU s')
    sys.exit()
tree, shapes, out, ghz, cases = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), [int(c) for c in sys.argv[5:]]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.fields import radar_frame_basis
sys.path.insert(0, shapes)
from shapes import fixture
settings = ('_TUBES_ACROSS', '_MAX_TUBES', '_MAX_CARRIED', '_MAX_BEND', '_MAX_FAN', '_HALVINGS', '_PIECES_ACROSS', '_MAX_PIECES', '_MAX_TRACED')
usual = {name: getattr(m, name) for name in settings}


def sample(finer, tubes_only=False):
    for name, value in usual.items():
        setattr(m, name, value)
    square = int(np.ceil(finer ** 2 * (2 if finer > 2 else 1)))
    m._TUBES_ACROSS *= finer; m._MAX_TUBES *= square; m._MAX_CARRIED *= square
    if finer > 2:
        m._MAX_BEND /= finer; m._MAX_FAN /= finer; m._HALVINGS += 3
    if not tubes_only:
        m._PIECES_ACROSS *= finer; m._MAX_PIECES *= square; m._MAX_TRACED *= square


AZ = np.arange(0., 360., 5.) + .3
found = {}
for case in cases:
    t = m.to_axis_frame(fixture(case)[0])
    rows = {}
    for name, finer, tubes_only in (('1', 1, False), ('tubes 1.4', 2 ** .5, True), ('tubes 2', 2, True), ('all 1.4', 2 ** .5, False), ('all 2', 2, False), ('6', 6, False)):
        sample(finer, tubes_only)
        s = time.process_time()
        body = m.MeshBody(m.MeshShape(t))
        made = time.process_time() - s
        level = []
        for el in (0., 20.):
            d, P = radar_frame_basis(AZ, [el], 90.)
            H = body.fields(d, [ghz], workers=1)[:, 0][:, [0, 2, 2, 1]].reshape(-1, 2, 2)
            level.append(np.einsum('nai,nab,nbi->ni', P, H, P))
        rows[name] = np.array(level)
        found[f'{case} {name}'] = rows[name]
        found[f'{case} {name} time'] = np.array([made, time.process_time() - s])
    db = {k: 10 * np.log10(4 * np.pi * abs(v) ** 2 + 1e-30) for k, v in rows.items()}
    down = db['6'].max(axis=1, keepdims=True) - db['6']
    print(case, len(t), f'extent {np.ptp(t.reshape(-1, 3), axis=0).max() * ghz / .2998:.1f} wavelengths', *(f'{k}: {found[f"{case} {k} time"][1]:.1f} s, over 3 dB {(abs(db[k] - db["6"])[down < 30] > 3).mean():.1%};' for k in rows), flush=True)
    np.savez_compressed(out, **found)
