"""shown_area_random.py CHECKOUT SEED SECONDS OUT.npz: random sweeps with parts of different steps (the generator of isar_steps_random.py): the strongest false return inside the area that GRIM shows, in the whole image, and inside the area that the part with the coarsest steps supports; levels of the targets.
shown_area_random.py compare OLD.npz NEW.npz
Start from any folder: PYTHONPATH=<second round's scripts>:CHECKOUT:CHECKOUT/tools/GHOST; also from inside that scripts folder."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
if sys.argv[1] == 'compare':
    a, b = (dict(np.load(f, allow_pickle=True)) for f in sys.argv[2:4]); ka, kb = {int(n): i for i, n in enumerate(a['number'])}, {int(n): i for i, n in enumerate(b['number'])}; both = sorted(set(ka) & set(kb)); ia, ib = [ka[n] for n in both], [kb[n] for n in both]
    for what in ('shown', 'whole', 'coarse'):
        if what not in a or what not in b: continue
        x, y = a[what][ia], b[what][ib]; d = y-x; q = lambda v: ' '.join(f'{p:6.1f}' for p in np.percentile(v, [10, 50, 90, 100]))
        print(f'{what:6s} {len(both)} sweeps; strongest false return under the strongest target, 10th 50th 90th percentile and worst: before {q(x)}, now {q(y)} dB; above -12 dB {int((x > -12).sum())} -> {int((y > -12).sum())}, above -20 dB {int((x > -20).sum())} -> {int((y > -20).sum())}; 3 dB better or more {np.mean(d < -3):.0%}, 3 dB worse or more {np.mean(d > 3):.0%}')
        for i in np.argsort(-d)[:4]: print(f'      worse: {x[i]:.1f} -> {y[i]:.1f}  case {both[i]}: {a["text"][ia[i]][:230]}')
        for i in np.argsort(-y)[:3]: print(f'      strongest now: {x[i]:.1f} -> {y[i]:.1f}  case {both[i]}: {b["text"][ib[i]][:230]}')
    ta, tb = a['target'][ia], b['target'][ib]; print(f'levels of the targets, largest error per sweep: median {np.median(ta):.2f} -> {np.median(tb):.2f} dB, 90th percentile {np.percentile(ta, 90):.2f} -> {np.percentile(tb, 90):.2f}, above 1 dB {int((ta > 1).sum())} -> {int((tb > 1).sum())}'); sys.exit()
from pathlib import Path
D = Path(__file__).resolve().parents[2]/'cross_review/results/second_round/scripts'; tree, seed, seconds, target_file = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), Path(sys.argv[4]).resolve()
sys.path[:0] = [str(D), tree, tree+'/tools/GHOST']; text = (D/'isar_steps_random.py').read_text(); cut = "    try: img, band = mask_image(d, aperture_mode='coherent')\n"; assert text.count(cut) == 1; number = 0; rows = []; end_all = time.time()+seconds
head = text.split(cut)[0].replace("while time.time() < end and (only is None or number <= only):\n    number += 1;", "found_one = False\nfor _once in (1,):\n    number = NUMBER;"); assert 'NUMBER' in head
code = compile(head+"    found_one = True\n", 'case', 'exec'); __file__ = str(D/'isar_steps_random.py'); sys.argv = [__file__, str(seed), '9999']
from GRIM_Backend.isar.support import is_supported
from GRIM_Backend.plotting.modes.isar_mode import form_isar
while time.time() < end_all:
    number += 1; space = dict(globals(), NUMBER=number, __file__=__file__); exec(code, space)
    if not space['found_one']: continue
    b = form_isar(space['d'], reconstruction='auto', aperture_mode='coherent', window='Hanning')[0]
    if len(b) != 1: continue
    b = b[0]; m, x, y = np.asarray(b['magnitude'], float), np.asarray(b['x_range']), np.asarray(b['y_range']); m = m if m.shape == (len(x), len(y)) else m.T; level = 20*np.log10(np.maximum(m, 1e-9)); area = b['supported_area']; box, pts = space['box'], space['pts']
    if b['image_contract'].get('look_center_degrees') is None: continue
    peaks = [level[(np.abs(x[:, None]-tx) < .35*box) & (np.abs(y[None]-ty) < .35*box)].max(initial=-99.)-tl for tx, ty, tl, _ in pts]; away = np.ones(level.shape, bool)
    if max(map(abs, peaks)) > 6: continue                       # another frame than that of the targets
    for tx, ty, *_ in pts: away &= np.hypot(x[:, None]-tx, y[None]-ty) > 2.2*box
    top = max(t[2] for t in pts); shown = is_supported(x, y, area['limits'], area['sector_degrees']); coarse = is_supported(x, y, np.minimum(area['limits'], [space['across'], space['along']]), area['sector_degrees']); rows.append((number, level[away & shown].max(initial=-99.)-top, level[away].max(initial=-99.)-top, max(map(abs, peaks)), space['where'], level[away & coarse].max(initial=-99.)-top, area['limits'][0]/space['across'], area['limits'][1]/space['along']))
np.savez(target_file, number=[r[0] for r in rows], shown=[r[1] for r in rows], whole=[r[2] for r in rows], target=[r[3] for r in rows], text=np.array([r[4] for r in rows], dtype=object), coarse=[r[5] for r in rows], wider=[r[6] for r in rows], longer=[r[7] for r in rows]); print(len(rows), 'sweeps, up to case', number)
