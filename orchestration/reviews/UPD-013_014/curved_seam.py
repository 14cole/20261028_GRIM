"""A ring seam on a closed cylinder of 1.2 m at 9.5 and 10 GHz, built with and without body shadowing.

A convex body can't hide the seam from a look that lights it, so shadowing must change nothing, whatever the mesh.
"""
import pathlib
import kit
kit._lines[:] = [line.replace('np.array([3., 3.5])', 'np.array([9.5, 10.])') for line in kit._lines]
kit._run('"""Assembly', '# --- features placed')
globals().update({k: v for k, v in vars(kit).items() if not k.startswith('__')})
RADIUS = .6
turn = np.radians(np.arange(-40, 41, 5))
up = np.column_stack([np.sin(turn), 0 * turn, np.cos(turn)])
write_lines('ring.csv', line_rows('ring', 'seam', up * RADIUS, up))
power = lambda field: (np.abs(field) ** 2).sum((-1, -2))
for sides in (72, 314, 628, 1257, 2513):
    mesh = [t for t in tube_body(RADIUS, .5, sides) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    write_stl('body.stl', np.array(mesh))
    free, seen = (power(place('seam_out.grim', line_locations_csv='ring.csv', line_datasets={'seam': 'seam.grim'},
                              surface_mesh='body.stl', shadow=shadow)[1]) for shadow in (False, True))
    strong = free > .01 * free.max()
    worst = 10 * np.log10(seen[strong] / free[strong]).min()
    print(f'facets of {2e3 * np.pi * RADIUS / sides:5.1f} mm: seam with shadowing {10 * np.log10(seen.sum() / free.sum()):6.2f} dB, '
          f'worst look {worst:6.2f} dB (right: 0)')
