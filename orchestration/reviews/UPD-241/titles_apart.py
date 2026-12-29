"""titles_apart.py CHECKOUT SEED SECONDS [OUT]: random Waterfall windows; no title may reach another title, a plot, a label or the edge of the figure.
Random: size of the window (900 to 1,920 by 600 to 1,080), one to three datasets, axes, cuts beside and below, a shared color bar, one each or none, the place of the cuts. Prints each case with an overlap of more than one pixel, and the sizes of the letters. PICTURES=11,38 in front also saves these cases as they are, SAY=1 prints every case."""
import sys, os, pathlib, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); out = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None; name = tree.rsplit('/', 1)[-1]
sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.tests import test_plot_window as W
from GRIM_Backend.datasets.grid import RcsGrid
class One(W.WindowTestCase):
    def runTest(self): pass
one = One(); One.setUpClass(); one.setUp(); w, c = one.window, one.window.image_analysis_controls; rng = np.random.default_rng(seed); one.use_normal_letters()
w._show_plot_workspace('plotting'); box = w._plot_controls_by_tab['plotting']['auto_plot']; box.isChecked() and box.click(); one.settle()
names = ['rocket', 'A body with a long name, second measurement', 'Plate_10x10_HHVV_2026-12-01_run_005_calibrated']
for i, n in enumerate(names):
    az, f = np.sort(rng.choice(np.arange(-1800, 1800), 60, False))/10., np.linspace(8, 12, [21, 22, 37][i]); one.add(RcsGrid(az, [0., 7.5], f, ['HH'], rcs=rng.normal(size=(60, 2, len(f), 1))+.1j, units=dict(azimuth='deg', elevation='deg', frequency='GHz')), n)
wrong, sizes, widths = 0, [], []
import time; begun = time.time(); done = 0
for k in range(1000):
    if time.time()-begun > count: break
    done += 1; t0 = time.time()
    wide, high = int(rng.integers(900, 1921)), int(rng.integers(600, 1081)); rows = sorted(rng.choice(3, int(rng.choice([1, 1, 1, 2, 3])), False).tolist()); x, y = rng.choice(['azimuth', 'frequency', 'elevation'], 2, False); v, h, shared, bar = (bool(b) for b in rng.random(4) < [.75, .5, .7, .9]); at = rng.random(2)
    w.resize(wide, high); one.select(*rows)
    for key, q in (('azimuth', w.list_az), ('frequency', w.list_freq), ('pol', w.list_pol), ('elevation', w.list_elev)):
        q.selectAll() if key in (x, y, 'pol') else (q.clearSelection(), [q.item(int(j)).setSelected(True) for j in rng.choice(q.count(), min(q.count(), 1), False)])
    c.combo_x.setCurrentIndex(c.combo_x.findData(x)); c.combo_y.setCurrentIndex(c.combo_y.findData(y)); c.check_vertical.setChecked(v); c.check_horizontal.setChecked(h); w.chk_colorbar_shared.setChecked(shared); hasattr(w, 'chk_colorbar') and w.chk_colorbar.setChecked(bar); one.click('waterfall'); fig = w.plot_figure; cuts = getattr(fig, '_grim_linked_cuts', None)
    if cuts is not None and (v or h):
        ax = w.plot_axes[0]; (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim(); cuts.update(x0+at[0]*(x1-x0), y0+at[1]*(y1-y0)); one.settle()
    w.plot_canvas.draw(); r = w.plot_canvas.get_renderer(); bad = []; whole = fig.bbox; axes = fig.axes; labels = [a.yaxis.label.get_window_extent(r) for a in axes if a.get_ylabel().strip()]
    for kind, texts in (('title', [a.title for a in axes]), ('x label', [a.xaxis.label for a in axes])):
        texts = [t for t in texts if t.get_text().strip()]; boxes = [t.get_window_extent(r) for t in texts]
        for i, (t, b) in enumerate(zip(texts, boxes)):
            hit = lambda o: min(b.x1, o.x1)-max(b.x0, o.x0) > 1 and min(b.y1, o.y1)-max(b.y0, o.y0) > 1
            what = ['another '+kind for o in boxes[:i] if hit(o)]+['a plot' for a in axes if a is not t.axes and hit(a.bbox)]+['a y label' for o in labels if hit(o)]+(['the edge'] if b.x0 < whole.x0-1 or b.x1 > whole.x1+1 or b.y1 > whole.y1+1 else [])
            if what: bad.append(f'{t.get_text()!r} ({t.get_fontsize():.1f} points) reaches {", ".join(sorted(set(what)))}')
    os.environ.get('SAY') and print(f'  case {k}: {time.time()-t0:.1f} s, {wide} x {high}, {len(rows)} image(s), {y} over {x}, {v}, {h}, {shared}', flush=True)
    sizes.append(min((a.title.get_fontsize() for a in axes if a.get_title().strip()), default=9)); widths.append(wide); wrong += bool(bad)
    if out and str(k) in os.environ.get('PICTURES', '').split(','): out.mkdir(parents=True, exist_ok=True); fig.savefig(out/f'picture_{name}_{seed}_{k}.png', dpi=fig.dpi)
    if bad:
        print(f'{name} case {k}: {wide} x {high}, {len(rows)} image(s), {y} over {x}, cut beside {v}, below {h}, shared bar {shared}: '+'; '.join(bad)[:400], flush=True)
        if out: out.mkdir(parents=True, exist_ok=True); fig.savefig(out/f'{name}_{seed}_{k}.png', dpi=fig.dpi)
print(f'=== {name}, seed {seed}: {done} windows, {wrong} with a title or label that reaches something else; smallest letters of a title {min(sizes):.1f} points, on average {np.mean(sizes):.2f}; below 7 points: '+(', '.join(f'{b:.1f} at {a} pixels' for a, b in sorted(zip(widths, sizes)) if b < 7) or 'none')); sys.stdout.flush(); os._exit(0)
