"""One target stored twice with azimuths numbered differently: are the two ISAR images, and the two Azimuth vs. Downrange images, the same picture?

Sectors by lot, also across either file's seam, whole turns, closed turns, every way to reconstruct, with and without the azimuth interpolation and the aperture.

    isar_pairs.py [SEED] [SECONDS]
"""
import collections
import sys
import warnings
from probe_kit import leave, point_targets
from window import *

warnings.simplefilter('ignore')
seed, seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 45.
rng, right, wrong, left_out = np.random.default_rng(seed), collections.Counter(), collections.Counter(), collections.Counter()
FREQUENCIES = np.linspace(9., 11., 21)


def file(azimuths):
    return RcsGrid(azimuths, [0.], FREQUENCIES, ['VV'], point_targets(azimuths, [0.], FREQUENCIES, ['VV']), units=UNITS)


def quiet(window):
    end = time.monotonic() + 25.
    while time.monotonic() < end:
        app.processEvents()
        timer = getattr(window, '_autoplot_timer', None)
        if not (timer is not None and timer.isActive() or getattr(window, '_ordinary_plot_pending', False) or getattr(window, '_isar_busy', False) or window._background_job_active()):
            break
        time.sleep(.004)
    for _ in range(3):
        app.processEvents()


def draw(kind):
    window.status.showMessage('')
    window._plot_controls_by_tab['isar'][kind].click()
    quiet(window)
    found = []
    for mesh in window._current_isar_image_meshes():
        values = np.ma.filled(np.ma.asarray(getattr(mesh, 'native_values', mesh.get_array()), float), np.nan)
        x, y = mesh.axes.get_xlim(), mesh.axes.get_ylim()
        found.append((mesh.axes.get_title().replace('\n', ' '), values, np.round([*x, *y], 4)))
    return found


window = open_window(1500, 900)
window._show_plot_workspace('isar')
quiet(window)
ways = [window.combo_isar_recon.itemText(k) for k in range(window.combo_isar_recon.count())]
began, case = time.monotonic(), ''
while time.monotonic() - began < seconds:
    step = float(rng.choice([1., 1., 2.]))
    closed = rng.random() < .4
    turn = np.arange(0., 360. + (1e-6 if closed else -1e-6), step)
    start_a, start_b = rng.choice([0., -180., 90., -90., 180., 360.], 2, replace=False)
    a, b = start_a + turn, start_b + turn
    window.table.setRowCount(0)
    add(window, file(a), 'A'), add(window, file(b), 'B')
    choose_rows(window, 0)
    window.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate)
    choose_rows(window, 0, 1)
    if rng.random() < .2:
        rows, what = np.arange(len(a)), 'whole turn'
    else:
        width = int(rng.choice([10, 16, 24, 40, 60]) / step)
        # A sector around one of the seams, or anywhere.
        middle = float(rng.choice([start_a, start_b, start_b, rng.integers(0, 360)]))
        first = int(np.argmin(np.abs((a - middle + 180.) % 360. - 180.))) - width // 2
        rows, what = np.unique(np.mod(np.arange(first, first + width + 1), len(turn) - closed)), f'{width * step:g} degrees around {middle:g}'
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), window.list_freq.selectAll(), pick(window.list_az, rows.tolist())
    way = str(rng.choice(ways))
    window.combo_isar_recon.setCurrentText(way)
    interpolate, aperture = rng.random() < .3, rng.random() < .3 and what != 'whole turn'
    window.chk_isar_az_interp.setChecked(bool(interpolate))
    if interpolate:
        chosen = np.sort(a[rows])
        gaps = np.flatnonzero(np.diff(chosen) > step + 1e-6)
        if len(gaps) and what != 'whole turn':  # the sector passes the seam of file A: numbers of its upper part
            chosen = chosen[:gaps[0] + 1]
        if len(chosen) < 4:
            continue
        for spin, value in ((window.spin_isar_az_min, chosen[0]), (window.spin_isar_az_max, chosen[-1]), (window.spin_isar_az_step, step / 2)):
            spin.setValue(float(value))
    window.chk_isar_aperture.setChecked(bool(aperture))
    if aperture:
        window.spin_isar_ap_center.setValue(float(np.mod(middle, 360.)))
        window.spin_isar_ap_width.setValue(float(width * step * .7))
    quiet(window)
    case = f'A {a[0]:g}..{a[-1]:g}, B {b[0]:g}..{b[-1]:g}, step {step:g}, {what}, {way.split(" (")[0]}{", interpolated" if interpolate else ""}{", aperture" if aperture else ""}'
    for kind in ('isar_image', 'az_vs_range'):
        if kind == 'az_vs_range' and (interpolate or aperture):
            continue
        images = draw(kind)
        said = window.status.currentMessage()[:160]
        if not images:
            left_out[kind + ': ' + said[:70]] += 1
            if len(sys.argv) > 3:
                print('not drawn |', case, '| grid', window.spin_isar_az_min.value(), window.spin_isar_az_max.value(), '| chosen', np.sort(a[rows])[[0, -1]], '|', said, flush=True)
            continue
        if len(images) % 2:
            wrong[kind] += 1
            print('WRONG', kind, '|', case, '|', len(images), 'images:', [title[:60] for title, *_ in images][:4], said, flush=True)
            continue
        half, worst = len(images) // 2, 0.
        for (_t, one, frame), (_u, other, frame_b) in zip(images[:half], images[half:]):
            if one.shape != other.shape or np.abs(frame - frame_b).max() > 1e-2 and kind == 'isar_image':
                worst = np.inf
                continue
            strong = np.nanmax(one) - 40.
            seen = np.isfinite(one) & np.isfinite(other) & ((one > strong) | (other > strong))
            worst = max(worst, float(np.max(np.abs(one[seen] - other[seen]))) if seen.any() else np.inf)
        good = worst < .05
        (right if good else wrong)[f'{kind} {way.split(" (")[0]}'] += 1
        if not good and sum(wrong.values()) < 9:
            print('WRONG', kind, '|', case, f'| largest difference {worst:.2f} dB, shapes {images[0][1].shape} {images[half][1].shape}, frames {images[0][2]} {images[half][2]} |', said, flush=True)
print(f'seed {seed}: {sum(right.values())} right, {sum(wrong.values())} wrong, not drawn {sum(left_out.values())}')
for name in sorted(set(right) | set(wrong)):
    print('  ', 'WRONG' if wrong[name] else 'right', name, right[name], wrong[name])
for name, count in left_out.most_common(5):
    print('   not drawn', count, name)
leave(0)
