"""angle_at_joint.py CHECKOUT [CHECKOUT ...]: a cone or a chamfered block on a straight one, the outside turns by an angle right at the joint. How much edge counts there over that of one solid (1 is right), by angle and gap (in levels, 0.00025 of the body)?
At nearly 90 degrees the chamfer is a flat shoulder. Its edges on the two end faces lie within the height that is counted, so that 1.5 is right there."""
import os, subprocess, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
if len(sys.argv) > 2:
    for t in sys.argv[1:]: subprocess.run([sys.executable, '-W', 'ignore', __file__, t])
    sys.exit()
import pathlib
import numpy as np
src = pathlib.Path(__file__).with_name('play_at_corner.py').read_text().split("\nL, Z = 2., 1.")[0].replace("if len(sys.argv) > 2:", "if False:"); exec(src, globals())
L, Z, R = 2., 1., .1; level = joints._LEVEL * L; W, H = .3, .2
angles = (32, 36, 40, 44, 44.9, 45, 45.1, 46, 50, 55, 59, 61, 65, 70, 80, 85, 90)
print(f'{tree.rstrip("/").split("/")[-1]}: the outside turns by so many degrees'.ljust(39) + ' '.join(f'{a:5.1f}' for a in angles))
for name, make, whole in (('cone on a tube, 36 sides', lambda g, a: (turned([(0, L), (.05, Z + g + .05 / np.tan(np.radians(a))), (R, Z + g), (0, Z + g)], 36)[:, ::-1], turned([(0, Z), (R, Z), (R, 0), (0, 0)], 36)[:, ::-1]), 72 * R * np.sin(np.pi / 36)),
                          ('chamfered block on a block', lambda g, a: (prism([(0, Z + g), (W, Z + g), (W - .05, Z + g + .05 / np.tan(np.radians(a))), (W - .05, L), (.05, L), (.05, Z + g + .05 / np.tan(np.radians(a)))], H), prism([(0, 0), (W, 0), (W, Z), (0, Z)], H)), 2 * H),
                          ('the same upside down', lambda g, a: tuple(t[:, ::-1] * [1, 1, -1] + [0, 0, 2 * Z] for t in (prism([(0, Z + g), (W, Z + g), (W - .05, Z + g + .05 / np.tan(np.radians(a))), (W - .05, L), (.05, L), (.05, Z + g + .05 / np.tan(np.radians(a)))], H), prism([(0, 0), (W, 0), (W, Z), (0, Z)], H))), 2 * H)):
    for g in (0, .5, 2.5):
        print(f'  {name:28s} gap {g:3.1f} ' + ' '.join(f'{count(np.concatenate(make(g * level, min(a, 89.9))), Z, L) / whole:5.2f}' for a in angles), flush=True)
