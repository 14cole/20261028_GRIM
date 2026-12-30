"""step_trial.py CHECKOUT NPZ [plate] [both]: a trial outside GRIM for the steps that step_alone.py or step_on_plate.py measured (their OUT.npz): the edge of a low step returns neither nothing nor what a whole edge does,
but -j k h cos(phi) in both of its fringe coefficients, with h the height of the step and phi the angle of the look from its outer face, for looks from which the wall of the step is in shadow (cos(phi) > 0).
Why: to first order in h the exact return of a step down is that of a step up with the other sign. For a step up physical optics has it right: the outer faces, the wall, and the double reflection
between wall and floor. For a step down it has the outer faces less the shadow behind the step, which is the same as outer faces and wall together with the other sign. What it misses is the double reflection.
That holds while the shadow behind the step is short, k h / sin(phi) < 1. Trial S fills that shadow exactly instead, and adds the double reflection twice for the field across the edge, and not at all for the field along it.
both: only a third trial, B: -j k h |cos(phi)| in both coefficients, for looks at the wall of the step as well. There GRIM's bounces add the double reflection between wall and floor as for a high wall,
which is twice the wall's own return with one sign or the other; a low step returns one wall more or less than physical optics alone. So the same formula corrects both sides, if the run has bounces.
Prints the step's return of PO less the exact one: without the edge (N), with it (E) and with the trials (T, S), and adds them to the file."""
import sys
from pathlib import Path
here = Path(__file__).resolve(); npz = sys.argv[2]; plate, both = 'plate' in sys.argv[3:], 'both' in sys.argv[3:]; import numpy as np
d = dict(np.load(npz)); more = [] if d['bounces'] == 'None' else [f'bounces={d["bounces"]}']
sys.argv = [sys.argv[0], sys.argv[1], npz, f'radius={float(d["radius"])}', f'down={int(d["down"])}', 'heights=' + ','.join(f'{h:g}' for h in d['height']), *more]
name = 'step_on_plate.py' if plate else 'step_alone.py'; __file__ = str(here.parent / name); exec(compile((here.parent / name).read_text().split('\nbegun = time.time()')[0], name, 'exec'))
FLAG = 1.5 * np.pi + 1e-7; K = 2 * np.pi * GHZ * 1e9 / 299792458.; fringe = ME._fringe; now = [0., 1]
def trial(turn, look):
    one, two = fringe(turn, look); low = np.abs(turn - FLAG) < 1e-12; h, c, s = K * now[0], np.maximum(np.cos(look), 0.), np.maximum(np.abs(np.sin(look)), 1e-6)
    if now[1] == 1: e = m = -1j * h * c
    elif now[1] == 3: e = m = -1j * h * np.abs(np.cos(look))
    else: strip = np.where(c > 0., -.5 * s / np.maximum(c, 1e-6) * (np.exp(-2j * h * s) - np.exp(-2j * h / s)), 0.); e, m = strip, -strip - 2j * h * c
    return np.where(low, e, one), np.where(low, m, two)
def with_trial(l, x, h, way):
    """the PO Solver's field with the edges of the step in full, but for their coefficients"""
    was = SR.JOINED; SR.JOINED = .4 * h
    try:
        mesh = ME.MeshBody(ME.MeshShape(body(l) if plate else turned(l, sides)), bounces=bounces); e = mesh.edges_at(np.array([GHZ])); along_axis = 0 if plate else 2
        step = (np.abs(e.middle[:, along_axis] - x * WAVE) < 1e-6) & (np.abs(e.faces[:, :, along_axis]).max(axis=1) > .99) & (np.abs(e.angle - 1.5 * np.pi) < .2)
        if plate: step &= e.middle[:, 2] > -.3 * WAVE
        wall_first = step & (np.abs(e.faces[:, 0, along_axis]) > .99); fields = {n: getattr(e, n).copy() for n in ('along', 'faces', 'doubt', 'skins', 'clear', 'face', 'angle')}
        fields['along'][wall_first] *= -1.
        for n in ('faces', 'doubt', 'skins', 'clear', 'face'): fields[n][wall_first] = fields[n][wall_first][:, ::-1]
        fields['angle'][step] = FLAG; ME._fringe, now[:] = trial, (h * WAVE, way)
        return mesh.fields(looks, [GHZ], workers=1, edges=e._replace(**fields))[:, 0, :2] / (WIDE if plate else 1.) * (factor if plate else 1.), step.sum()
    finally: SR.JOINED, ME._fringe = was, fringe
T_, S_, B_ = [], [], []
for h in heights:
    for way, keep in (((3, B_),) if both else ((1, T_), (2, S_))):
        got = [with_trial((outline if plate else line)(x, h), x, h, way) for x in places]; keep.append(fit(np.array([g[0] for g in got]), places, angle)[0]); assert min(g[1] for g in got) > 0
if both: d['B'] = np.array(B_); np.savez(npz, **d); sys.exit()
d['T'], d['S'] = np.array(T_), np.array(S_); np.savez(npz, **d); groups = ((0, 15), (15, 40), (40, 70), (110, 140), (140, 165), (165, 180)); a = d['angle']
print(f'{Path(npz).name}: return of the step alone, PO less exact in dB, median (share within 3 dB); N without the edge, E with it, T and S trials; X exact')
for p, pol in ((0, 'VV'), (1, 'HH')):
    for i, h in enumerate(heights):
        cells = []
        for lo, hi in groups:
            q = (a >= lo) & (a <= hi); x = dB(d['X'][i][q, p]); say = lambda y: f'{np.median(dB(y[i][q, p]) - x):+5.1f} {np.mean(np.abs(dB(y[i][q, p]) - x) <= 3):4.0%}'; cells.append(f'{lo}-{hi}: X {np.median(x):5.1f} N {say(d["N"])} E {say(d["E"])} T {say(d["T"])} S {say(d["S"])}')
        print(f'  {pol} h {h:5.3f} ' + ' | '.join(cells))
