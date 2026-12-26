"""Two frequency parts of one GHOST 2-D file, joined with every merge policy: does the result keep its body axes, and where does ISAR show a point at (0.18, 0.06) m?

    merged_ghost_files.py
"""
import sys
from pathlib import Path
sys.argv = [sys.argv[0], '1', '0']
exec((Path(__file__).resolve().parent / 'chains.py').read_text(encoding='utf-8').split('began, tally')[0])
from GRIM_Backend.plotting.modes.isar_mode import form_isar

body = Body('GHOST 2-D')
body.points, body.sizes = np.array([[.18, .06, 0.]]), np.array([1.])
whole = body.dataset('GHOST 2-D', np.arange(0., 360., 2.), np.array([0.]), np.linspace(8e9, 12e9, 33))
failed = 0


def place(dataset):
    band = form_isar(dataset, aperture_mode='coherent', reconstruction='backprojection', scene_half_extent_m=(.32, .32))[0][0]
    image = np.asarray(band['magnitude'])
    i, j = np.unravel_index(np.nanargmax(image), image.shape)
    return round(float(band['x_range'][i]), 3), round(float(band['y_range'][j]), 3)


def tell(name, dataset):
    global failed
    axes, seen = source_frame(dataset), place(dataset) if dataset.phase_coverage() else 'no phase, no image'
    good = axes == source_frame(whole) and (isinstance(seen, str) or np.hypot(seen[0] - .18, seen[1] - .06) < .01)
    failed += not good
    print(f"{'right' if good else 'WRONG':6s} {name:42s} axes {axes} | point at {seen}", flush=True)


tell('one file', whole)
for overlap in (0, 6):
    low, high = crop_dataset(whole, frequencies=whole.frequencies[:16 + overlap]), crop_dataset(whole, frequencies=whole.frequencies[16:])
    title = f'{overlap} common frequencies' if overlap else 'no common frequency'
    if not overlap:
        tell('Join, ' + title, RcsGrid.join_many(low, high))
    for policy in ('priority-first', 'priority-last', 'coherent-mean', 'power-mean'):
        tell(f'{policy}, {title}', RcsGrid.stitch_many(low, high, policy=policy))
print(failed, 'wrong')
from probe_kit import leave
leave(0)
