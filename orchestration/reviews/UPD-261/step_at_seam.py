"""step_at_seam.py CHECKOUT [CHECKOUT ...]: two solids on each other, the lower one wider by a small step. How much edge counts at the joint, over the length of the seam (1 is right)?
"straight": another coating on each of them, so that the seam itself is an edge. "corner": one coating, and the outside turns by 45 degrees right at the joint. Flat blocks, and round bodies with 36 sides; the step in levels (0.00025 of the body)."""
import os, subprocess, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
if len(sys.argv) > 2:
    for t in sys.argv[1:]: subprocess.run([sys.executable, '-W', 'ignore', __file__, t])
    sys.exit()
import pathlib
import numpy as np
src = pathlib.Path(__file__).with_name('play_at_corner.py').read_text().split("\nL, Z = 2., 1.")[0].replace("if len(sys.argv) > 2:", "if False:"); exec(src, globals())
L, Z, W, H, R = 2., 1., .3, .2, .1; level = joints._LEVEL * L; STEPS = (-3, -2, -1.2, -.9, -.5, -.1, 0, .1, .5, .9, 1.2, 2, 3)
print(f'{tree.rstrip("/").split("/")[-1]}: the lower solid wider by so many levels:'.ljust(62) + ' '.join(f'{s:9.1f}' for s in STEPS))
for shape in ('block', 'tube'):
    size = W / 2 if shape == 'block' else R
    def body(line):
        """A solid from its half outline (outward, height), top first."""
        if shape == 'tube': return turned(line, 36)[:, ::-1]
        line = [p for p in line if p[0] > 0]; full = [(-x, z) for x, z in line] + [(x, z) for x, z in line[::-1]]
        return prism([(x + size, z) for x, z in full], H)
    for kind in ('straight', 'corner'):
        up = [(0., L), (size, L), (size, Z), (0., Z)] if kind == 'straight' else [(0., L), (.5 * size, L), (.5 * size, Z + .5 * size), (size, Z), (0., Z)]
        seam = 2 * 36 * R * np.sin(np.pi / 36) if shape == 'tube' else 2 * H + (2 * W if kind == 'straight' else 0); got = []
        for s in STEPS:
            wide = size + s * level; a, b = body(up), body([(0., Z), (wide, Z), (wide, 0.), (0., 0.)])
            got.append(count(np.concatenate([a, b]), Z, L, np.r_[np.zeros(len(a), int), np.ones(len(b), int)] if kind == 'straight' else None) / seam)
        print(f'  {shape}, {kind}'.ljust(62) + ' '.join(f'{x:9.2f}' for x in got), flush=True)
