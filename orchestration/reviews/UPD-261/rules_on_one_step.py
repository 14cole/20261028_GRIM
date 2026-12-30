"""rules_on_one_step.py OUT.npz ...: the same rules on a step alone, as step_alone.py (ring on a slim body) and step_on_plate.py (flat skin, 2-D) wrote it: rms error of the field relative to the exact one, by sector off the nose, with the field across | along the edge.
none: no edge (today up to about .085 wavelengths); .03-.07: a fade; look: the share grows with height / sqrt(sin(angle from the skin)) on the side from which the wall is in shadow; whole."""
import sys, numpy as np
soft = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1); rms = lambda v: np.sqrt((np.abs(v) ** 2).mean())
for path in sys.argv[1:]:
    d = np.load(path); angle, H, X, N, E = (d[k] for k in ('angle', 'height', 'X', 'N', 'E')); down = bool(d['down']); th = np.minimum(angle, 180 - angle); sn = np.sqrt(np.maximum(np.sin(np.radians(th)), .03)); shadow = angle < 90 if down else angle > 90
    print(path.split('/')[-1], 'thinner behind' if down else 'wider behind')
    for low, high in ((0, 30), (30, 80), (100, 150), (150, 180)):
        q = (angle >= low) & (angle <= high); print(f'  {low:3d}-{high:3d}', '(its wall in shadow)' if shadow[q].all() else '(its wall is seen)')
        for i, h in enumerate(H):
            if h > .1: continue
            laws = {'none': 0 * angle, '.03-.07': 0 * angle + soft(h, .03, .07), 'look': np.where(shadow, soft(h / sn, .04, .14), 0.), 'whole': 0 * angle + 1}; cells = []
            for n, w in laws.items():
                P = N[i] + w[:, None] * (E[i] - N[i]); cells.append(f'{n} ' + ' | '.join(f'{rms(P[q, p] - X[i][q, p]) / rms(X[i][q, p]):5.2f}' for p in (0, 1)))
            size = 20 * np.log10(rms(X[i][q, 0]) / rms(X[i][q, 1])); print(f'     {h:5.3f}: ' + '   '.join(cells) + f'   (across {size:+.0f} dB over along)')
