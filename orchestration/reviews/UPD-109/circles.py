"""The dotted guide circles of the I/Q views at every zoom: do they lie where the exact circle lies, along the whole plot, and how long does a draw take?

The picture with the circles is compared with one without them. Every pixel that differs must lie on
the exact circle, and the dots must follow it from one edge of the plot to the other.

    circles.py [SEED] [SECONDS]
"""
import sys
from probe_kit import leave
from window import *

SEED, SECONDS = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 40.
rng = np.random.default_rng(SEED)
right, wrong, slowest = 0, 0, {}


def check(name, good, detail=''):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good and wrong < 25:
        print('WRONG |', name, '|', detail, flush=True)


def picture(window):
    canvas = window.plot_canvas
    began = time.monotonic()
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())[..., :3].astype(int), time.monotonic() - began


window = open_window(1100, 850)
f = np.linspace(8., 12., 21)
# Two runs that differ by 1 in 100,000: the plot of the repeated runs fits itself to them.
base = np.exp(1j * f * 2.)
for number, change in enumerate((0., 1e-5)):
    add(window, RcsGrid([0.], [0.], f, ['HH'], rcs=(base * (1. + change * (1. + 1j)))[None, None, :, None], units=UNITS), f'run {number}')
choose_rows(window, 0, 1)
pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_az, [0]), window.list_freq.selectAll()
settle(window)
button(window, 'phase_analysis').click()
settle(window)
views = window.inline_analysis.phase_view
names = [views.itemText(k) for k in range(views.count()) if views.itemText(k).startswith('I/Q')]
print('views:', names, flush=True)
for name in names:
    began = time.monotonic()
    views.setCurrentIndex(views.findText(name))
    settle(window, .1)
    slowest['opening ' + name] = time.monotonic() - began
    check('opening a view', slowest['opening ' + name] < 3., f'{name} took {slowest["opening " + name]:.1f} s')
end = time.monotonic() + SECONDS
views_seen, moving = 0, 0
while time.monotonic() < end:
    name = str(rng.choice(names))
    views.setCurrentIndex(views.findText(name))
    settle(window, .05)
    ax = window.plot_figure.axes[0]
    circles = [patch for patch in ax.patches if hasattr(patch, 'get_radius')]
    if not circles:
        check('circles', False, name + ' has none')
        break
    radii = sorted(circle.get_radius() for circle in circles)
    zoom, radius, angle = 10. ** rng.uniform(-.3, 10.), float(rng.choice(radii)), rng.uniform(0., 2. * np.pi)
    half = max(radii) / zoom
    # the middle of the plot lies up to 0.8 of its half width beside the circle
    beside = radius + rng.uniform(-.8, .8) * half
    x, y, tall = beside * np.cos(angle), beside * np.sin(angle), half * ax.bbox.height / ax.bbox.width
    ax.set_xlim(x - half, x + half), ax.set_ylim(y - tall, y + tall)
    others = [artist for artist in (*ax.lines, *ax.collections, *ax.texts, ax.get_legend()) if artist is not None and artist.get_visible()]
    for artist in others:
        artist.set_visible(False)
    _, took = picture(window)
    with_circles, _ = picture(window)      # the first draws may still move the axes to make room for the numbers
    for _ in range(4):
        last, with_circles = with_circles, picture(window)[0]
        if np.array_equal(last, with_circles):
            break
    else:
        moving += 1
        for artist in others:
            artist.set_visible(True)
        continue
    # the limits as drawn: equal scales may have changed them
    (left, end_x), (low, end_y) = ax.get_xlim(), ax.get_ylim()
    x, y, half, tall = (left + end_x) / 2., (low + end_y) / 2., (end_x - left) / 2., (end_y - low) / 2.
    angle, beside = np.arctan2(y, x), np.hypot(x, y)
    for circle in circles:
        circle.set_visible(False)
    without, _ = picture(window)
    for artist in (*others, *circles):
        artist.set_visible(True)
    slowest['a draw'] = max(slowest.get('a draw', 0.), took)
    where = f'{name}, zoom {zoom:.3g}, circle {radius:.3g} at {np.degrees(angle):.0f} degrees'
    check('time of a draw', took < 2., f'{where}: {took:.1f} s')
    rows, columns = np.nonzero(np.abs(with_circles - without).sum(axis=2))
    box = ax.bbox
    if len(rows):
        inside = (columns >= box.x0 - 1) & (columns <= box.x1) & (with_circles.shape[0] - rows >= box.y0) & (with_circles.shape[0] - rows <= box.y1 + 1)
        check('nothing else changes', inside.all(), f'{name}, zoom {zoom:.3g}: {np.count_nonzero(~inside)} pixels outside the plot')
    views_seen += 1
    # pixels in units of the plot's half width, from its middle; full coordinates would have too few digits
    scale = 2. * half / ax.bbox.width
    height = with_circles.shape[0]
    dx, dy = (columns + .5 - ax.bbox.x0 - ax.bbox.width / 2.) * scale, (height - rows - .5 - ax.bbox.y0 - ax.bbox.height / 2.) * scale
    away = np.full(len(rows), np.inf)
    for r in radii:
        # |m + d| - r with m = the middle of the plot, without the difference of large numbers
        gap = beside - r
        distance = gap + (dx * np.cos(angle) + dy * np.sin(angle)) + (-dx * np.sin(angle) + dy * np.cos(angle)) ** 2 / (2. * max(r, 1e-300)) if half < 1e-3 * r else np.hypot(x + dx, y + dy) - r
        away = np.minimum(away, np.abs(distance) / scale)
    line = 1.6 + .7 * window.plot_figure.dpi / 72.
    check('every pixel lies on a circle', len(rows) and np.max(away) <= line, f'{where}: {len(rows)} pixels, the farthest {np.max(away) if len(rows) else 0:.1f} pixels away')
    if half < .02 * radius and len(rows):
        # the dots follow the circle through the whole plot: along it, no gap longer than 12 pixels
        along = np.sort((-dx * np.sin(angle) + dy * np.cos(angle)) / scale)
        inside = np.linspace(-half, half, 4001)
        t = np.linspace(-2. * half, 2. * half, 20001)
        px, py = (radius - beside) * np.cos(angle) - t * np.sin(angle) - t ** 2 / (2 * radius) * np.cos(angle), (radius - beside) * np.sin(angle) + t * np.cos(angle) - t ** 2 / (2 * radius) * np.sin(angle)
        seen = t[(np.abs(px) < half) & (np.abs(py) < tall)] / scale
        reach = np.r_[seen.min(), along, seen.max()]
        check('dots along the whole plot', np.max(np.diff(np.sort(reach))) < 14., f'{where}: a gap of {np.max(np.diff(np.sort(reach))):.0f} pixels')
print(f'seed {SEED}: {views_seen} random views ({moving} more whose axes kept moving), {right} right, {wrong} wrong; slowest:', {key: round(value, 2) for key, value in slowest.items()})
leave(0)
