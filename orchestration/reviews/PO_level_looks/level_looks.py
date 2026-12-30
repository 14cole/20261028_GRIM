"""level_looks.py CHECKOUT SEED COUNT [GHZ=1,3] [show] [ONLY=NUMBER,...]

Looks that lie exactly in the plane of a wing, at elevation 0. The two faces beside the wing's front edge are then equally near to the way to the
radar. GRIM asks only over one of them whether something stands in the way, and there the rounding of the numbers decides which one it is, piece by
piece. That shows where the two disagree: over the upper face the fuselage or a pod hides the edge, over the lower one it doesn't.
The random vehicles of UPD-267/strips_random.py, each strip with 90 corners along the span. Compared: the field at elevation 0 with the mean of the
fields a thousandth of a degree above and below it. Printed: levels within 30 dB of the peak that are more than 1 and more than 3 dB apart, for how
many vehicles above and below differ at all, and the worst ones. PO without bounces.
"""
import os, sys
source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-267', 'strips_random.py'), encoding='utf-8').read()
exec(source.split('    fields, strength = [], []\n')[0] + '''
    w = extruded(line, np.linspace(low, high, 91)); b = m.MeshBody(m.MeshShape(m.to_axis_frame(np.concatenate([w, *others]))), bounces=1); field = []
    for q in np.radians([0., 1e-3, -1e-3]):
        looks = np.stack([-np.cos(az) * np.cos(q), np.sin(az) * np.cos(q), np.full(len(az), np.sin(q))], 1) @ frame; field.append(b.fields(looks, GHZ, workers=1))
    at, above, below = field; looks0 = np.stack([-np.cos(az), np.sin(az), 0 * az], 1) @ frame; level = lambda f: np.stack([tab_levels(f[:, k], looks0) for k in range(len(GHZ))], 1)
    here, mean, up, down = level(at), level(.5 * (above + below)), level(above), level(below); peak = np.maximum(here, mean).max(0); seen = np.maximum(here, mean) > peak - 30
    apart = np.where(seen, np.abs(here - mean), 0); sides = np.where(np.maximum(up, down) > peak - 30, np.abs(up - down), 0)
    total[0] += (apart > 3).sum(0); total[1] += seen.sum(0); worst.append((apart.max(), number, (apart > 1).sum(), (apart > 3).sum(), seen.sum(), sides.max(), 1e3 * height / (1e3 * radius)))
    if 'ONLY' in given:
        for i, k, p in zip(*np.nonzero(apart > 3)): print(f'   {("VV", "HH")[p]} {GHZ[k]:g} GHz, {np.degrees(az[i]):.0f} off the nose: {here[i, k, p]:.1f} dBsm, just above {up[i, k, p]:.1f}, just below {down[i, k, p]:.1f}, their mean {mean[i, k, p]:.1f}; the peak {peak[k, p]:.1f}')
worst.sort(key=lambda x: -x[0]); w = np.array(worst)
print(f'{os.path.basename(tree)}, seed {sys.argv[2]}, {len(worst)} vehicles, elevation 0: {int(w[:, 2].sum())} of {int(w[:, 4].sum())} levels more than 1 dB from the mean of just above and just below, {int(w[:, 3].sum())} more than 3 dB, in {int((w[:, 3] > 0).sum())} vehicles; above and below differ by more than 1 dB in {int((w[:, 5] > 1).sum())} vehicles; {time.time() - begun:.0f} s')
print('   more than 3 dB: ' + ', '.join(f'{p} {g:g} GHz {total[0][i][k]} of {total[1][i][k]}' for i, g in enumerate(GHZ) for k, p in enumerate(('VV', 'HH'))))
for w in worst[:len(worst) if 'show' in sys.argv else 5]: print(f'   number {w[1]:3d}: up to {w[0]:4.1f} dB, {w[2]:3d} levels over 1 dB, {w[3]:3d} over 3 dB; above and below up to {w[5]:.1f} dB apart; the wing lies at {w[6]:.2f} of the radius of the fuselage')
''')
