"""A round metal rod as an upright fin, a flat wing and a wing with dihedral, seen exactly nose-on, 0.01 deg beside it, and so on.

Truth: the exact series for a round cylinder. An upright fin must have VV and HH the other way around than a flat wing.
"""
from kit import *

ANGLES = [0., .01, 90., 180., 270.]
view = looks(ANGLES, [0.])
level = lambda values: ' '.join(f'{20 * np.log10(abs(v) * np.sqrt(4 * np.pi) + 1e-15):8.2f}' for v in values)
for name, root, tip, normal in (('upright fin, facing right', (0, -.3, .1), (0, -.3, .4), (1, 0, 0)),
                                ('flat wing', (.1, 0, 0), (.4, 0, 0), (0, 0, 1)),
                                ('wing with 30 deg dihedral', (.1, 0, 0), (.4, 0, .3 * np.tan(np.pi / 6)), (-.5, 0, np.sqrt(3) / 2))):
    built, _ = wing('wing.grim', [dict(geometry='rod.geo', root=root, tip=tip, normal=normal)], az=ANGLES, el=[0.])
    along = view[0] @ unit(np.subtract(tip, root))
    exact = line_truth(view, 3., root, tip, *rod_series(np.full(along.shape, wavenumber(3.) * ROD_RADIUS)))
    print(name)
    for i, angle in enumerate(ANGLES):
        got, want = built[i, 0, 0], exact[i, 0]
        wrong = np.abs(got - want).max() > max(.05 * np.abs(want).max(), 1e-3)     # end-on looks are 60 dB down
        print(f'   azimuth {angle:6g}   VV HH VH {level(got)}   exact {level(want)}   {"WRONG" if wrong else ""}')
problems()
